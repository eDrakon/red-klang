# klang-dpy

**English** · [Español](README.es.md)

> **Unofficial.** Not a project of Discord, Klang or the discord.py authors.

Patches that let a bot built with [discord.py](https://github.com/Rapptz/discord.py) run on
[Klang](https://klang.gg). Klang speaks the same protocol as Discord's API v10
([docs](https://docs.klang.gg/bots/)), so it's enough to change the addresses discord.py has
written into its code.

## Usage

```python
import klang_dpy
klang_dpy.apply()  # before creating the client

import discord

client = discord.Client(intents=discord.Intents.default())
client.run("KLANG_TOKEN")
```

## What changes

| What | Before | After |
|---|---|---|
| REST API | `discord.com/api/v10` | `api.klang.gg/api/v10` |
| Gateway | `gateway.discord.gg` | `bot-gateway.klang.gg` |
| Images (avatars, icons, emojis) | `cdn.discordapp.com` | `media.klangcdn.com` |
| `jump_url` of messages, channels and threads | `discord.com/channels/…` | `app.klang.gg/channels/…` |
| `discord.utils.oauth_url()` | `discord.com/oauth2/authorize` | `app.klang.gg/oauth2/authorize` (the portal's install link) |
| `Webhook.url` | `discord.com/api/webhooks/…` | `api.klang.gg/api/v10/webhooks/…` |
| `Webhook.from_url()` | Discord URLs only | Klang URLs too |
| Message and channel converters | Discord links only | `app.klang.gg` links too, with the ID the bot sees or the one in the address bar |
| `with_counts` in `fetch_guild()` and `fetch_guilds()` | `1` / `0` (Klang rejects it) | `true` / `false` |
| Emoji codes in what's sent | `:game_die:` (Klang shows it as text) | 🎲 |

## Emoji codes

Discord's client renders `:name:` codes as emoji, and many bots rely on it. Klang shows them as
text, so `apply()` replaces them with the Unicode emoji in the text and embeds of everything that's
sent (messages, edits, webhooks and interactions). It leaves code blocks, inline code, anything
inside `<>` (mentions, custom emojis, timestamps) and URLs alone.

If Klang starts rendering them, turn it off without touching code with `KLANG_EMOJI_SHORTCODES=0`,
or with `klang_dpy.apply(shortcodes=False)`.

## Firewall

`apply()` also blocks any request to a Discord domain (`discord.com`, `discord.gg`,
`discordapp.com`, `discordapp.net`…) made with `aiohttp` or `requests`. If something were left
unpatched, the request fails with `klang_dpy.DiscordRequestBlocked` instead of carrying the Klang
token to Discord. The log shows the domain, never the full URL, because a webhook's URL contains
its token.

It can be turned off with `klang_dpy.apply(firewall=False)`, but that's not recommended.

## Configuration

The addresses can be changed with environment variables, for example for a test environment:
`KLANG_API_URL`, `KLANG_GATEWAY_URL`, `KLANG_CDN_URL`, `KLANG_APP_URL`. You can also pass a
`klang_dpy.KlangConfig` to `apply()`.

## Limits

- The patches were written against **discord.py 2.7.1**. If a version changes something they
  touch, `apply()` fails at startup instead of leaving an address unchanged.
- They affect the whole process: you can't have one client on Discord and another on Klang in the
  same process.
- They don't change `Invite.url` (`discord.gg/…`): Klang's docs don't give the format of its
  invites.
- What Klang doesn't have (voice, presences, forums…) still doesn't work. See the
  [compatibility table](https://docs.klang.gg/bots/compatibility/).

## License

MIT.
