"""Direcciones de Klang que usan los parches."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from urllib.parse import urlsplit

__all__ = ("KlangConfig",)


@dataclass(frozen=True)
class KlangConfig:
    """Las direcciones de Klang.

    Los valores por defecto son los que publica la documentación de Klang
    (https://docs.klang.gg/bots/libraries/). Cada uno se puede cambiar con una
    variable de entorno, por ejemplo para un entorno de pruebas.
    """

    #: API REST, con la versión incluida.
    api_url: str = "https://api.klang.gg/api/v10"
    #: Gateway (WebSocket) de los bots.
    gateway_url: str = "wss://bot-gateway.klang.gg/"
    #: CDN de imágenes: avatares, iconos, emojis, stickers.
    cdn_url: str = "https://media.klangcdn.com"
    #: Aplicación web, para los enlaces a canales y mensajes.
    app_url: str = "https://app.klang.gg"

    @classmethod
    def from_env(cls) -> "KlangConfig":
        """Lee ``KLANG_API_URL``, ``KLANG_GATEWAY_URL``, ``KLANG_CDN_URL`` y ``KLANG_APP_URL``."""
        defaults = cls()
        return cls(
            api_url=os.environ.get("KLANG_API_URL", defaults.api_url).rstrip("/"),
            gateway_url=os.environ.get("KLANG_GATEWAY_URL", defaults.gateway_url),
            cdn_url=os.environ.get("KLANG_CDN_URL", defaults.cdn_url).rstrip("/"),
            app_url=os.environ.get("KLANG_APP_URL", defaults.app_url).rstrip("/"),
        )

    @property
    def api_root(self) -> str:
        """La API sin la versión, p. ej. ``https://api.klang.gg/api``."""
        return re.sub(r"/v\d+$", "", self.api_url.rstrip("/"))

    @property
    def api_host(self) -> str:
        return urlsplit(self.api_url).hostname or ""

    @property
    def app_host(self) -> str:
        return urlsplit(self.app_url).hostname or ""
