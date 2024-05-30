import random
from datetime import datetime, timezone
from enum import StrEnum

import disnake
import httpx
from disnake.ext import commands, tasks

from reff import REFF
from reff.models import UserPreference


class Trakt(commands.Cog):
    def __init__(self, bot: REFF):
        self.bot = bot
        self.session = self.bot.session
        self.scout = TraktScout(self.session, self.bot.config.TRAKT_CLIENT_ID)
        self.image = TMDBImages(self.session, self.bot.config.TMDB_API_READACCESS)
        self.last_check = self.scout.current_utc_iso8601()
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
        slug = await self.scout.profile(username)
        if slug:
            await UserPreference.upsert(
                self.bot.db_session(), id=ctx.author.id, trakt=slug
            )
            await ctx.send(f"✅ Your Trakt.tv username has been set to {slug}")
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

            recent_history = await self.scout.recent_history(
                profile.trakt, self.last_check
            )

            if recent_history is None:
                print("recent history returned None")
                continue

            history_it = iter(recent_history)
            if latest := next(history_it, None):
                # TODO: imo crafting url should be TraktScout responsibility
                if latest["type"] == "movie":
                    description = "Watched [**{title}**](https://trakt.tv/movies/{slug})\n\n{recent}"
                else:
                    description = (
                        "Watched episode [**{ep_season}x{ep_number} - {ep_title}**](https://trakt.tv/shows/{slug}/seasons/{ep_season}/episodes/{ep_number})"
                        " of [**{title}**](https://trakt.tv/shows/{slug})\n\n{recent}"
                    )

                    image = await self.image.episode(
                        latest["tmdb_id"],
                        latest["ep_season"],
                        latest["ep_number"],
                        TMDBImages.Still.ORIGINAL,
                    )

                tmdb_type = (
                    TMDBImages.Type.MOVIE
                    if latest["type"] == "movie"
                    else TMDBImages.Type.TV
                )
                logo = await self.image.logo(
                    tmdb_type, latest["tmdb_id"], TMDBImages.Logo.W92
                )

                recent = "\n".join(
                    "▶ [{title}]({link}) <t:{timestamp}:R>".format(
                        title=h["title"]
                        if h["type"] == "movie"
                        else f"{h['title']} {h['ep_season']}x{h['ep_number']} - {h['ep_title']}",
                        timestamp=int(
                            datetime.fromisoformat(h["watched_at"]).timestamp()
                        ),
                        link=f"https://trakt.tv/movies/{h['slug']}"
                        if h["type"] == "movie"
                        else f"https://trakt.tv/shows/{h['slug']}/seasons/{h['ep_season']}/episodes/{h['ep_number']}",
                    )
                    for h in history_it
                )
                if recent:
                    recent = f"**Recently Watched**\n{recent}"

                embed = (
                    disnake.Embed(
                        description=description.format(**latest, recent=recent),
                        color=disnake.Color.dark_red(),
                        timestamp=datetime.fromisoformat(latest["watched_at"]),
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

        self.last_check = self.scout.current_utc_iso8601()

    @check_recently_watched.before_loop
    async def before_loop(self):
        print("waiting bot until ready")
        await self.bot.wait_until_ready()

    # @trakt.command(name="recent", help="Gets your recently watched movie or episode")
    # async def recent(self, ctx):

    #     if not result:
    #         await ctx.send(
    #             "You have not set your Trakt.tv username. Use `.trakt set <username>` to set it."
    #         )
    #         return

    #     trakt_username = result[0]

    #     with Trakt.configuration.oauth.from_token("your-oauth-token"):
    #         activity = Trakt["users/{username}/history"].get(
    #             username=trakt_username, per_page=1
    #         )

    #     if not activity:
    #         await ctx.send("No recent activity found.")
    #         return

    #     recent = activity[0]
    #     activity_type = "movie" if recent["type"] == "movie" else "show"
    #     title = (
    #         recent["movie"]["title"]
    #         if activity_type == "movie"
    #         else recent["show"]["title"]
    #     )
    #     await ctx.send(f"Your most recently watched {activity_type}: {title}")

    def cog_unload(self):
        self.check_recently_watched.cancel()


# TODO: refactor to another module perhaps
class TraktScout:
    BASE_URL = "https://api.trakt.tv"

    def __init__(self, session: httpx.AsyncClient, client_id: str) -> None:
        self.headers = {
            "Content-Type": "application/json",
            "trakt-api-version": "2",
            "trakt-api-key": client_id,
        }
        self.session = session

    async def profile(self, user_slug):
        result = await self.session.get(
            f"{self.BASE_URL}/users/{user_slug}", headers=self.headers
        )
        if result.status_code == httpx.codes.NOT_FOUND:
            return None

        return result.json()["ids"]["slug"]

    async def recent_history(
        self, user_slug, start_at: str | None = None
    ) -> list[dict] | None:
        result = await self.session.get(
            f"{self.BASE_URL}/users/{user_slug}/history",
            params={"start_at": start_at},
            headers=self.headers,
        )

        if result.is_error:
            return None

        recent_history = []
        for history in result.json():
            if history["type"] == "movie":
                recent_history.append(
                    {
                        "type": history["type"],
                        "slug": history["ids"]["slug"],
                        "tmdb_id": history["ids"]["tmbd"],
                        "title": history["movie"]["title"],
                        "ep_title": None,
                        "ep_number": None,
                        "ep_season": None,
                        "watched_at": history["watched_at"],
                    }
                )
            elif history["type"] == "episode":
                recent_history.append(
                    {
                        "type": history["type"],
                        "slug": history["show"]["ids"]["slug"],
                        "tmdb_id": history["show"]["ids"]["tmdb"],
                        "title": history["show"]["title"],
                        "ep_title": history["episode"]["title"],
                        "ep_number": history["episode"]["number"],
                        "ep_season": history["episode"]["season"],
                        "watched_at": history["watched_at"],
                    }
                )

        return recent_history

    def current_utc_iso8601(self):
        """Return current UTC time in Trakt Compatible ISO8601."""
        return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


# TODO: refactor to another module
class TMDBImages:
    class Type(StrEnum):
        MOVIE = "movie"
        TV = "tv"

    class Logo(StrEnum):
        W45 = "w45"
        W92 = "w92"
        W164 = "w154"
        W185 = "w185"
        W300 = "w300"
        W500 = "w500"
        ORIGINAL = "original"

    class Still(StrEnum):
        W92 = "w92"
        W185 = "w185"
        W300 = "w300"
        ORIGINAL = "original"

    BASE_URL = "https://api.themoviedb.org/3"

    def __init__(self, session: httpx.AsyncClient, read_access_token: str) -> None:
        self.session = session
        self.headers = {
            "accept": "application/json",
            "Authorization": f"Bearer {read_access_token}",
        }

    async def logo(self, type: Type, id: str, size: Logo) -> str | None:
        result = await self.session.get(
            f"https://api.themoviedb.org/3/{type}/{id}/images",
            headers=self.headers,
            params={"include_image_language": "en,null"},
        )
        if result.is_success and (logos := result.json()["logos"]):
            return f"https://image.tmdb.org/t/p/{size}{logos[0]['file_path']}"

        return None

    async def episode(
        self, id: str, season: str, number: str, size: Still
    ) -> str | None:
        url = f"{self.BASE_URL}/tv/{id}/season/{season}/episode/{number}/images"
        result = await self.session.get(url, headers=self.headers)
        if result.is_success and (stills := result.json()["stills"]):
            return f"https://image.tmdb.org/t/p/{size}/{random.choice(stills)['file_path']}"

        return None
