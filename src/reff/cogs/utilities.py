import random

import disnake
from disnake.ext import commands

from ..bot import REFF


class Utilities(commands.Cog):
    """Utilities cogs."""

    def __init__(self, bot: REFF):
        self.bot = bot

    @commands.group(
        name="random",
        brief="Randomizer utility",
        usage="[<args>|<command>]",
        invoke_without_command=True,
    )
    async def random_cmd(self, ctx: commands.Context, *, args):
        """
        Args:
          arguments separated by comma
        """
        embed = disnake.Embed(
            # title="Random",
            description=f"{random.choice(args.split(','))}",
            color=disnake.Colour.dark_green(),
        )
        embed.set_author(
            name="Random",
        )
        embed.set_thumbnail(
            url="https://cdn.discordapp.com/avatars/1194684141875249233/27585c8cd4ccf2f72b764260fe02ed9f"
        )
        # await ctx.send(f"🎲 {random.choice(args.split(','))}")
        await ctx.send(embed=embed)

    @random_cmd.command(
        name="range", brief="return random integer in range (inclusive)"
    )
    async def random_range(self, ctx: commands.Context, min: int, max: int):
        if min > max:
            await ctx.send("<min> must be smaller than <max>")
        else:
            await ctx.send(f"{random.randint(min, max)}")


def setup(bot: REFF):
    bot.add_cog(Utilities(bot))
