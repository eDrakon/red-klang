"""KlangCompat: ajusta Red a lo que Klang soporta hoy.

Los comandos que no pueden funcionar en Klang no se quitan: se bloquean con
un mensaje que explica por qué. Así desaparecen de la ayuda (Red oculta los
comandos cuyas comprobaciones fallan) y quien los escribe sabe qué pasa.
Fuente de cada motivo: https://docs.klang.gg/bots/compatibility/
"""

from __future__ import annotations

import functools
import logging
import sys
from typing import Any, Callable, Dict, Optional

import discord
import klang_dpy
from klang_dpy import firewall
from redbot.core import commands
from redbot.core.bot import Red
from redbot.core.commands.context import Context
from redbot.core.i18n import get_locale
from redbot.core.utils.chat_formatting import box, pagify

from .presence import fix_serverinfo, fix_userinfo

log = logging.getLogger("red.klang.compat")

#: Comandos de Red cuyo embed habla del estado de la gente, con el módulo
#: donde están definidos (para no tocar comandos de otros cogs con el mismo
#: nombre) y la función que lo retoca.
PRESENCE_FIXES: Dict[str, tuple] = {
    "userinfo": ("redbot.cogs.mod.names", fix_userinfo),
    "serverinfo": ("redbot.cogs.general.general", fix_serverinfo),
}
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


def _fix_presence_embed(ctx: Context, embed: discord.Embed) -> None:
    command = ctx.command
    if command is None:
        return
    entry = PRESENCE_FIXES.get(command.qualified_name)
    if entry is None:
        return
    module_name, fix = entry
    if getattr(command.callback, "__module__", None) != module_name:
        return
    translator = getattr(sys.modules.get(module_name), "_", None)
    if translator is None:
        return
    try:
        fix(embed, translator, get_locale())
    except Exception:
        log.exception("No se pudo retocar el embed de %s", command.qualified_name)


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
        if not self.bot.intents.presences:
            self._install_presence_fix()
        if self.bot.get_cog("Audio") is not None:
            log.warning("El cog Audio está cargado, pero no funciona en Klang: descárgalo con [p]unload audio.")

    async def cog_unload(self) -> None:
        self.bot.remove_check(self._klang_check)
        self._remove_presence_fix()

    # Sin presencias, userinfo y serverinfo dirían que todos están desconectados.
    # Mientras este cog está cargado, sus embeds se retocan justo antes de enviarse.

    def _install_presence_fix(self) -> None:
        original = Context.send
        if getattr(original, _SEND_MARKER, False):
            return

        @functools.wraps(original)
        async def send(ctx: Context, content: Any = None, **kwargs: Any) -> Any:
            embed = kwargs.get("embed")
            if isinstance(embed, discord.Embed):
                _fix_presence_embed(ctx, embed)
            return await original(ctx, content, **kwargs)

        setattr(send, _SEND_MARKER, True)
        Context.send = send
        self._original_send = original

    def _remove_presence_fix(self) -> None:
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
            f"Estado oculto: {'sí (userinfo, serverinfo)' if self._original_send else 'no'}",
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
