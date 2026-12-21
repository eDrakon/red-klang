# klang-dpy

[English](README.md) · **Español**

> **No oficial.** No es un proyecto de Discord, de Klang ni de los autores de discord.py.

Parches para que un bot hecho con [discord.py](https://github.com/Rapptz/discord.py) funcione en
[Klang](https://klang.gg). Klang habla el mismo protocolo que la API v10 de Discord
([documentación](https://docs.klang.gg/bots/)), así que basta con cambiar las direcciones que
discord.py lleva escritas en su código.

## Uso

```python
import klang_dpy
klang_dpy.apply()  # antes de crear el cliente

import discord

client = discord.Client(intents=discord.Intents.default())
client.run("TOKEN_DE_KLANG")
```

## Qué cambia

| Qué | Antes | Después |
|---|---|---|
| API REST | `discord.com/api/v10` | `api.klang.gg/api/v10` |
| Gateway | `gateway.discord.gg` | `bot-gateway.klang.gg` |
| Imágenes (avatares, iconos, emojis) | `cdn.discordapp.com` | `media.klangcdn.com` |
| `jump_url` de mensajes, canales e hilos | `discord.com/channels/…` | `app.klang.gg/channels/…` |
| `discord.utils.oauth_url()` | `discord.com/oauth2/authorize` | `app.klang.gg/oauth2/authorize` (el enlace de instalación del portal) |
| `Webhook.url` | `discord.com/api/webhooks/…` | `api.klang.gg/api/v10/webhooks/…` |
| `Webhook.from_url()` | Solo URLs de Discord | También URLs de Klang |
| Conversores de mensajes y canales | Solo enlaces de Discord | También enlaces de `app.klang.gg`, con el ID que ve el bot o el de la barra de direcciones |
| `with_counts` en `fetch_guild()` y `fetch_guilds()` | `1` / `0` (Klang lo rechaza) | `true` / `false` |
| Códigos de emoji en lo que se envía | `:game_die:` (Klang lo muestra como texto) | 🎲 |

## Códigos de emoji

El cliente de Discord dibuja los códigos `:nombre:` como emoji, y muchos bots cuentan con ello.
Klang los muestra como texto, así que `apply()` los cambia por el emoji Unicode en el texto y los
embeds de todo lo que se envía (mensajes, ediciones, webhooks e interacciones). No toca los bloques
de código, el código en línea, lo que va entre `<>` (menciones, emojis propios, marcas de tiempo)
ni las URLs.

Si Klang empieza a dibujarlos, se apaga sin tocar código con `KLANG_EMOJI_SHORTCODES=0`, o con
`klang_dpy.apply(shortcodes=False)`.

## Cortafuegos

`apply()` también bloquea cualquier petición a un dominio de Discord (`discord.com`,
`discord.gg`, `discordapp.com`, `discordapp.net`…) hecha con `aiohttp` o `requests`. Si algo se
quedara sin parchear, la petición falla con `klang_dpy.DiscordRequestBlocked` en vez de llevar el
token de Klang a Discord. El registro dice el dominio, nunca la URL entera, porque la de un
webhook contiene su token.

Se puede desactivar con `klang_dpy.apply(firewall=False)`, pero no es recomendable.

## Configuración

Las direcciones se pueden cambiar con variables de entorno, por ejemplo para un entorno de
pruebas: `KLANG_API_URL`, `KLANG_GATEWAY_URL`, `KLANG_CDN_URL`, `KLANG_APP_URL`. También se
puede pasar un `klang_dpy.KlangConfig` a `apply()`.

## Límites

- Los parches se escribieron contra **discord.py 2.7.1**. Si una versión cambia algo de lo que
  tocan, `apply()` falla al arrancar en vez de dejar una dirección sin cambiar.
- Afectan a todo el proceso: no se puede tener un cliente en Discord y otro en Klang en el mismo
  proceso.
- No cambian `Invite.url` (`discord.gg/…`): la documentación de Klang no dice el formato de sus
  invitaciones.
- Lo que Klang no tiene (voz, presencias, foros…) sigue sin funcionar. Ver la
  [tabla de compatibilidad](https://docs.klang.gg/bots/compatibility/).

## Licencia

MIT.
