# Red para Klang (no oficial)

Herramientas para usar bots de Python en [Klang](https://klang.gg), una plataforma de chat cuya
API de bots habla el mismo protocolo que la API v10 de Discord.

> **No oficial.** Este proyecto no es de Discord, de Klang, de Cog Creators (Red) ni de los autores
> de discord.py, y ninguno lo respalda. No usa marcas ni logotipos de ninguno de ellos.

## Qué hay

| Carpeta | Qué es | Licencia |
|---|---|---|
| [`packages/klang-dpy`](packages/klang-dpy) | Parches para que cualquier bot de discord.py hable con Klang, con un cortafuegos que impide hablar con Discord | MIT |
| [`packages/red-klang`](packages/red-klang) | Red-DiscordBot en Klang: lanzador y cog `KlangCompat` | GPL v3 |
| [`docker/`](docker) | Imagen Alpine de red-klang | GPL v3 |

## Imagen de contenedor

```sh
cp .env.example .env        # rellena RED_TOKEN, RED_OWNER y RED_PREFIX
podman compose up -d --build
podman compose logs -f
```

O sin compose:

```sh
podman build -f docker/Dockerfile.alpine -t red-klang:alpine .
podman run -d --name red-klang --env-file .env -v red-klang-data:/data red-klang:alpine
```

La primera vez, el contenedor crea la instancia de Red en el volumen `/data`. Las siguientes,
arranca con lo que ya hay. Para entrar en el contenedor: `podman exec -it red-klang sh`.

El contenedor corre como el usuario `red` (UID 1000). Con un volumen con nombre no hay que hacer
nada. Si montas una carpeta del equipo en `/data`, tiene que poder escribir en ella ese usuario.

| Variable | Para qué |
|---|---|
| `RED_TOKEN` | Token del bot, del portal de desarrolladores de Klang |
| `RED_OWNER` | Tu ID de Klang ("Copy ID" en la app) |
| `RED_PREFIX` | Prefijos, separados por espacios |
| `RED_INSTANCE` | Nombre de la instancia (por defecto `klang`) |
| `KLANG_EMOJI_SHORTCODES` | `0` para no convertir `:emoji:` a Unicode (por si Klang empieza a dibujarlos) |
| `KLANG_ALLOW_PRESENCES` | `1` para pedir presencias, solo si Klang llega a darlas a los bots |
| `RED_KLANG_NO_COMPAT_COG` | `1` para no cargar `KlangCompat` |

El enlace para añadir el bot a un servidor sale en los registros al arrancar (`Invite URL`) y con
el comando `[p]invite`.

## Qué funciona y qué no

Probado en Klang con los cogs de Red `general`, `mod`, `admin`, `cleanup`, `customcom` y `alias`:
comandos con prefijo, embeds, moderación, borrado de mensajes, comandos propios y alias, y
enlaces de canales y mensajes de Klang (también los de la barra de direcciones de la app).

Lo que Klang no permite, y cómo lo lleva red-klang:

| Klang no… | Qué hace red-klang |
|---|---|
| deja usar voz a los bots | Bloquea con un mensaje los comandos de voz y el cog Audio |
| deja cambiar el perfil del bot por la API | Bloquea `set bot avatar`, `banner` y `username`, y remite al portal |
| aplica actividades (jugando, escuchando…) | Bloquea `set status playing` y similares. `online`, `idle`, `dnd` e `invisible` sí funcionan |
| borra mensajes al banear | Bloquea `softban`, que solo expulsaría |
| da presencias a los bots | `userinfo` y `serverinfo` dicen que el estado no está disponible, en vez de mostrar a todos desconectados |
| dibuja los códigos `:emoji:` | Se envían convertidos a emoji Unicode |

`[p]klang unsupported` lista todo lo bloqueado y `[p]klang info` muestra la configuración.

Las imágenes de Klang (avatares, iconos) se sirven desde Cloudflare. En redes de España afectadas
por los bloqueos de LaLiga pueden no cargar; no es un fallo del bot.

### Pruebas

Comprueban los parches, el cortafuegos y el cog sin token. Con `--network` también consultan
dos endpoints públicos de Klang:

```sh
podman run --rm -v ./tests:/tests:ro red-klang:alpine python /tests/smoke_test.py --network
```

### Sobre Alpine

- La imagen usa Python 3.11, el más reciente que admite Red 3.5.
- No lleva Java ni Lavalink: en Klang los bots todavía no pueden usar voz.
- **Cogs de terceros:** si un cog necesita una dependencia compilada sin paquete para musl
  (Pillow, numpy…), su instalación puede fallar en Alpine, porque la imagen final no lleva
  compiladores.

## Antes de empezar

Los bots de Klang están en beta cerrada: hace falta pedir acceso en
[app.klang.gg/developers](https://app.klang.gg/developers). Hasta que Klang verifica un bot, puede
estar en 100 servidores como máximo.
