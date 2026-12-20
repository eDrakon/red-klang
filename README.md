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
