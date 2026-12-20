"""Sin presencias, Red cree que todo el mundo está desconectado.

Klang no da presencias a los bots, así que ``!userinfo`` diría «Chilling in
offline status» de cualquiera y ``!serverinfo`` contaría 0 personas en línea.
Estas funciones retocan esos embeds para que no digan algo falso: quitan el
estado y el recuento de conectados, y dejan el resto como está.

Se comparan los textos que pone Red pasándolos por el traductor de cada cog,
así que funcionan con cualquier idioma configurado en Red.
"""

from __future__ import annotations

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


def fix_serverinfo(embed: discord.Embed, tr: Translator, locale: str) -> bool:
    """Cambia «Users online: 0/N» por el número de miembros. Devuelve si cambió algo."""
    texts = _texts(locale)
    users_online = tr("Users online")
    members_title = tr("Members:")
    humans_label = tr("Humans: ").strip()
    changed = False
    for index, field in enumerate(embed.fields):
        value = field.value or ""
        if field.name == users_online and "/" in value:
            # Vista corta: «0/2» → «2».
            embed.set_field_at(index, name=texts["members"], value=value.split("/", 1)[1], inline=field.inline)
            changed = True
        elif field.name == members_title:
            # Vista detallada: se queda solo la línea de personas y bots.
            kept = [line for line in value.split("\n") if humans_label and humans_label in line]
            if kept:
                embed.set_field_at(index, name=field.name, value="\n".join(kept), inline=field.inline)
                changed = True
    return changed
