import random
from datetime import datetime, timedelta
from typing import Iterable, cast

import disnake
import httpx
from disnake.ext import commands, tasks

from reff import REFF
from reff.cogs.scouts.tmdb.client import ImageSize
from reff.models import UserPreference

from .client import TraktClient
from .schemas import Episode, HistoryItem, Movie, Season


class TraktCommand(commands.Cog, name="Trakt"):
    def __init__(self, bot: REFF):
        self.bot = bot
        self.session = self.bot.session
        self.last_check = TraktClient.now_utc_iso8601()
        self.check_recently_watched.add_exception_type(httpx.TransportError)
        self.check_recently_watched.start()
        self.channel_id = 913402524520816651

    @commands.group(name="trakt", invoke_without_command=True)
    async def trakt(self, ctx: commands.Context, member: disnake.Member | None = None):
        target = member if member else ctx.author
        profile = await UserPreference.get(self.bot.db_session(), target.id)
        if profile and profile.trakt:
            stats = await TraktClient.stats(profile.trakt)
            embed = (
                disnake.Embed(
                    color=disnake.Color.dark_red(),
                    timestamp=datetime.now(),
                )
                .set_author(
                    name=target.display_name,
                    url=f"https://trakt.tv/users/{profile.trakt}",
                    icon_url=target.display_avatar.url,
                )
                .add_field(
                    name="Movies",
                    value=(
                        f"🎥 {stats['movies']['watched']} total movies\n"
                        f"▶️ {stats['movies']['plays']} plays\n"
                        f"🍿 {self.d_h_m(timedelta(minutes=stats['movies']['minutes']))} time watched"
                    ),
                    inline=False,
                )
                .add_field(
                    name="Shows",
                    value=(
                        f"📺 {stats['shows']['watched']} total shows\n"
                        f"🎞️ {stats['episodes']['watched']} episodes watched\n"
                        f"▶️ {stats['episodes']['plays']} plays\n"
                        f"🍿 {self.d_h_m(timedelta(minutes=stats['episodes']['minutes']))} time watched"
                    ),
                    inline=False,
                )
                .set_footer(
                    text="Trakt",
                    icon_url="https://walter.trakt.tv/errors/trakt.png",
                )
            )
            await ctx.send(embed=embed)
        else:
            await ctx.send("No username set!")

    def d_h_m(self, td: timedelta):
        return f"{td.days}d {td.seconds // 3600}h {td.seconds // 60 % 60}m"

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

    @trakt.command(name="random")
    async def random_from_list(self, ctx: commands.Context):
        profile = await UserPreference.get(self.bot.db_session(), ctx.author.id)
        if not (profile and profile.trakt):
            await ctx.send("No username set!")
            return

        watchlist = await TraktClient.watchlist(profile.trakt)
        chosen = random.choice(watchlist)
        item = chosen.item
        images = await item.images()

        if images and images.posters and not isinstance(item, Episode):
            image = images.posters[0].get_url()
        else:
            image = None

        if isinstance(item, Season):
            title = f"{item.show.title} Season {item.number}"
            year = item.show.year
        elif isinstance(item, Episode):
            title = f"{item.show.title} {item.season}x{item.number}"
            year = item.show.year
        else:
            title = item.title
            year = item.year

        embed = (
            disnake.Embed(
                title=title,
                url=item.url,
                color=disnake.Color.dark_red(),
                timestamp=datetime.fromisoformat(chosen.listed_at),
            )
            .set_author(
                name=ctx.author.display_name,
                url=f"https://trakt.tv/users/{profile.trakt}",
                icon_url=ctx.author.display_avatar.url,
            )
            .add_field(
                name="List",
                value=f"[Watchlist](https://trakt.tv/users/{profile.trakt}/watchlist)",
                inline=True,
            )
            .add_field(name="Type", value=chosen.type.title(), inline=True)
            .add_field(name="Year", value=year, inline=True)
            .set_image(url=image)
            .set_footer(
                text="Trakt • Frame from TMDB",
                icon_url="https://walter.trakt.tv/errors/trakt.png",
            )
        )

        await ctx.send(embed=embed)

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
            if latest_history := next(history_it, None):
                image = None
                logo = None
                item = latest_history.item
                if isinstance(item, Movie):
                    description = "Watched [**{title}**]({url})\n\n{recent}"
                    images = await item.images()
                    if images:
                        if images.backdrops:
                            image = random.choice(images.backdrops).get_url()
                        if images.logos:
                            logo = images.logos[0].get_url(ImageSize.W92)
                elif isinstance(item, Episode):
                    description = (
                        "Watched episode [**{season}x{number} - {title}**]({url})"
                        " of [**{show[title]}**]({show[url]})\n\n{recent}"
                    )
                    ep_images = await item.images()
                    if ep_images and ep_images.stills:
                        image = random.choice(ep_images.stills).get_url()
                    show_images = await item.show.images()
                    if show_images and show_images.logos:
                        logo = show_images.logos[0].get_url(ImageSize.W92)
                else:
                    continue

                recent = "\n".join(
                    "▶ [{title}]({link}) <t:{timestamp}:R>".format(
                        title=i.item.title
                        if isinstance(i.item, Movie)
                        else f"{i.item.title} {i.item.season}x{i.item.number} - {i.item.show.title}",
                        timestamp=int(datetime.fromisoformat(i.watched_at).timestamp()),
                        link=i.item.url,
                    )
                    for i in cast(Iterable[HistoryItem], history_it)
                )

                if recent:
                    recent = f"**Recently Watched**\n{recent}"

                embed = (
                    disnake.Embed(
                        description=description.format(
                            **latest_history.item.model_dump(), recent=recent
                        ),
                        color=disnake.Color.dark_red(),
                        timestamp=datetime.fromisoformat(latest_history.watched_at),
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

                movietv_channel = self.bot.get_channel(self.channel_id)
                # if isinstance(movietv_channel, disnake.TextChannel):
                await movietv_channel.send(embed=embed)  # type: ignore

        self.last_check = TraktClient.now_utc_iso8601()

    @check_recently_watched.before_loop
    async def before_loop(self):
        print("waiting bot until ready")
        await self.bot.wait_until_ready()

    def cog_unload(self):
        self.check_recently_watched.cancel()
