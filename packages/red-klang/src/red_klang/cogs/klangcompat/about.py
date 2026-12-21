"""Añade a ``!info`` una línea que dice que el bot usa esta adaptación.

El resto de la respuesta, con los créditos de Red, se deja como está.
"""

from __future__ import annotations

from typing import Callable

import discord
import red_klang

Translator = Callable[[str], str]

REPO_URL = "https://github.com/eDrakon/red-klang"

_TEXTS = {
    "es": {"title": "Red en Klang", "note": "adaptación no oficial"},
    "en": {"title": "Red on Klang", "note": "unofficial adaptation"},
}


def _texts(locale: str) -> dict:
    return _TEXTS["es" if locale.lower().startswith("es") else "en"]


def add_to_embed(embed: discord.Embed, tr: Translator, locale: str) -> bool:
    """Pone el campo justo antes de «About Red». Devuelve si lo añadió."""
    about_red = tr("About Red")
    texts = _texts(locale)
    for index, field in enumerate(embed.fields):
        if field.name == about_red:
            embed.insert_field_at(
                index,
                name=texts["title"],
                value=f"[red-klang {red_klang.__version__}]({REPO_URL}) · {texts['note']}",
                inline=False,
            )
            return True
    return False


def add_to_text(content: str, tr: Translator, locale: str) -> str:
    """Lo mismo para la respuesta sin embed, que Red manda en varios mensajes."""
    if not content.startswith(tr("**About Red**\n")):
        return content
    texts = _texts(locale)
    return f"**{texts['title']}**\nred-klang {red_klang.__version__} · {texts['note']}\n<{REPO_URL}>\n\n{content}"
