"""klang_dpy: hace que un bot de discord.py hable con Klang en vez de con Discord.

Uso::

    import klang_dpy
    klang_dpy.apply()  # antes de crear el cliente

    import discord
    client = discord.Client(intents=discord.Intents.default())
    client.run(TOKEN_DE_KLANG)

Proyecto no oficial: no es de Discord, ni de Klang, ni de los autores de
discord.py.
"""

from .config import KlangConfig
from .firewall import DiscordRequestBlocked
from .ids import ID_SHIFT, normalize_id
from .patches import applied_config, apply, rewrite_klang_link

__all__ = (
    "KlangConfig",
    "DiscordRequestBlocked",
    "ID_SHIFT",
    "normalize_id",
    "apply",
    "applied_config",
    "rewrite_klang_link",
    "__version__",
)

__version__ = "0.1.0"

#: Versiones de discord.py contra las que se escribieron los parches.
TESTED_DISCORD_PY = ("2.7.1",)
