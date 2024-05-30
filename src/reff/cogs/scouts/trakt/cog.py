import random
from dataclasses import asdict
from datetime import datetime
from typing import Iterable, cast

import disnake
import httpx
from disnake.ext import commands, tasks

from reff import REFF
from reff.cogs.scouts.tmdb.client import ImageSize
from reff.models import UserPreference

from .client import Episode, Movie, TraktClient


class TraktCommand(commands.Cog, name="Trakt"):
    def __init__(self, bot: REFF):
        self.bot = bot
        self.session = self.bot.session
        self.last_check = "2024-06-08T14:43:45.000Z"
        self.check_recently_watched.add_exception_type(httpx.TransportError)
        self.check_recently_watched.start()

    @commands.group(name="trakt", invoke_without_command=True)
    async def trakt(self, ctx: commands.Context):
        profile = await UserPreference.get(self.bot.db_session(), ctx.author.id)
        if profile and profile.trakt:
            await ctx.send(f"Trakt username: {profile.trakt}")
        else:
            await ctx.send("No username set!")

    @trakt.command(name="set", help="Sets your Trakt.tv username")
    async def set(self, ctx: commands.Context, username: str):
        profile = await TraktClient.profile(username)
        if profile:
            await UserPreference.upsert(
                self.bot.db_session(), id=ctx.author.id, trakt=profile.ids.slug
            )
            await ctx.send(
                f"✅ Your Trakt.tv username has been set to {profile.ids.slug}"
            )
        else:
            await ctx.send(f"❌ Username {username} not found!")

    @trakt.command(help="Unsets your Trakt.tv username")
    async def unset(self, ctx: commands.Context):
        await UserPreference.upsert(self.bot.db_session(), id=ctx.author.id, trakt=None)
        await ctx.send("Trakt username unset")

    @tasks.loop(minutes=20)  # TODO: find the perfect number
    async def check_recently_watched(self) -> None:
        # TODO: some where clause and limit to optimize?
        profiles = await UserPreference.all(self.bot.db_session())
        for profile in profiles:
            if not profile.trakt:
                continue

            user = self.bot.get_user(profile.id)
            if not user:
                continue

            recent_history = await TraktClient.recent_history(
                profile.trakt, self.last_check
            )

            if recent_history is None:
                print("recent history returned None")
                continue

            history_it = iter(recent_history)
            if latest := next(history_it, None):
                image = None
                logo = None
                if isinstance(latest, Movie):
                    description = "Watched [**{title}**]({url})\n\n{recent}"
                    images = await latest.images()
                    if images:
                        if images.backdrops:
                            image = random.choice(images.backdrops).get_url()
                        if images.logos:
                            logo = images.logos[0].get_url(ImageSize.W92)
                elif isinstance(latest, Episode):
                    description = (
                        "Watched episode [**{season}x{number} - {title}**]({url})"
                        " of [**{show[title]}**]({show[url]})\n\n{recent}"
                    )
                    ep_images = await latest.images()
                    if ep_images and ep_images.stills:
                        image = random.choice(ep_images.stills).get_url()
                    show_images = await latest.show.images()
                    if show_images and show_images.logos:
                        logo = show_images.logos[0].get_url(ImageSize.W92)
                else:
                    continue

                recent = "\n".join(
                    "▶ [{title}]({link}) <t:{timestamp}:R>".format(
                        title=h.title
                        if isinstance(h, Movie)
                        else f"{h.title} {h.season}x{h.number} - {h.show.title}",
                        timestamp=int(datetime.fromisoformat(h.watched_at).timestamp()),
                        link=h.url,
                    )
                    for h in cast(Iterable[Movie | Episode], history_it)
                )

                if recent:
                    recent = f"**Recently Watched**\n{recent}"

                embed = (
                    disnake.Embed(
                        description=description.format(
                            **latest.model_dump(), recent=recent
                        ),
                        color=disnake.Color.dark_red(),
                        timestamp=datetime.fromisoformat(latest.watched_at),
                    )
                    .set_author(
                        name=user.display_name,
                        url=f"https://trakt.tv/users/{profile.trakt}",
                        icon_url=user.display_avatar.url,
                    )
                    .set_image(url=image)
                    .set_thumbnail(url=logo)
                    .set_footer(
                        text="Trakt • Frame from TMDB",
                        icon_url="https://walter.trakt.tv/errors/trakt.png",
                    )
                )

                movietv_channel = self.bot.get_channel(913402524520816651)
                # if isinstance(movietv_channel, disnake.TextChannel):
                await movietv_channel.send(embed=embed)  # type: ignore

        self.last_check = TraktClient.now_utc_iso8601()

    @check_recently_watched.before_loop
    async def before_loop(self):
        print("waiting bot until ready")
        await self.bot.wait_until_ready()

    def cog_unload(self):
        self.check_recently_watched.cancel()
