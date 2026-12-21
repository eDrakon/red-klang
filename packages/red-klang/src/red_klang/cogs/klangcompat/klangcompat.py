"""KlangCompat: ajusta Red a lo que Klang soporta hoy.

Los comandos que no pueden funcionar en Klang no se quitan: se bloquean con
un mensaje que explica por qué. Así desaparecen de la ayuda (Red oculta los
comandos cuyas comprobaciones fallan) y quien los escribe sabe qué pasa.
Fuente de cada motivo: https://docs.klang.gg/bots/compatibility/
"""

from __future__ import annotations

import asyncio
import functools
import logging
import sys
from typing import Any, Callable, Dict, Optional

import aiohttp
import discord
import klang_dpy
from klang_dpy import firewall
from redbot.core import commands
from redbot.core.bot import Red
from redbot.core.commands.context import Context
from redbot.core.i18n import get_locale
from redbot.core.utils.chat_formatting import box, humanize_number, pagify

from . import about
from .presence import fix_serverinfo, fix_userinfo

log = logging.getLogger("red.klang.compat")

#: Comandos de Red cuya respuesta se retoca, con el módulo donde están
#: definidos (para no tocar comandos de otros cogs con el mismo nombre).
ADJUSTED_COMMANDS: Dict[str, str] = {
    "info": "redbot.core.core_commands",
    "userinfo": "redbot.cogs.mod.names",
    "serverinfo": "redbot.cogs.general.general",
}
#: Segundos que `serverinfo` espera el recuento de gente en línea.
ONLINE_COUNT_TIMEOUT = 5
_SEND_MARKER = "_klangcompat_send"

_VOICE = "Los bots de Klang todavía no pueden usar canales de voz."
_PROFILE = (
    "Klang todavía no deja que un bot cambie su perfil por la API. "
    "Cámbialo en el portal de desarrolladores: https://app.klang.gg/developers"
)
_ACTIVITY = (
    "Klang ignora las actividades (jugando, escuchando…). "
    "Solo se aplica el estado: usa `set status online`, `idle`, `dnd` o `invisible`."
)

#: Comandos (nombre completo) que no funcionan en Klang, y por qué.
UNSUPPORTED_COMMANDS: Dict[str, str] = {
    "voicekick": _VOICE,
    "voiceban": _VOICE,
    "voiceunban": _VOICE,
    "voicemute": _VOICE,
    "voiceunmute": _VOICE,
    "softban": (
        "En Klang banear no borra mensajes, así que `softban` solo expulsaría. "
        "Usa `kick`, y `cleanup` para borrar mensajes."
    ),
    "set bot avatar": _PROFILE,
    "set bot avatar remove": _PROFILE,
    "set bot banner": _PROFILE,
    "set bot banner remove": _PROFILE,
    "set bot username": _PROFILE,
    "set status streaming": _ACTIVITY,
    "set status playing": _ACTIVITY,
    "set status listening": _ACTIVITY,
    "set status watching": _ACTIVITY,
    "set status competing": _ACTIVITY,
    "set status custom": _ACTIVITY,
}

#: Cogs enteros que no funcionan en Klang, y por qué.
UNSUPPORTED_COGS: Dict[str, str] = {
    "Audio": _VOICE + " El cog Audio no funciona en Klang.",
}


def unsupported_reason(command: Optional[commands.Command]) -> Optional[str]:
    if command is None:
        return None
    reason = UNSUPPORTED_COMMANDS.get(command.qualified_name)
    if reason is None and command.cog is not None:
        reason = UNSUPPORTED_COGS.get(command.cog.qualified_name)
    return reason


async def _online_count(ctx: Context) -> Optional[str]:
    """Cuánta gente hay en línea en el servidor, según Klang, o None si no se sabe.

    Klang no dice a los bots quién está en línea, pero sí cuántos son.
    """
    if ctx.guild is None:
        return None
    try:
        guild = await asyncio.wait_for(
            ctx.bot.fetch_guild(ctx.guild.id, with_counts=True), timeout=ONLINE_COUNT_TIMEOUT
        )
    except (discord.HTTPException, aiohttp.ClientError, OSError, asyncio.TimeoutError) as exc:
        log.warning("Klang no dio el recuento de gente en línea: %s", exc or type(exc).__name__)
        return None
    count = guild.approximate_presence_count
    return None if count is None else humanize_number(count)


async def _adjust_response(ctx: Context, content: Any, embed: Any) -> Any:
    """Retoca el embed en el sitio y devuelve el texto que hay que enviar."""
    command = ctx.command
    if command is None:
        return content
    name = command.qualified_name
    module_name = ADJUSTED_COMMANDS.get(name)
    if module_name is None or getattr(command.callback, "__module__", None) != module_name:
        return content
    translator = getattr(sys.modules.get(module_name), "_", None)
    if translator is None:
        return content
    has_embed = isinstance(embed, discord.Embed)
    try:
        if name == "info":
            if has_embed:
                about.add_to_embed(embed, translator, get_locale())
            elif isinstance(content, str):
                return about.add_to_text(content, translator, get_locale())
        elif has_embed and not ctx.bot.intents.presences:
            if name == "userinfo":
                fix_userinfo(embed, translator, get_locale())
            else:
                fix_serverinfo(embed, translator, get_locale(), await _online_count(ctx))
    except Exception:
        log.exception("No se pudo retocar la respuesta de %s", name)
    return content


class KlangCompat(commands.Cog):
    """Ajusta Red a Klang: bloquea lo que Klang no soporta y muestra el estado."""

    def __init__(self, bot: Red) -> None:
        super().__init__()
        self.bot = bot
        self._original_send: Optional[Callable[..., Any]] = None

    async def red_delete_data_for_user(self, **kwargs) -> None:
        """Este cog no guarda datos de usuarios."""
        return

    async def cog_load(self) -> None:
        self.bot.add_check(self._klang_check)
        self._install_send_patch()
        if self.bot.get_cog("Audio") is not None:
            log.warning("El cog Audio está cargado, pero no funciona en Klang: descárgalo con [p]unload audio.")

    async def cog_unload(self) -> None:
        self.bot.remove_check(self._klang_check)
        self._remove_send_patch()

    # Mientras este cog está cargado, las respuestas de ADJUSTED_COMMANDS se
    # retocan justo antes de enviarse: info nombra esta adaptación y, si no hay
    # presencias, userinfo y serverinfo no dicen que todos están desconectados.

    def _install_send_patch(self) -> None:
        original = Context.send
        if getattr(original, _SEND_MARKER, False):
            return

        @functools.wraps(original)
        async def send(ctx: Context, content: Any = None, **kwargs: Any) -> Any:
            content = await _adjust_response(ctx, content, kwargs.get("embed"))
            return await original(ctx, content, **kwargs)

        setattr(send, _SEND_MARKER, True)
        Context.send = send
        self._original_send = original

    def _remove_send_patch(self) -> None:
        if self._original_send is not None and getattr(Context.send, _SEND_MARKER, False):
            Context.send = self._original_send
        self._original_send = None

    async def _klang_check(self, ctx: commands.Context) -> bool:
        reason = unsupported_reason(ctx.command)
        if reason is not None:
            raise commands.UserFeedbackCheckFailure(reason)
        return True

    @commands.Cog.listener()
    async def on_cog_add(self, cog: commands.Cog) -> None:
        reason = UNSUPPORTED_COGS.get(cog.qualified_name)
        if reason:
            log.warning("Se cargó %s: %s", cog.qualified_name, reason)

    @commands.group(name="klang")
    @commands.is_owner()
    async def klang(self, ctx: commands.Context) -> None:
        """Información sobre Red en Klang."""

    @klang.command(name="info")
    async def klang_info(self, ctx: commands.Context) -> None:
        """Muestra las direcciones, los intents y el estado del cortafuegos."""
        config = klang_dpy.applied_config()
        intents = self.bot.intents
        lines = [
            f"klang_dpy:     {klang_dpy.__version__}",
            f"discord.py:    {discord.__version__}",
            f"API:           {config.api_url if config else 'SIN APLICAR'}",
            f"Gateway:       {config.gateway_url if config else '-'}",
            f"Imágenes:      {config.cdn_url if config else '-'}",
            f"Cortafuegos:   {'activo' if firewall.is_installed() else 'INACTIVO'}",
            f"Members:       {'sí' if intents.members else 'no'}",
            f"Message cont.: {'sí' if intents.message_content else 'no'}",
            f"Presences:     {'sí' if intents.presences else 'no'}",
            f"Estado oculto: {'no' if intents.presences else 'sí (userinfo; serverinfo solo da el total)'}",
            f"Servidores:    {len(self.bot.guilds)} (máximo 100 hasta verificar el bot)",
        ]
        await ctx.send(box("\n".join(lines)))

    @klang.command(name="unsupported", aliases=["nosoportado"])
    async def klang_unsupported(self, ctx: commands.Context) -> None:
        """Lista los comandos y cogs que este cog bloquea en Klang."""
        lines = [f"{name}: {reason}" for name, reason in UNSUPPORTED_COMMANDS.items()]
        lines += [f"[cog] {name}: {reason}" for name, reason in UNSUPPORTED_COGS.items()]
        for page in pagify("\n".join(lines), page_length=1900):
            await ctx.send(box(page))
