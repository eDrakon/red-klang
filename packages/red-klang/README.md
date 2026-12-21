# red-klang

**English** · [Español](README.es.md)

> **Unofficial.** Not a project of Cog Creators (Red's authors), Klang or Discord.
> If something breaks on Klang, please don't ask for support in Red's server.

Starts [Red-DiscordBot](https://github.com/Cog-Creators/Red-DiscordBot) connected to
[Klang](https://klang.gg), without modifying Red: install Red as usual and add a layer on top.

## Usage

```sh
pip install ./packages/klang-dpy ./packages/red-klang
redbot-setup                                   # create the instance, as usual
red-klang <instance> --owner <your Klang ID>
```

`red-klang` takes the same arguments as `redbot`. On top of that it:

1. applies [klang-dpy](../klang-dpy) (Klang addresses and a firewall against Discord);
2. adds `--disable-privileged-intent presences`: Klang doesn't have the presences intent yet and
   closes the connection of anyone who asks for it;
3. loads the **KlangCompat** cog.

In Klang's developer portal, turn on the **Members** and **Message content** intents.

## KlangCompat

Blocks what can't work on Klang, with a message explaining why. Those commands also disappear
from the help.

- The **Audio** cog and voice commands (`voicekick`, `voiceban`, `voicemute`…): Klang bots can't
  use voice yet.
- `softban`: banning on Klang doesn't delete messages.
- `set bot avatar`, `set bot banner`, `set bot username`: these are changed in Klang's portal.
- `set status playing/listening/watching/…`: Klang ignores activities; `set status online`,
  `idle`, `dnd` and `invisible` work.

Also, since Klang doesn't give presences to bots, `userinfo` says status isn't available instead of
showing everyone offline. `serverinfo` shows how many people are online, taken from Klang's API
(Klang refreshes it every minute); if that request fails, it shows only the member count.

`[p]info` gets a line with the red-klang version and a link to this repository. Red's credits stay
as they are.

Owner commands: `[p]klang info` (addresses, intents, firewall) and `[p]klang unsupported` (the list
above). The messages are in Spanish for now.

## Environment variables

| Variable | Effect |
|---|---|
| `KLANG_ALLOW_PRESENCES=1` | Doesn't turn off the presences intent (for when Klang offers it) |
| `RED_KLANG_NO_COMPAT_COG=1` | Doesn't load KlangCompat automatically |
| `KLANG_API_URL`, `KLANG_GATEWAY_URL`, `KLANG_CDN_URL`, `KLANG_APP_URL` | Other Klang addresses |

## Known limits

- **Servers with more than 250 members:** Klang accepts the member list request but doesn't
  answer it yet, so the member cache stays incomplete, and discord.py waits a few seconds for each
  such server at startup.
- **Banning by ID** someone who isn't in the server (`ban` with an ID, `massban`) fails: Klang only
  lets you ban members.
- **Direct messages:** only with people who share a server with the bot and accept DMs.
- **Data:** Klang IDs aren't Discord's; a Red instance used on Discord can't be moved to Klang.
- **Third-party cogs** that use voice, presences, invites, forums or the list of who reacted won't
  work.

## License

GPL v3, like Red.
