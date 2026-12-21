"""Los parches que hacen que discord.py hable con Klang.

Se escribieron contra discord.py 2.7.1. Cada parche toca un nombre concreto de
la librería; si una versión futura lo cambia, :func:`apply` falla al
arrancar en vez de dejar una dirección de Discord sin cambiar.
"""

from __future__ import annotations

import functools
import inspect
import logging
import re
from typing import Any, Callable, Iterable, Optional

from .config import KlangConfig
from .ids import normalize_id

__all__ = ("apply", "applied_config", "rewrite_klang_link")

log = logging.getLogger("klang_dpy")

_DISCORD_WEB = "https://discord.com/"
_DISCORD_WEBHOOKS = "https://discord.com/api/webhooks/"
_DISCORD_OAUTH = "https://discord.com/oauth2/authorize"

_applied: Optional[KlangConfig] = None
_MARKER = "_klang_dpy_patched"


def applied_config() -> Optional[KlangConfig]:
    """La configuración aplicada, o ``None`` si :func:`apply` no se ha llamado."""
    return _applied


# --------------------------------------------------------------------------- #
# Reescritura de URLs
# --------------------------------------------------------------------------- #


def _klang_link_regex(config: KlangConfig) -> "re.Pattern[str]":
    # /channels/... es el formato que documenta Klang para los enlaces;
    # /servers/... es el que muestra la app en la barra de direcciones.
    host = re.escape(config.app_host)
    return re.compile(
        rf"^https?://(?:www\.)?{host}/(?:channels|servers)/"
        r"(?P<guild>@me|[0-9]{1,20})/(?P<channel>[0-9]{1,20})(?:/(?P<message>[0-9]{1,20}))?/?$"
    )


def rewrite_klang_link(argument: str, config: Optional[KlangConfig] = None) -> str:
    """Convierte un enlace de Klang en el equivalente de Discord que entienden los conversores.

    Acepta tanto los IDs que ve el bot como los de la barra de direcciones de
    la app (sin desplazar). Si ``argument`` no es un enlace de Klang, lo
    devuelve igual.
    """
    config = config or _applied or KlangConfig()
    match = _klang_link_regex(config).match(argument.strip())
    if not match:
        return argument
    guild = match["guild"]
    if guild != "@me":
        guild = str(normalize_id(int(guild)))
    parts = [guild, str(normalize_id(int(match["channel"])))]
    if match["message"]:
        parts.append(str(normalize_id(int(match["message"]))))
    return _DISCORD_WEB + "channels/" + "/".join(parts)


def _web_url_rewriter(config: KlangConfig) -> Callable[[Any], Any]:
    def rewrite(url: Any) -> Any:
        if isinstance(url, str) and url.startswith(_DISCORD_WEB):
            return config.app_url + "/" + url[len(_DISCORD_WEB) :]
        return url

    return rewrite


def _webhook_url_rewriter(config: KlangConfig) -> Callable[[Any], Any]:
    def rewrite(url: Any) -> Any:
        if isinstance(url, str) and url.startswith(_DISCORD_WEBHOOKS):
            return config.api_url + "/webhooks/" + url[len(_DISCORD_WEBHOOKS) :]
        return url

    return rewrite


# --------------------------------------------------------------------------- #
# Utilidades para parchear
# --------------------------------------------------------------------------- #


def _wrap_property(cls: type, name: str, rewrite: Callable[[Any], Any]) -> bool:
    prop = cls.__dict__.get(name)
    if not isinstance(prop, property) or prop.fget is None:
        return False
    if getattr(prop.fget, _MARKER, False):
        return True
    original = prop.fget

    @functools.wraps(original)
    def fget(self: Any) -> Any:
        return rewrite(original(self))

    setattr(fget, _MARKER, True)
    setattr(cls, name, property(fget, prop.fset, prop.fdel, prop.__doc__))
    return True


def _classes_in(modules: Iterable[Any]) -> Iterable[type]:
    for module in modules:
        for obj in vars(module).values():
            if inspect.isclass(obj) and obj.__module__ == module.__name__:
                yield obj


def _require(condition: bool, what: str) -> None:
    if not condition:
        raise RuntimeError(
            f"klang_dpy no encontró {what} en discord.py. Esta versión de discord.py "
            "no es compatible con estos parches: revisa klang_dpy antes de usarla."
        )


# --------------------------------------------------------------------------- #
# Parches
# --------------------------------------------------------------------------- #


def _patch_endpoints(config: KlangConfig) -> None:
    import discord.asset
    import discord.gateway
    import discord.http
    import yarl

    _require(hasattr(discord.http.Route, "BASE"), "Route.BASE")
    _require(hasattr(discord.gateway.DiscordWebSocket, "DEFAULT_GATEWAY"), "DiscordWebSocket.DEFAULT_GATEWAY")
    _require(hasattr(discord.asset.Asset, "BASE"), "Asset.BASE")

    discord.http.Route.BASE = config.api_url
    discord.gateway.DiscordWebSocket.DEFAULT_GATEWAY = yarl.URL(config.gateway_url)
    discord.asset.Asset.BASE = config.cdn_url


def _patch_jump_urls(config: KlangConfig) -> None:
    import discord.abc
    import discord.app_commands.models
    import discord.channel
    import discord.message
    import discord.threads

    rewrite = _web_url_rewriter(config)
    modules = (discord.abc, discord.message, discord.channel, discord.threads, discord.app_commands.models)
    patched = [cls.__name__ for cls in _classes_in(modules) if _wrap_property(cls, "jump_url", rewrite)]
    # Se comprueba a través de la herencia: Message hereda jump_url de PartialMessage.
    for cls in (discord.message.Message, discord.channel.TextChannel, discord.threads.Thread):
        prop = getattr(cls, "jump_url", None)
        _require(
            isinstance(prop, property) and getattr(prop.fget, _MARKER, False),
            f"{cls.__name__}.jump_url",
        )
    log.debug("jump_url parcheado en: %s", ", ".join(sorted(patched)))


def _patch_oauth_url(config: KlangConfig) -> None:
    import discord.utils

    original = discord.utils.oauth_url
    if getattr(original, _MARKER, False):
        return
    # El formato del enlace de instalación que da el portal de Klang
    # (https://docs.klang.gg/bots/getting-started/#add-the-bot-to-a-server).
    # {api}/oauth2/authorize también vale, pero solo redirige aquí.
    target = config.app_url + "/oauth2/authorize"

    @functools.wraps(original)
    def oauth_url(*args: Any, **kwargs: Any) -> str:
        url = original(*args, **kwargs)
        if url.startswith(_DISCORD_OAUTH):
            url = target + url[len(_DISCORD_OAUTH) :]
        return url

    setattr(oauth_url, _MARKER, True)
    discord.utils.oauth_url = oauth_url
    if getattr(discord, "oauth_url", None) is original:  # discord.oauth_url también existe
        discord.oauth_url = oauth_url  # type: ignore[attr-defined]


def _patch_converters(config: KlangConfig) -> None:
    from discord.ext.commands import converter

    pmc = converter.PartialMessageConverter
    gcc = converter.GuildChannelConverter
    _require(isinstance(pmc.__dict__.get("_get_id_matches"), staticmethod), "PartialMessageConverter._get_id_matches")
    _require(isinstance(gcc.__dict__.get("_parse_from_url"), staticmethod), "GuildChannelConverter._parse_from_url")

    original_ids = pmc.__dict__["_get_id_matches"].__func__
    if not getattr(original_ids, _MARKER, False):

        @functools.wraps(original_ids)
        def _get_id_matches(ctx: Any, argument: str) -> Any:
            return original_ids(ctx, rewrite_klang_link(argument, config))

        setattr(_get_id_matches, _MARKER, True)
        pmc._get_id_matches = staticmethod(_get_id_matches)

    original_parse = gcc.__dict__["_parse_from_url"].__func__
    if not getattr(original_parse, _MARKER, False):

        @functools.wraps(original_parse)
        def _parse_from_url(argument: str) -> Any:
            return original_parse(rewrite_klang_link(argument, config))

        setattr(_parse_from_url, _MARKER, True)
        gcc._parse_from_url = staticmethod(_parse_from_url)


def _patch_webhooks(config: KlangConfig) -> None:
    import discord.webhook.async_ as async_webhooks
    import discord.webhook.sync as sync_webhooks

    _require(
        _wrap_property(async_webhooks.Webhook, "url", _webhook_url_rewriter(config)),
        "Webhook.url",
    )
    _require(
        _wrap_property(sync_webhooks.SyncWebhook, "url", _webhook_url_rewriter(config)),
        "SyncWebhook.url",
    )

    # Webhook.from_url() solo acepta URLs de Discord. Una URL de Klang se
    # separa aquí en ID y token y se crea con partial(), que acepta los mismos
    # argumentos con nombre.
    host = re.escape(config.api_host)
    klang_webhook = re.compile(
        rf"^https?://{host}/(?:api/)?(?:v\d+/)?webhooks/(?P<id>[0-9]{{1,20}})/(?P<token>[^/?#\s]+)/?$"
    )

    for cls in (async_webhooks.Webhook, sync_webhooks.SyncWebhook):
        descriptor = cls.__dict__.get("from_url")
        _require(isinstance(descriptor, classmethod), f"{cls.__name__}.from_url")
        original = descriptor.__func__
        if getattr(original, _MARKER, False):
            continue

        def make(original: Callable[..., Any]) -> Callable[..., Any]:
            @functools.wraps(original)
            def from_url(klass: Any, url: str, **kwargs: Any) -> Any:
                match = klang_webhook.match(url.strip())
                if match:
                    return klass.partial(int(match["id"]), match["token"], **kwargs)
                return original(klass, url, **kwargs)

            setattr(from_url, _MARKER, True)
            return from_url

        setattr(cls, "from_url", classmethod(make(original)))


def _patch_with_counts() -> None:
    """Manda ``with_counts`` como ``true``/``false``.

    discord.py lo manda como ``1``/``0``, que Discord acepta y Klang rechaza
    con un 400: sin esto fallan ``fetch_guild()`` y ``fetch_guilds()``.
    """
    import discord.http

    client = discord.http.HTTPClient
    original = client.__dict__.get("request")
    _require(inspect.iscoroutinefunction(original), "HTTPClient.request")
    if getattr(original, _MARKER, False):
        return

    @functools.wraps(original)
    async def request(self: Any, *args: Any, **kwargs: Any) -> Any:
        params = kwargs.get("params")
        if isinstance(params, dict) and isinstance(params.get("with_counts"), int):
            kwargs["params"] = {**params, "with_counts": "true" if params["with_counts"] else "false"}
        return await original(self, *args, **kwargs)

    setattr(request, _MARKER, True)
    client.request = request


def _patch_shortcodes() -> None:
    """Convierte ``:nombre:`` en emoji Unicode en todo lo que se envía.

    discord.py arma los mensajes (canales, ediciones, webhooks e
    interacciones) con estas dos funciones; cada módulo las importa con
    ``from ... import``, así que se cambian en todos los que las tienen.
    """
    import sys

    import discord
    import discord.http
    import discord.webhook.async_

    from .shortcodes import convert, convert_embed

    targets = (
        (discord.http, "handle_message_parameters"),
        (discord.webhook.async_, "interaction_message_response_params"),
    )
    for module, name in targets:
        original = getattr(module, name, None)
        _require(callable(original), name)
        if getattr(original, _MARKER, False):
            continue

        def make(original: Callable[..., Any]) -> Callable[..., Any]:
            @functools.wraps(original)
            def wrapper(*args: Any, **kwargs: Any) -> Any:
                if args and isinstance(args[0], str):
                    args = (convert(args[0]),) + args[1:]
                if isinstance(kwargs.get("content"), str):
                    kwargs["content"] = convert(kwargs["content"])
                if isinstance(kwargs.get("embed"), discord.Embed):
                    kwargs["embed"] = convert_embed(kwargs["embed"])
                embeds = kwargs.get("embeds")
                if isinstance(embeds, (list, tuple)):
                    kwargs["embeds"] = [
                        convert_embed(e) if isinstance(e, discord.Embed) else e for e in embeds
                    ]
                return original(*args, **kwargs)

            setattr(wrapper, _MARKER, True)
            return wrapper

        patched = make(original)
        replaced = []
        for mod_name, mod in list(sys.modules.items()):
            if (mod_name == "discord" or mod_name.startswith("discord.")) and getattr(mod, name, None) is original:
                setattr(mod, name, patched)
                replaced.append(mod_name)
        log.debug("%s parcheado en: %s", name, ", ".join(sorted(replaced)))

    import discord.abc
    import discord.interactions
    import discord.message

    for module, name in (
        (discord.abc, "handle_message_parameters"),
        (discord.message, "handle_message_parameters"),
        (discord.interactions, "interaction_message_response_params"),
    ):
        _require(getattr(getattr(module, name, None), _MARKER, False), f"{module.__name__}.{name}")


# --------------------------------------------------------------------------- #
# Punto de entrada
# --------------------------------------------------------------------------- #


def apply(
    config: Optional[KlangConfig] = None, *, firewall: bool = True, shortcodes: Optional[bool] = None
) -> KlangConfig:
    """Hace que discord.py hable con Klang. Llámalo antes de crear el cliente.

    Parameters
    ----------
    config:
        Las direcciones de Klang. Por defecto, :meth:`KlangConfig.from_env`.
    firewall:
        Si es ``True`` (lo recomendado), bloquea cualquier petición a Discord:
        ver :mod:`klang_dpy.firewall`.
    shortcodes:
        Si es ``True``, los códigos de emoji como ``:game_die:`` se envían
        como el emoji Unicode, porque Klang no los dibuja: ver
        :mod:`klang_dpy.shortcodes`. Por defecto está activado, salvo que la
        variable de entorno ``KLANG_EMOJI_SHORTCODES`` valga ``0``: así se
        puede apagar sin tocar código el día que Klang los dibuje.

    Returns
    -------
    KlangConfig
        La configuración aplicada.

    Llamarlo otra vez con la misma configuración no hace nada; con otra,
    lanza ``RuntimeError``, porque los parches afectan a todo el proceso.
    """
    global _applied
    config = config or KlangConfig.from_env()
    if _applied is not None:
        if _applied != config:
            raise RuntimeError("klang_dpy ya se aplicó con otra configuración en este proceso.")
        return _applied

    import discord

    log.info("Aplicando klang_dpy a discord.py %s (API: %s)", discord.__version__, config.api_url)
    _patch_endpoints(config)
    _patch_jump_urls(config)
    _patch_oauth_url(config)
    _patch_converters(config)
    _patch_webhooks(config)
    _patch_with_counts()
    if shortcodes is None:
        import os

        shortcodes = os.environ.get("KLANG_EMOJI_SHORTCODES", "1").strip().lower() not in ("0", "false", "no")
    if shortcodes:
        _patch_shortcodes()
    else:
        log.info("Conversión de códigos de emoji desactivada")
    if firewall:
        from . import firewall as _firewall

        _firewall.install()

    _applied = config
    return config
