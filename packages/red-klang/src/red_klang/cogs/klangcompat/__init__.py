from redbot.core.bot import Red

from .klangcompat import KlangCompat

__red_end_user_data_statement__ = "Este cog no guarda datos de usuarios."


async def setup(bot: Red) -> None:
    await bot.add_cog(KlangCompat(bot))
