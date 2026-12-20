"""``red-klang``: arranca Red-DiscordBot conectado a Klang.

Acepta los mismos argumentos que ``redbot``. Antes de cargar Red:

1. aplica :mod:`klang_dpy` (direcciones de Klang y cortafuegos);
2. registra la carpeta de cogs de este paquete, para poder cargar ``klangcompat``;
3. añade ``--disable-privileged-intent presences``, porque Klang cierra la
   conexión (``4014``) a quien pide el intent de presencias, y
   ``--load-cogs klangcompat``.

Variables de entorno:

``KLANG_ALLOW_PRESENCES=1``
    No apaga el intent de presencias (para cuando Klang lo ofrezca).
``RED_KLANG_NO_COMPAT_COG=1``
    No carga ``klangcompat`` automáticamente.
"""

from __future__ import annotations

import asyncio
import functools
import logging
import os
import sys
from pathlib import Path
from typing import List, Sequence

import klang_dpy

log = logging.getLogger("red.klang")

COGS_DIR = Path(__file__).resolve().parent / "cogs"
COMPAT_COG = "klangcompat"
_MARKER = "_red_klang_patched"


def _env_flag(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in {"1", "true", "yes", "on"}


def build_argv(args: Sequence[str]) -> List[str]:
    """Añade a los argumentos de ``redbot`` los que necesita Klang."""
    result = list(args)
    if not _env_flag("KLANG_ALLOW_PRESENCES"):
        # Va al final para ganar a un --enable-privileged-intent presences anterior.
        result += ["--disable-privileged-intent", "presences"]
    if not _env_flag("RED_KLANG_NO_COMPAT_COG"):
        result += ["--load-cogs", COMPAT_COG]
    return result


def register_cog_path() -> None:
    # Interno de Red (redbot.core._cog_manager): la lista de rutas temporales
    # que [p]addpath usa sin guardar. Así klangcompat se carga como cualquier
    # cog sin copiarlo a la carpeta de datos de la instancia.
    from redbot.core import _cog_manager

    if COGS_DIR not in _cog_manager._TEMP_PATHS:
        _cog_manager._TEMP_PATHS.append(COGS_DIR)


def ensure_compat_cog() -> None:
    """Carga KlangCompat aunque Red se salte la carga de cogs.

    En el primer arranque de una instancia (y cada vez que cambia la versión
    menor de Python), Red no carga ningún cog, tampoco los de ``--load-cogs``.
    Aquí se envuelve ``Red._pre_connect``, interno de Red y el sitio donde
    carga los cogs, para cargar KlangCompat al final si no lo está.
    """
    from redbot.core.bot import Red

    original = Red._pre_connect
    if getattr(original, _MARKER, False):
        return

    @functools.wraps(original)
    async def _pre_connect(self: Red) -> None:
        await original(self)
        if self.get_cog("KlangCompat") is not None:
            return
        try:
            spec = await self._cog_mgr.find_cog(COMPAT_COG)
            if spec is None:
                log.error("No se encontró el cog %s en %s", COMPAT_COG, COGS_DIR)
                return
            await asyncio.wait_for(self.load_extension(spec), 30)
            log.info("Cargado %s (red-klang)", COMPAT_COG)
        except Exception:
            log.exception("No se pudo cargar %s", COMPAT_COG)

    setattr(_pre_connect, _MARKER, True)
    Red._pre_connect = _pre_connect  # type: ignore[method-assign]


def main() -> None:
    klang_dpy.apply()
    register_cog_path()
    if not _env_flag("RED_KLANG_NO_COMPAT_COG"):
        ensure_compat_cog()
    sys.argv = [sys.argv[0], *build_argv(sys.argv[1:])]

    from redbot.__main__ import main as red_main

    red_main()


if __name__ == "__main__":
    main()
