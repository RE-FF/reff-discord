from datetime import datetime, timezone
from typing import Literal

from declarativex import BaseClient, HeaderAuth, HTTPException, http, rate_limiter
from pydantic import AliasPath, BaseModel, Field, computed_field
from pydantic.dataclasses import dataclass

from reff import Config

from ..tmdb import Images, MediaType, TMDBClient


class Ids(BaseModel):
    slug: str | None = None
    trakt: int | None = None
    imdb: str | None = None
    tmdb: int | None = None
    tvdb: int | None = None


@dataclass
class Profile:
    username: str
    ids: Ids


class Show(BaseModel):
    title: str
    year: int
    ids: Ids

    @computed_field
    @property
    def url(self) -> str:
        return f"https://trakt.tv/shows/{self.ids.slug}"

    async def images(self):
        if self.ids.tmdb:
            try:
                return await TMDBClient.images(MediaType.TV, self.ids.tmdb)
            except HTTPException:
                return None


class Episode(BaseModel):
    id: int
    watched_at: str
    action: str
    type: Literal["episode"]
    show: Show
    title: str = Field(validation_alias=AliasPath("episode", "title"))
    season: int = Field(validation_alias=AliasPath("episode", "season"))
    number: int = Field(validation_alias=AliasPath("episode", "number"))
    ids: Ids = Field(validation_alias=AliasPath("episode", "ids"))

    @computed_field
    @property
    def url(self) -> str:
        return f"https://trakt.tv/shows/{self.show.ids.slug}/seasons/{self.season}/episodes/{self.number}"

    async def images(self) -> Images | None:
        if self.show.ids.tmdb:
            try:
                return await TMDBClient.images(
                    MediaType.TV,
                    self.show.ids.tmdb,
                    season=self.season,
                    episode=self.number,
                    include_image_language="en,null",
                )
            except HTTPException:
                return None


class Movie(BaseModel):
    id: int
    watched_at: str
    action: str
    type: Literal["movie"]
    title: str = Field(validation_alias=AliasPath("movie", "title"))
    year: int = Field(validation_alias=AliasPath("movie", "year"))
    ids: Ids = Field(validation_alias=AliasPath("movie"))

    @computed_field
    @property
    def url(self) -> str:
        return f"https://trakt.tv/movies/{self.ids.slug}"

    async def images(self) -> Images | None:
        if self.ids.tmdb:
            try:
                return await TMDBClient.images(
                    MediaType.MOVIE,
                    self.ids.tmdb,
                    include_image_language="en,null",
                )
            except HTTPException:
                return None


@rate_limiter(1000, 5 * 60)
class _TraktClient(BaseClient):
    base_url = "https://api.trakt.tv"
    default_headers = {
        "Content-Type": "application/json",
        "trakt-api-version": "2",
    }
    auth = HeaderAuth("trakt-api-key", Config.TRAKT_CLIENT_ID)

    @http("GET", "/users/{user_slug}")
    async def profile(self, user_slug: str) -> Profile: ...

    @http("GET", "/users/{user_slug}/history")
    async def recent_history(
        self, user_slug: str, start_at: str | None = None
    ) -> list[Movie | Episode]: ...

    def now_utc_iso8601(self):
        """Return current UTC time in Trakt Compatible ISO8601."""
        return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


TraktClient = _TraktClient()
