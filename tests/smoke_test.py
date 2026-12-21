"""Pruebas rápidas de klang-dpy y red-klang, sin token ni pytest.

    python tests/smoke_test.py            # sin red
    python tests/smoke_test.py --network  # además, consulta los endpoints públicos de Klang

Dentro de la imagen:

    podman run --rm -v ./tests:/tests:ro red-klang:alpine python /tests/smoke_test.py --network
"""

from __future__ import annotations

import asyncio
import sys
import traceback
from types import SimpleNamespace

RESULTS: list[tuple[str, bool, str]] = []


def check(name: str):
    def decorator(func):
        try:
            result = func()
            if asyncio.iscoroutine(result):
                asyncio.run(result)
            RESULTS.append((name, True, ""))
        except Exception as exc:  # noqa: BLE001
            RESULTS.append((name, False, f"{type(exc).__name__}: {exc}\n{traceback.format_exc(limit=3)}"))
        return func

    return decorator


import klang_dpy  # noqa: E402

CONFIG = klang_dpy.apply()

import discord  # noqa: E402
import discord.gateway  # noqa: E402
import discord.http  # noqa: E402
from discord.ext.commands import converter  # noqa: E402

SHIFTED = 1323802873036800000 + 123456789  # un ID tal como lo ve el bot
UNSHIFTED = 123456789  # el mismo, como en la barra de direcciones


@check("apply() es idempotente y rechaza otra configuración")
def _():
    assert klang_dpy.apply() is CONFIG
    try:
        klang_dpy.apply(klang_dpy.KlangConfig(api_url="https://example.invalid/api/v10"))
    except RuntimeError:
        return
    raise AssertionError("no lanzó RuntimeError")


@check("API, gateway e imágenes apuntan a Klang")
def _():
    assert discord.http.Route.BASE == "https://api.klang.gg/api/v10", discord.http.Route.BASE
    assert discord.http.Route("GET", "/users/@me").url == "https://api.klang.gg/api/v10/users/@me"
    assert str(discord.gateway.DiscordWebSocket.DEFAULT_GATEWAY) == "wss://bot-gateway.klang.gg/"
    assert discord.Asset.BASE == "https://media.klangcdn.com"


@check("jump_url de mensajes, canales e hilos")
def _():
    msg = discord.message.PartialMessage.jump_url.fget(
        SimpleNamespace(guild=SimpleNamespace(id=1), channel=SimpleNamespace(id=2), id=3)
    )
    assert msg == "https://app.klang.gg/channels/1/2/3", msg
    assert discord.Message.jump_url.fget is discord.message.PartialMessage.jump_url.fget
    chan = discord.abc.GuildChannel.jump_url.fget(SimpleNamespace(guild=SimpleNamespace(id=1), id=2))
    assert chan == "https://app.klang.gg/channels/1/2", chan
    thread = discord.Thread.jump_url.fget(SimpleNamespace(guild=SimpleNamespace(id=1), id=4))
    assert thread == "https://app.klang.gg/channels/1/4", thread


@check("oauth_url da el enlace de instalación de app.klang.gg")
def _():
    url = discord.utils.oauth_url(123, permissions=discord.Permissions(8))
    assert url.startswith("https://app.klang.gg/oauth2/authorize?client_id=123"), url
    assert "scope=bot" in url and "permissions=8" in url, url
    # Algunas versiones exportan también discord.oauth_url: debe ser la parcheada.
    assert getattr(discord, "oauth_url", discord.utils.oauth_url) is discord.utils.oauth_url


@check("rewrite_klang_link normaliza IDs sin desplazar")
def _():
    link = f"https://app.klang.gg/channels/{UNSHIFTED}/{UNSHIFTED}/{SHIFTED}"
    out = klang_dpy.rewrite_klang_link(link)
    assert out == f"https://discord.com/channels/{SHIFTED}/{SHIFTED}/{SHIFTED}", out
    assert klang_dpy.rewrite_klang_link("hola") == "hola"
    assert klang_dpy.normalize_id(SHIFTED) == SHIFTED


@check("Conversores aceptan enlaces de app.klang.gg")
def _():
    ctx = SimpleNamespace(channel=SimpleNamespace(id=1), guild=SimpleNamespace(id=2))
    link = f"https://app.klang.gg/channels/{UNSHIFTED}/{UNSHIFTED}/{UNSHIFTED}"
    guild_id, message_id, channel_id = converter.PartialMessageConverter._get_id_matches(ctx, link)
    assert (guild_id, message_id, channel_id) == (SHIFTED, SHIFTED, SHIFTED)
    dm = converter.PartialMessageConverter._get_id_matches(ctx, f"https://app.klang.gg/channels/@me/{SHIFTED}/{SHIFTED}")
    assert dm[0] is None
    match = converter.GuildChannelConverter._parse_from_url(f"https://app.klang.gg/channels/{SHIFTED}/{UNSHIFTED}")
    assert match and int(match.group(1)) == SHIFTED
    # El formato de la barra de direcciones de la app (un ejemplo real).
    match = converter.GuildChannelConverter._parse_from_url(
        "https://app.klang.gg/servers/111111111111111111/222222222222222222"
    )
    assert match and int(match.group(1)) == 222222222222222222 + klang_dpy.ID_SHIFT, match
    servers_msg = converter.PartialMessageConverter._get_id_matches(
        ctx, f"https://app.klang.gg/servers/{UNSHIFTED}/{UNSHIFTED}/{UNSHIFTED}"
    )
    assert servers_msg == (SHIFTED, SHIFTED, SHIFTED), servers_msg
    # Los enlaces de Discord siguen funcionando igual.
    assert converter.GuildChannelConverter._parse_from_url(f"https://discord.com/channels/{SHIFTED}/{SHIFTED}")


@check("Webhooks: from_url con URL de Klang y url con dominio de Klang")
async def _():
    import aiohttp

    token = "abc.DEF-ghi_123"
    async with aiohttp.ClientSession() as session:
        for url in (
            f"https://api.klang.gg/api/webhooks/{SHIFTED}/{token}",
            f"https://api.klang.gg/api/v10/webhooks/{SHIFTED}/{token}",
        ):
            hook = discord.Webhook.from_url(url, session=session)
            assert hook.id == SHIFTED and hook.token == token
            assert hook.url == f"https://api.klang.gg/api/v10/webhooks/{SHIFTED}/{token}", hook.url


@check("Códigos de emoji: se convierten al enviar, sin tocar código ni menciones")
def _():
    from discord.http import handle_message_parameters

    from klang_dpy.shortcodes import convert

    assert convert("@x :game_die: 14 :game_die:") == "@x \U0001F3B2 14 \U0001F3B2"
    unchanged = (
        "`:game_die:` y ```\n:smile:\n``` <:smile:123> <a:wave:4> <t:1:R> "
        "https://example.com/:smile: :no_existe_esto: 10:30:00"
    )
    assert convert(unchanged) == unchanged, convert(unchanged)

    embed = discord.Embed(title=":wave: hola", description="<:wave:1>")
    embed.add_field(name="a", value=":game_die:")
    with handle_message_parameters(content=":thumbsup:", embed=embed) as params:
        sent = params.payload
    assert sent["content"] == "\U0001F44D", sent["content"]
    assert sent["embeds"][0]["title"] == "\U0001F44B hola", sent["embeds"]
    assert sent["embeds"][0]["description"] == "<:wave:1>"
    assert sent["embeds"][0]["fields"][0]["value"] == "\U0001F3B2"
    assert embed.title == ":wave: hola", "el embed original no debe cambiar"
    # El parche llega a los módulos que importaron la función por su nombre.
    from discord import abc as dpy_abc, interactions as dpy_interactions

    assert getattr(dpy_abc.handle_message_parameters, "_klang_dpy_patched", False)
    assert getattr(dpy_interactions.interaction_message_response_params, "_klang_dpy_patched", False)


@check("fetch_guild y fetch_guilds mandan with_counts como lo espera Klang")
async def _():
    class Sent(Exception):
        pass

    class FakeSession:
        def request(self, method, url, **kwargs):
            raise Sent(kwargs["params"]["with_counts"])

    http = discord.http.HTTPClient(asyncio.get_running_loop())
    http._HTTPClient__session = FakeSession()
    http._global_over = asyncio.Event()
    http._global_over.set()
    for call, expected in (
        (lambda: http.get_guild(1), "true"),
        (lambda: http.get_guild(1, with_counts=False), "false"),
        (lambda: http.get_guilds(1), "true"),
    ):
        try:
            await call()
        except Sent as sent:
            assert sent.args[0] == expected, sent.args
        else:
            raise AssertionError("no se envió la petición")


@check("Cortafuegos: bloquea Discord sin conectarse")
async def _():
    import aiohttp

    from klang_dpy.firewall import is_blocked_host, is_installed

    assert is_installed()
    assert is_blocked_host("discord.com") and is_blocked_host("cdn.discordapp.com") and is_blocked_host("Gateway.Discord.GG.")
    assert not is_blocked_host("api.klang.gg") and not is_blocked_host("notdiscord.com")
    async with aiohttp.ClientSession() as session:
        for call in (
            lambda: session.get("https://discord.com/api/v10/gateway"),
            lambda: session.ws_connect("wss://gateway.discord.gg/?v=10"),
            lambda: session.get("https://cdn.discordapp.com/embed/avatars/0.png"),
        ):
            try:
                async with call():
                    pass
            except klang_dpy.DiscordRequestBlocked:
                continue
            raise AssertionError("una petición a Discord no se bloqueó")


@check("red-klang: argumentos del lanzador")
def _():
    from red_klang.launcher import build_argv

    argv = build_argv(["klang", "--no-prompt"])
    assert argv[:2] == ["klang", "--no-prompt"]
    assert argv[2:] == ["--disable-privileged-intent", "presences", "--load-cogs", "klangcompat"], argv


@check("red-klang: Red reconoce los argumentos añadidos")
def _():
    from redbot.core._cli import parse_cli_flags
    from red_klang.launcher import build_argv

    flags = parse_cli_flags(build_argv(["klang", "--no-prompt"]))
    assert flags.instance_name == "klang"
    assert flags.privileged_intents == {"presences": False}, flags.privileged_intents
    assert flags.load_cogs == ["klangcompat"], flags.load_cogs


@check("red-klang: la carpeta de cogs se registra y klangcompat se encuentra")
def _():
    import importlib.machinery

    from redbot.core import _cog_manager
    from red_klang.launcher import COGS_DIR, register_cog_path

    register_cog_path()
    register_cog_path()
    assert _cog_manager._TEMP_PATHS.count(COGS_DIR) == 1
    spec = importlib.machinery.PathFinder.find_spec("klangcompat", [str(COGS_DIR)])
    assert spec is not None, "klangcompat no está en la carpeta de cogs"
    assert (COGS_DIR / "klangcompat" / "info.json").is_file()


@check("red-klang: el lanzador asegura KlangCompat en el primer arranque")
def _():
    from redbot.core.bot import Red
    from red_klang.launcher import ensure_compat_cog

    original = Red._pre_connect
    ensure_compat_cog()
    ensure_compat_cog()
    assert getattr(Red._pre_connect, "_red_klang_patched", False)
    assert Red._pre_connect.__wrapped__ is original


@check("Red: el aviso de versión nueva encuentra redbot-update")
def _():
    # Si no lo encuentra, on_ready falla y el bot se cierra en cuanto sale otra versión de Red.
    import subprocess

    import redbot_update
    from redbot.core._events import get_outdated_red_messages

    message, _rich = get_outdated_red_messages("99.0.0")
    binary = redbot_update.find_redbot_update_bin()
    assert binary in message, message

    # En la imagen es el script de docker/redbot-update, no el binario de Go.
    with open(binary, "rb") as fp:
        is_script = fp.read(2) == b"#!"
    if is_script:
        result = subprocess.run([binary], capture_output=True, text=True)
        assert result.returncode == 1, result.returncode
        assert "recreate the container" in result.stderr, result.stderr


@check("KlangCompat: motivos de bloqueo")
def _():
    from red_klang.cogs.klangcompat.klangcompat import unsupported_reason

    def cmd(name, cog=None):
        return SimpleNamespace(qualified_name=name, cog=SimpleNamespace(qualified_name=cog) if cog else None)

    assert unsupported_reason(cmd("voicekick", "Mod"))
    assert unsupported_reason(cmd("set bot avatar", "Core"))
    assert unsupported_reason(cmd("play", "Audio"))
    assert unsupported_reason(cmd("ban", "Mod")) is None
    assert unsupported_reason(None) is None


@check("KlangCompat: userinfo y serverinfo no inventan el estado")
def _():
    import redbot.cogs.general.general as general
    import redbot.cogs.mod.names as names

    from red_klang.cogs.klangcompat.presence import fix_serverinfo, fix_userinfo

    user = discord.Embed(description="Chilling in offline status")
    user.set_author(name="\N{MEDIUM WHITE CIRCLE}\N{VARIATION SELECTOR-16} ana", url="https://x.invalid/a.png")
    assert fix_userinfo(user, names._, "es-ES")
    assert user.description == "Estado no disponible en Klang", user.description
    assert user.author.name == "ana" and user.author.url == "https://x.invalid/a.png"
    custom = discord.Embed(description="Playing: algo")
    assert not fix_userinfo(custom, names._, "en-US") and custom.description == "Playing: algo"

    short = discord.Embed()
    short.add_field(name="Users online", value="0/2")
    short.add_field(name="Roles", value="16")
    assert fix_serverinfo(short, general._, "en-US")
    assert (short.fields[0].name, short.fields[0].value) == ("Members", "2"), short.fields[0]
    assert short.fields[1].value == "16"

    detailed = discord.Embed()
    detailed.add_field(
        name="Members:",
        value="Users online: **0/2**\nHumans: **1**  • Bots: **1** \n\N{LARGE GREEN CIRCLE} **0** ",
    )
    assert fix_serverinfo(detailed, general._, "en-US")
    assert detailed.fields[0].value == "Humans: **1**  • Bots: **1** ", detailed.fields[0].value


@check("KlangCompat: serverinfo muestra el recuento en línea de Klang")
def _():
    import redbot.cogs.general.general as general

    from red_klang.cogs.klangcompat.presence import fix_serverinfo

    short = discord.Embed()
    short.add_field(name="Users online", value="0/1,204")
    assert fix_serverinfo(short, general._, "en-US", "37")
    assert (short.fields[0].name, short.fields[0].value) == ("Users online", "37/1,204"), short.fields[0]

    detailed = discord.Embed()
    detailed.add_field(
        name="Members:",
        value="Users online: **0/2**\nHumans: **1**  • Bots: **1** \n\N{LARGE GREEN CIRCLE} **0** ",
    )
    assert fix_serverinfo(detailed, general._, "en-US", "1")
    expected = "Users online: **1/2**\nHumans: **1**  • Bots: **1** "
    assert detailed.fields[0].value == expected, detailed.fields[0].value


def _fake_context(name, callback, fetch_guild=None):
    from redbot.core.commands.context import Context

    ctx = Context.__new__(Context)
    ctx.command = SimpleNamespace(qualified_name=name, callback=callback)
    ctx.message = SimpleNamespace(guild=SimpleNamespace(id=1))
    ctx.bot = SimpleNamespace(intents=discord.Intents.none(), fetch_guild=fetch_guild)
    return ctx


@check("KlangCompat: serverinfo aguanta que Klang no dé el recuento")
async def _():
    import logging

    from redbot.cogs.general.general import General

    from red_klang.cogs.klangcompat import klangcompat

    async def value_with(fetch_guild):
        embed = discord.Embed()
        embed.add_field(name="Users online", value="0/2")
        ctx = _fake_context("serverinfo", General.serverinfo.callback, fetch_guild)
        assert await klangcompat._adjust_response(ctx, None, embed) is None
        return embed.fields[0].value

    async def works(guild_id, *, with_counts):
        assert guild_id == 1 and with_counts
        return SimpleNamespace(approximate_presence_count=1)

    async def no_count(guild_id, *, with_counts):
        return SimpleNamespace(approximate_presence_count=None)

    async def fails(guild_id, *, with_counts):
        raise discord.HTTPException(SimpleNamespace(status=500, reason="x"), "x")

    async def hangs(guild_id, *, with_counts):
        await asyncio.sleep(60)

    timeout = klangcompat.ONLINE_COUNT_TIMEOUT
    klangcompat.ONLINE_COUNT_TIMEOUT = 0.05
    logging.disable(logging.WARNING)
    try:
        assert await value_with(works) == "1/2"
        for broken in (no_count, fails, hangs):
            assert await value_with(broken) == "2", broken.__name__
    finally:
        logging.disable(logging.NOTSET)
        klangcompat.ONLINE_COUNT_TIMEOUT = timeout


@check("KlangCompat: info nombra red-klang, con y sin embed, y conserva los créditos de Red")
async def _():
    import red_klang
    from redbot.core.core_commands import Core

    from red_klang.cogs.klangcompat.about import REPO_URL
    from red_klang.cogs.klangcompat.klangcompat import _adjust_response

    ctx = _fake_context("info", Core.info.callback)
    embed = discord.Embed()
    embed.add_field(name="Red version", value="3.5")
    embed.add_field(name="About Red", value="créditos")
    await _adjust_response(ctx, None, embed)
    assert [f.name for f in embed.fields] == ["Red version", "Red on Klang", "About Red"], embed.fields
    assert red_klang.__version__ in embed.fields[1].value and REPO_URL in embed.fields[1].value
    assert embed.fields[2].value == "créditos"

    text = await _adjust_response(ctx, "**About Red**\ncréditos", None)
    assert text.startswith("**Red on Klang**") and text.endswith("**About Red**\ncréditos"), text
    # Los otros mensajes de info, y los comandos de otros cogs llamados igual, no se tocan.
    assert await _adjust_response(ctx, "**References**", None) == "**References**"
    other = _fake_context("info", lambda: None)
    assert await _adjust_response(other, "**About Red**\n", None) == "**About Red**\n"


if "--network" in sys.argv:

    @check("Red: GET /gateway de Klang (público, sin token)")
    async def _():
        import aiohttp

        async with aiohttp.ClientSession() as session:
            async with session.get(discord.http.Route("GET", "/gateway").url) as resp:
                data = await resp.json()
        assert resp.status == 200, resp.status
        assert data["url"].startswith("wss://bot-gateway.klang.gg"), data

    @check("Red: la página del enlace de instalación existe en Klang")
    async def _():
        import aiohttp

        url = discord.utils.oauth_url(1323802873036800001)
        async with aiohttp.ClientSession() as session:
            async with session.get(url, allow_redirects=False) as resp:
                status = resp.status
        assert status == 200, f"{status} en {url}"


failed = [r for r in RESULTS if not r[1]]
for name, ok, detail in RESULTS:
    print(f"[{'OK' if ok else 'FALLO'}] {name}")
    if not ok:
        print("       " + detail.replace("\n", "\n       "))
print(f"\n{len(RESULTS) - len(failed)}/{len(RESULTS)} pruebas correctas")
sys.exit(1 if failed else 0)
