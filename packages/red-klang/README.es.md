# red-klang

[English](README.md) · **Español**

> **No oficial.** No es un proyecto de Cog Creators (los autores de Red), de Klang ni de Discord.
> Si algo falla en Klang, no pidas soporte en el servidor de Red.

Arranca [Red-DiscordBot](https://github.com/Cog-Creators/Red-DiscordBot) conectado a
[Klang](https://klang.gg), sin modificar Red: instala Red normal y añade una capa encima.

## Uso

```sh
pip install ./packages/klang-dpy ./packages/red-klang
redbot-setup                                   # crea la instancia, como siempre
red-klang <instancia> --owner <tu ID de Klang>
```

`red-klang` acepta los mismos argumentos que `redbot`. Además:

1. aplica [klang-dpy](../klang-dpy) (direcciones de Klang y cortafuegos contra Discord);
2. añade `--disable-privileged-intent presences`: Klang aún no tiene el intent de presencias y
   cierra la conexión a quien lo pide;
3. carga el cog **KlangCompat**.

En el portal de desarrolladores de Klang hay que activar los intents **Members** y **Message
content**.

## KlangCompat

Bloquea, con un mensaje que explica el motivo, lo que no puede funcionar en Klang. Esos comandos
también desaparecen de la ayuda.

- El cog **Audio** y los comandos de voz (`voicekick`, `voiceban`, `voicemute`…): los bots de
  Klang no pueden usar voz todavía.
- `softban`: en Klang banear no borra mensajes.
- `set bot avatar`, `set bot banner`, `set bot username`: se cambian en el portal de Klang.
- `set status playing/listening/watching/…`: Klang ignora las actividades; `set status online`,
  `idle`, `dnd` e `invisible` sí funcionan.

Además, como Klang no da presencias a los bots, `userinfo` dice que el estado no está disponible en
vez de mostrar a todo el mundo desconectado. `serverinfo` muestra cuánta gente hay en línea, según
la API de Klang (que lo actualiza cada minuto); si esa consulta falla, muestra solo el número de
miembros.

`[p]info` incluye una línea con la versión de red-klang y un enlace a este repositorio. Los créditos
de Red se quedan como están.

Comandos del dueño: `[p]klang info` (direcciones, intents, cortafuegos) y
`[p]klang unsupported` (la lista de arriba).

## Variables de entorno

| Variable | Efecto |
|---|---|
| `KLANG_ALLOW_PRESENCES=1` | No apaga el intent de presencias (para cuando Klang lo ofrezca) |
| `RED_KLANG_NO_COMPAT_COG=1` | No carga KlangCompat automáticamente |
| `KLANG_API_URL`, `KLANG_GATEWAY_URL`, `KLANG_CDN_URL`, `KLANG_APP_URL` | Otras direcciones de Klang |

## Límites conocidos

- **Servidores de más de 250 miembros:** Klang acepta la petición de la lista de miembros pero
  aún no la responde, así que la caché de miembros queda incompleta, y discord.py espera unos
  segundos por cada servidor así al arrancar.
- **Banear por ID** a alguien que no está en el servidor (`ban` con un ID, `massban`) falla:
  Klang solo deja banear a miembros.
- **Mensajes directos:** solo con personas que comparten servidor con el bot y aceptan DMs.
- **Datos:** los IDs de Klang no son los de Discord; una instancia de Red usada en Discord no se
  puede pasar a Klang.
- **Cogs de terceros** que usan voz, presencias, invitaciones, foros o la lista de quién
  reaccionó no funcionarán.

## Licencia

GPL v3, como Red.
