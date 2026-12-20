"""Cortafuegos: impide que el proceso hable con Discord.

Los parches cambian las direcciones que usa discord.py. Si alguna se quedara
sin cambiar (una versión nueva de la librería, un cog que construye una URL a
mano), una petición podría acabar en Discord con el token de Klang. Este
módulo corta cualquier petición de aiohttp, HTTP o WebSocket, a un dominio de
Discord antes de que salga, y lo registra sin escribir la URL entera (la ruta
de un webhook lleva su token).
"""

from __future__ import annotations

import functools
import logging
from typing import Any, Iterable

import yarl

__all__ = ("BLOCKED_DOMAINS", "DiscordRequestBlocked", "is_blocked_host", "install", "is_installed")

log = logging.getLogger("klang_dpy.firewall")

#: Dominios de Discord. Se bloquean también sus subdominios.
BLOCKED_DOMAINS: tuple[str, ...] = (
    "discord.com",
    "discord.gg",
    "discord.media",
    "discord.new",
    "discord.gift",
    "discordapp.com",
    "discordapp.net",
    "discordstatus.com",
    "dis.gd",
)

_MARKER = "_klang_dpy_guard"


class DiscordRequestBlocked(RuntimeError):
    """Algo intentó conectarse a Discord desde un bot configurado para Klang.

    Es un ``RuntimeError`` a propósito: discord.py reintenta los errores de red
    (``OSError``, ``aiohttp.ClientError``), y un error de configuración debe
    verse y parar, no repetirse en bucle.
    """


def is_blocked_host(host: str | None, domains: Iterable[str] = BLOCKED_DOMAINS) -> bool:
    if not host:
        return False
    host = host.lower().rstrip(".")
    return any(host == d or host.endswith("." + d) for d in domains)


def is_installed() -> bool:
    import aiohttp

    return getattr(aiohttp.ClientSession._request, _MARKER, False)


def _host_of(url: Any) -> str | None:
    try:
        return yarl.URL(str(url)).host
    except (ValueError, TypeError):
        return None


def _block(method: str, host: str | None) -> None:
    if is_blocked_host(host):
        log.error(
            "Bloqueada una petición %s a %s: este bot está configurado para Klang "
            "y no debe hablar con Discord. Probablemente falta un parche.",
            method,
            host,
        )
        raise DiscordRequestBlocked(f"Petición a {host} bloqueada por klang_dpy")


def install() -> None:
    """Pone el cortafuegos. Llamarlo dos veces no hace nada.

    Cubre ``aiohttp``, que usa discord.py para la API, el gateway y los
    webhooks, y ``requests`` si está instalado, que usa ``discord.SyncWebhook``.
    """
    import aiohttp

    original = aiohttp.ClientSession._request  # interno de aiohttp: lo usan request() y ws_connect()
    if not getattr(original, _MARKER, False):

        @functools.wraps(original)
        async def _request(self: aiohttp.ClientSession, method: str, str_or_url: Any, *args: Any, **kwargs: Any) -> Any:
            _block(method, _host_of(str_or_url))
            return await original(self, method, str_or_url, *args, **kwargs)

        setattr(_request, _MARKER, True)
        aiohttp.ClientSession._request = _request  # type: ignore[method-assign]

    try:
        import requests
    except ImportError:
        return
    original_sync = requests.Session.request
    if not getattr(original_sync, _MARKER, False):

        @functools.wraps(original_sync)
        def request(self: requests.Session, method: str, url: Any, *args: Any, **kwargs: Any) -> Any:
            _block(method, _host_of(url))
            return original_sync(self, method, url, *args, **kwargs)

        setattr(request, _MARKER, True)
        requests.Session.request = request  # type: ignore[method-assign]
