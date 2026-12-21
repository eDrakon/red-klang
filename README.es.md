# Red para Klang (no oficial)

[English](README.md) · **Español**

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

## Cómo funciona

Klang habla el mismo protocolo que Discord, pero en otras direcciones. Red usa discord.py, y
discord.py tiene las direcciones de Discord escritas dentro. red-klang no cambia el código de Red
ni el de discord.py: al arrancar, antes de que Red se conecte, klang-dpy los ajusta en memoria.

```mermaid
flowchart TB
    subgraph proceso["Proceso del bot (red-klang)"]
        launcher["Lanzador red-klang<br/>1. aplica klang-dpy<br/>2. registra KlangCompat<br/>3. arranca Red"]
        red["Red-DiscordBot<br/>con sus cogs"]
        compat["Cog KlangCompat<br/>bloquea lo que Klang no soporta<br/>y corrige el estado sin presencias"]
        dpy["discord.py"]
        patches["klang-dpy<br/>direcciones de Klang, enlaces, IDs,<br/>emojis y enlace de instalación"]
        firewall["Cortafuegos de klang-dpy"]
        launcher --> red
        red --- compat
        red --> dpy
        patches -. ajusta .-> dpy
        dpy --> firewall
    end
    firewall -->|API, gateway e imágenes| klang["Klang<br/>api.klang.gg · bot-gateway.klang.gg<br/>media.klangcdn.com"]
    firewall -.->|bloqueado: el token nunca sale hacia Discord| discord["Discord"]
```

Cada pieza, en una frase:

- **[`launcher.py`](packages/red-klang/src/red_klang/launcher.py):** aplica los parches, añade los
  argumentos que Klang necesita (sin el intent de presencias) y arranca Red. También asegura que
  KlangCompat se cargue, incluso en el primer arranque.
- **[`patches.py`](packages/klang-dpy/src/klang_dpy/patches.py):** cambia las direcciones de
  Discord por las de Klang (API, gateway, imágenes, enlaces de mensajes, webhooks y el enlace para
  añadir el bot) y hace que los comandos entiendan los enlaces de la app de Klang.
- **[`firewall.py`](packages/klang-dpy/src/klang_dpy/firewall.py):** red de seguridad. Si algo se
  quedara sin parchear e intentara hablar con Discord, la petición falla antes de salir.
- **[`ids.py`](packages/klang-dpy/src/klang_dpy/ids.py):** Klang cuenta los IDs desde 2025 y
  Discord desde 2015. Klang ya envía los IDs desplazados, pero los de la barra de direcciones de la
  app no lo están: esto los convierte.
- **[`shortcodes.py`](packages/klang-dpy/src/klang_dpy/shortcodes.py):** cambia `:emoji:` por el
  emoji Unicode al enviar, porque Klang no dibuja los códigos.
- **[KlangCompat](packages/red-klang/src/red_klang/cogs/klangcompat):** el cog que explica con un
  mensaje por qué un comando no funciona en Klang, en vez de dejar que falle.

## Imagen de contenedor

La imagen está publicada en `ghcr.io/edrakon/red-klang` (vale para Docker o Podman):

```sh
cp .env.example .env        # rellena RED_TOKEN, RED_OWNER y RED_PREFIX
podman run -d --name red-klang --env-file .env -v red-klang-data:/data ghcr.io/edrakon/red-klang:latest
```

`latest` es la última versión; cada versión tiene además su propia etiqueta (`0.1.0`). La imagen
se reconstruye cada semana desde la última versión para recoger los parches de seguridad de Alpine
y de Python, y se analiza con [Trivy](https://trivy.dev). Para actualizar, descárgala de nuevo y
vuelve a crear el contenedor: los datos se quedan en el volumen.

Para construirla tú:

```sh
podman compose up -d --build
# o, sin compose:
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
| da presencias a los bots | `userinfo` dice que el estado no está disponible, en vez de mostrar a todos desconectados. `serverinfo` muestra cuánta gente hay en línea, que Klang sí lo da |
| dibuja los códigos `:emoji:` | Se envían convertidos a emoji Unicode |

`[p]klang unsupported` lista todo lo bloqueado y `[p]klang info` muestra la configuración.

Los mensajes de KlangCompat están en español por ahora.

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

## Cómo se ha hecho

Este proyecto se ha desarrollado con ayuda de IA (Claude, de Anthropic): el código, las pruebas y
esta documentación se escribieron conversando con ella. Las decisiones, las pruebas en Klang y la
revisión son de la autora. Si encuentras algo raro, abre un issue.

## Colaborar

Los issues y las pull requests son bienvenidos: errores, cosas de Klang que no funcionan, o cogs
de Red que hayas probado. Antes de proponer un cambio, pasa las pruebas (ver arriba). Los issues
pueden ser en español o en inglés.

## Antes de empezar

Los bots de Klang están en beta cerrada: hace falta pedir acceso en
[app.klang.gg/developers](https://app.klang.gg/developers). Hasta que Klang verifica un bot, puede
estar en 100 servidores como máximo.

La API de bots de Klang todavía está en desarrollo y puede cambiar. Si una actualización rompe
algo, abre un issue.
