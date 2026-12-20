"""IDs de Klang.

Klang usa snowflakes como Discord, pero con su reloj empezando el 1 de enero
de 2025. Para que las librerías calculen bien las fechas, la API de bots da
cada ID desplazado por una constante (ver
https://docs.klang.gg/bots/differences/#ids). La barra de direcciones de la
app, en cambio, muestra el número sin desplazar.
"""

from __future__ import annotations

__all__ = ("DISCORD_EPOCH_MS", "KLANG_EPOCH_MS", "ID_SHIFT", "normalize_id")

DISCORD_EPOCH_MS = 1420070400000  # 2015-01-01T00:00:00Z
KLANG_EPOCH_MS = 1735689600000  # 2025-01-01T00:00:00Z

#: Lo que Klang suma a cada ID antes de dárselo a un bot: 1323802873036800000.
ID_SHIFT = (KLANG_EPOCH_MS - DISCORD_EPOCH_MS) << 22


def normalize_id(value: int) -> int:
    """Devuelve el ID que ve el bot, tanto si llega desplazado como si no.

    Un ID desplazado nunca es menor que :data:`ID_SHIFT`, y uno sin desplazar
    lo es hasta 2035 (diez años después de la época de Klang), así que la
    comparación basta para distinguirlos.
    """
    return value + ID_SHIFT if 0 <= value < ID_SHIFT else value
