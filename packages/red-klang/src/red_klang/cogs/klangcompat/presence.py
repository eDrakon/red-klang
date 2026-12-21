"""Sin presencias, Red cree que todo el mundo está desconectado.

Klang no da presencias a los bots, así que ``!userinfo`` diría «Chilling in
offline status» de cualquiera y ``!serverinfo`` contaría 0 personas en línea.
Estas funciones retocan esos embeds para que no digan algo falso: quitan el
estado de cada persona, ponen el recuento de conectados que da la API de Klang
(o lo quitan si no se sabe) y dejan el resto como está.

Se comparan los textos que pone Red pasándolos por el traductor de cada cog,
así que funcionan con cualquier idioma configurado en Red.
"""

from __future__ import annotations

import re
from typing import Callable, Optional

import discord

Translator = Callable[[str], str]

_STATUS_EMOJIS = (
    "\N{LARGE GREEN CIRCLE}",
    "\N{LARGE ORANGE CIRCLE}",
    "\N{LARGE RED CIRCLE}",
    "\N{MEDIUM WHITE CIRCLE}\N{VARIATION SELECTOR-16}",
    "\N{MEDIUM WHITE CIRCLE}",
    "\N{LARGE PURPLE CIRCLE}",
)

_TEXTS = {
    "es": {"unavailable": "Estado no disponible en Klang", "members": "Miembros"},
    "en": {"unavailable": "Status not available on Klang", "members": "Members"},
}


def _texts(locale: str) -> dict:
    return _TEXTS["es" if locale.lower().startswith("es") else "en"]


def _strip_status_emoji(name: Optional[str]) -> Optional[str]:
    if not name:
        return name
    for emoji in _STATUS_EMOJIS:
        if name.startswith(emoji + " "):
            return name[len(emoji) + 1 :]
    return name


def fix_userinfo(embed: discord.Embed, tr: Translator, locale: str) -> bool:
    """Quita el estado inventado del embed de ``userinfo``. Devuelve si cambió algo."""
    offline_text = tr("Chilling in {} status").format(discord.Status.offline)
    changed = False
    if embed.description == offline_text:
        embed.description = _texts(locale)["unavailable"]
        changed = True
    name = embed.author.name
    stripped = _strip_status_emoji(name)
    if stripped != name:
        embed.set_author(name=stripped, url=embed.author.url, icon_url=embed.author.icon_url)
        changed = True
    return changed


def fix_serverinfo(embed: discord.Embed, tr: Translator, locale: str, online: Optional[str] = None) -> bool:
    """Corrige «Users online: 0/N». Devuelve si cambió algo.

    Con ``online`` (el recuento de Klang, ya con formato) pone ese número. Sin
    él, deja solo el número de miembros.
    """
    texts = _texts(locale)
    users_online = tr("Users online")
    members_title = tr("Members:")
    humans_label = tr("Humans: ").strip()
    changed = False
    for index, field in enumerate(embed.fields):
        value = field.value or ""
        if field.name == users_online and "/" in value:
            # Vista corta: «0/2» → «1/2», o «2» si no hay recuento.
            total = value.split("/", 1)[1]
            if online is not None:
                embed.set_field_at(index, name=field.name, value=f"{online}/{total}", inline=field.inline)
            else:
                embed.set_field_at(index, name=texts["members"], value=total, inline=field.inline)
            changed = True
        elif field.name == members_title:
            # Vista detallada: el total en línea, si se sabe, y la línea de personas
            # y bots. El desglose por estado (verde, naranja…) no se puede saber.
            lines = value.split("\n")
            kept = [line for line in lines if humans_label and humans_label in line]
            if kept:
                if online is not None:
                    total_line, found = re.subn(r"\*\*[^*/]*/", lambda _: f"**{online}/", lines[0], count=1)
                    if found:
                        kept.insert(0, total_line)
                embed.set_field_at(index, name=field.name, value="\n".join(kept), inline=field.inline)
                changed = True
    return changed
