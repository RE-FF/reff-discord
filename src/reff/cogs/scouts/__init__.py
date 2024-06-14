from reff import REFF

from .trakt import TraktCommand


def setup(bot: REFF):
    bot.add_cog(TraktCommand(bot))
