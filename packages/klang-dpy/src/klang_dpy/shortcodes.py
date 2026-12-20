"""Códigos de emoji (``:game_die:``) convertidos a Unicode antes de enviar.

El cliente de Discord dibuja como emoji los códigos ``:nombre:`` que llegan en
el texto de un mensaje, y muchos bots (Red entre ellos) cuentan con ello. Klang
los muestra tal cual. Aquí se cambian por el emoji Unicode, que se ve igual en
las dos plataformas.

No se tocan los bloques de código, el código en línea, lo que va entre ``<>``
(menciones, emojis propios ``<:nombre:id>``, marcas de tiempo) ni las URLs.
Un código que no corresponde a ningún emoji se queda como está.
"""

from __future__ import annotations

import re
from typing import Any

import emoji

__all__ = ("convert", "convert_embed")

_PROTECTED = re.compile(r"```.*?```|`[^`\n]*`|<[^<>\s]*>|https?://\S+", re.DOTALL)


def _emojize(text: str) -> str:
    if ":" not in text:
        return text
    return emoji.emojize(text, language="alias")


def convert(text: str) -> str:
    """Devuelve ``text`` con los códigos ``:nombre:`` cambiados por su emoji."""
    if not text or text.count(":") < 2:
        return text
    out = []
    pos = 0
    for match in _PROTECTED.finditer(text):
        out.append(_emojize(text[pos : match.start()]))
        out.append(match.group())
        pos = match.end()
    out.append(_emojize(text[pos:]))
    return "".join(out)


def _convert_value(data: Any, key: str) -> None:
    value = data.get(key)
    if isinstance(value, str):
        data[key] = convert(value)


def convert_embed(embed: Any) -> Any:
    """Una copia de ``embed`` con los códigos convertidos. El original no cambia."""
    data = embed.to_dict()
    _convert_value(data, "title")
    _convert_value(data, "description")
    for section, key in (("footer", "text"), ("author", "name")):
        if isinstance(data.get(section), dict):
            _convert_value(data[section], key)
    for field in data.get("fields") or ():
        _convert_value(field, "name")
        _convert_value(field, "value")
    return type(embed).from_dict(data)
