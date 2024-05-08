import datetime

import disnake
import pytz
from disnake.ext import commands
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from ..bot import REFF
from ..models import Profile


class ProfileCommand(commands.Cog, name="Profile"):
    """Profile."""

    def __init__(self, bot: REFF):
        self.bot = bot

    @commands.group(invoke_without_command=True)
    async def tz(self, ctx: commands.Context, *, user: disnake.Member):
        profile = await Profile.get(self.bot.session(), user.id)
        if profile:
            offset = datetime.datetime.now(pytz.timezone(profile.timezone)).strftime(
                "%z"
            )
            await ctx.send(f"{profile.timezone} ({offset})")
        else:
            await ctx.send("No timezone set.")

    @tz.error
    async def tz_error(self, ctx: commands.Context, error):
        if isinstance(error, commands.UserNotFound):
            await ctx.send("User not found ❌")

    @tz.command(name="set", brief="set your timezone")
    async def tz_set(self, ctx: commands.Context, timezone: str):
        """Timezone picker https://zones.arilyn.cc"""
        if timezone in pytz.all_timezones_set:
            await Profile.upsert(
                self.bot.session(), id=ctx.author.id, timezone=timezone
            )
            await ctx.send(f"Your timezone has been set to {timezone}")
        else:
            await ctx.send("Invalid timezone identifier ❌")


def setup(bot: REFF):
    bot.add_cog(ProfileCommand(bot))
