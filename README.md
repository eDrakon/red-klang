# Red for Klang (unofficial)

**English** · [Español](README.es.md)

Tools to run Python bots on [Klang](https://klang.gg), a chat platform whose bot API speaks the
same protocol as Discord's API v10.

> **Unofficial.** This project is not made or endorsed by Discord, Klang, Cog Creators (Red) or
> the discord.py authors. It uses none of their trademarks or logos.

## What's here

| Folder | What it is | License |
|---|---|---|
| [`packages/klang-dpy`](packages/klang-dpy) | Patches that let any discord.py bot talk to Klang, with a firewall that stops it from talking to Discord | MIT |
| [`packages/red-klang`](packages/red-klang) | Red-DiscordBot on Klang: a launcher and the `KlangCompat` cog | GPL v3 |
| [`docker/`](docker) | Alpine image for red-klang | GPL v3 |

## How it works

Klang speaks the same protocol as Discord, at different addresses. Red uses discord.py, and
discord.py has Discord's addresses written into it. red-klang changes neither Red's code nor
discord.py's: at startup, before Red connects, klang-dpy adjusts them in memory.

```mermaid
flowchart TB
    subgraph process["Bot process (red-klang)"]
        launcher["red-klang launcher<br/>1. applies klang-dpy<br/>2. registers KlangCompat<br/>3. starts Red"]
        red["Red-DiscordBot<br/>with its cogs"]
        compat["KlangCompat cog<br/>blocks what Klang doesn't support<br/>and corrects status without presences"]
        dpy["discord.py"]
        patches["klang-dpy<br/>Klang addresses, links, IDs,<br/>emojis and install link"]
        firewall["klang-dpy firewall"]
        launcher --> red
        red --- compat
        red --> dpy
        patches -. adjusts .-> dpy
        dpy --> firewall
    end
    firewall -->|API, gateway and images| klang["Klang<br/>api.klang.gg · bot-gateway.klang.gg<br/>media.klangcdn.com"]
    firewall -.->|blocked: the token never goes to Discord| discord["Discord"]
```

Each piece, in one sentence:

- **[`launcher.py`](packages/red-klang/src/red_klang/launcher.py):** applies the patches, adds the
  arguments Klang needs (without the presences intent) and starts Red. It also makes sure
  KlangCompat is loaded, even on the first run.
- **[`patches.py`](packages/klang-dpy/src/klang_dpy/patches.py):** swaps Discord's addresses for
  Klang's (API, gateway, images, message links, webhooks and the link to add the bot) and makes
  commands understand links from the Klang app.
- **[`firewall.py`](packages/klang-dpy/src/klang_dpy/firewall.py):** a safety net. If something
  were left unpatched and tried to reach Discord, the request fails before it leaves.
- **[`ids.py`](packages/klang-dpy/src/klang_dpy/ids.py):** Klang counts IDs from 2025 and Discord
  from 2015. Klang already sends shifted IDs, but the ones in the app's address bar aren't: this
  converts them.
- **[`shortcodes.py`](packages/klang-dpy/src/klang_dpy/shortcodes.py):** turns `:emoji:` into the
  Unicode emoji when sending, because Klang doesn't render the codes.
- **[KlangCompat](packages/red-klang/src/red_klang/cogs/klangcompat):** the cog that explains with
  a message why a command doesn't work on Klang, instead of letting it fail.

## Container image

The image is published at `ghcr.io/edrakon/red-klang` (works with Docker or Podman):

```sh
cp .env.example .env        # fill in RED_TOKEN, RED_OWNER and RED_PREFIX
podman run -d --name red-klang --env-file .env -v red-klang-data:/data ghcr.io/edrakon/red-klang:latest
```

`latest` is the newest release; each version also has its own tag (`0.1.0`). The image is rebuilt
every week from the latest release to pick up Alpine and Python security fixes, and scanned with
[Trivy](https://trivy.dev). To update, pull it again and recreate the container: the data stays
in the volume.

To build it yourself instead:

```sh
podman compose up -d --build
# or, without compose:
podman build -f docker/Dockerfile.alpine -t red-klang:alpine .
podman run -d --name red-klang --env-file .env -v red-klang-data:/data red-klang:alpine
```

On the first run, the container creates the Red instance in the `/data` volume. After that, it
starts with what's there. To get a shell in the container: `podman exec -it red-klang sh`.

The container runs as the `red` user (UID 1000). With a named volume there's nothing to do. If you
mount a host folder at `/data`, that user must be able to write to it.

| Variable | What it's for |
|---|---|
| `RED_TOKEN` | The bot token, from Klang's developer portal |
| `RED_OWNER` | Your Klang ID ("Copy ID" in the app) |
| `RED_PREFIX` | Prefixes, separated by spaces |
| `RED_INSTANCE` | Instance name (default `klang`) |
| `KLANG_EMOJI_SHORTCODES` | `0` to stop converting `:emoji:` to Unicode (in case Klang starts rendering them) |
| `KLANG_ALLOW_PRESENCES` | `1` to request presences, only if Klang ever gives them to bots |
| `RED_KLANG_NO_COMPAT_COG` | `1` to not load `KlangCompat` |

The link to add the bot to a server is printed in the logs at startup (`Invite URL`) and by the
`[p]invite` command.

## What works and what doesn't

Tested on Klang with Red's `general`, `mod`, `admin`, `cleanup`, `customcom` and `alias` cogs:
prefix commands, embeds, moderation, message cleanup, custom commands and aliases, and Klang
channel and message links (including the ones in the app's address bar).

What Klang doesn't allow, and how red-klang handles it:

| Klang doesn't… | What red-klang does |
|---|---|
| let bots use voice | Blocks voice commands and the Audio cog with a message |
| let a bot change its profile through the API | Blocks `set bot avatar`, `banner` and `username`, and points to the portal |
| apply activities (playing, listening…) | Blocks `set status playing` and similar. `online`, `idle`, `dnd` and `invisible` work |
| delete messages when banning | Blocks `softban`, which would only kick |
| give presences to bots | `userinfo` says status isn't available, instead of showing everyone offline. `serverinfo` shows how many people are online, which Klang does give |
| render `:emoji:` codes | They're sent converted to Unicode emoji |

`[p]klang unsupported` lists everything that's blocked and `[p]klang info` shows the configuration.

The messages KlangCompat shows are in Spanish for now.

Klang's images (avatars, icons) are served through Cloudflare. On networks in Spain affected by
LaLiga's blocks they may not load; that's not a bug in the bot.

### Tests

They check the patches, the firewall and the cog without a token. With `--network` they also query
two public Klang endpoints:

```sh
podman run --rm -v ./tests:/tests:ro red-klang:alpine python /tests/smoke_test.py --network
```

### About Alpine

- The image uses Python 3.11, the newest Red 3.5 supports.
- It ships without Java or Lavalink: Klang bots can't use voice yet.
- **Third-party cogs:** if a cog needs a compiled dependency with no musl package (Pillow,
  numpy…), installing it may fail on Alpine, because the final image has no compilers.

## How it was made

This project was built with the help of AI (Claude, by Anthropic): the code, the tests and this
documentation were written in conversation with it. The decisions, the testing on Klang and the
review are the author's. If you find something odd, please open an issue.

## Contributing

Issues and pull requests are welcome: bugs, Klang features that don't work, or Red cogs you've
tried. Before proposing a change, run the tests (see above). Issues in English or Spanish are fine.

## Before you start

Klang bots are in a closed beta: you need to request access at
[app.klang.gg/developers](https://app.klang.gg/developers). Until Klang verifies a bot, it can be
in at most 100 servers.

Klang's bot API is still in development and may change. If an update breaks something, please
open an issue.
