from enum import StrEnum

from declarativex import BaseClient, BearerAuth, http, rate_limiter
from pydantic.dataclasses import dataclass

from reff import Config


class MediaType(StrEnum):
    MOVIE = "movie"
    TV = "tv"


class ImageSize(StrEnum):
    W45 = "w45"
    W92 = "w92"
    W154 = "w154"
    W164 = "w154"
    W185 = "w185"
    W300 = "w300"
    W342 = "w342"
    W500 = "w500"
    W780 = "w780"
    W1280 = "w1280"
    H632 = "h632"
    ORIGINAL = "original"


@dataclass
class Image:
    aspect_ratio: float
    height: int
    file_path: str
    iso_639_1: str | None
    vote_average: float
    vote_count: int
    width: int

    def get_url(self, size: ImageSize = ImageSize.ORIGINAL) -> str | None:
        return (
            f"https://image.tmdb.org/t/p/{size}{self.file_path}"
            if self.file_path
            else None
        )


@dataclass
class Images:
    id: int
    backdrops: list[Image] | None = None
    logos: list[Image] | None = None
    posters: list[Image] | None = None
    profiles: list[Image] | None = None
    stills: list[Image] | None = None


@rate_limiter(40, 1)
class _TMDBClient(BaseClient):
    """
    Docs: https://developer.themoviedb.org/docs
    References: https://developer.themoviedb.org/reference
    Rate limit: https://developer.themoviedb.org/docs/rate-limiting
    """

    # declarativex use urljoin internally, path versioning won't work
    base_url = "https://api.themoviedb.org"
    auth = BearerAuth(Config.TMDB_API_READACCESS)

    async def images(
        self,
        media_type: MediaType,
        media_id: int,
        season: int | None = None,
        episode: int | None = None,
        include_image_language: str = "",
        language: str = "",
    ):
        inject = ""
        if media_type == MediaType.TV:
            if season and episode:
                inject = f"season/{season}/episode/{episode}/"
            elif season:
                inject = f"season/{season}/"

        return await self.__images(
            media_type, media_id, inject, include_image_language, language
        )

    @http("GET", "/3/{media_type}/{media_id}/{_inject}images")
    async def __images(
        self,
        media_type: MediaType,
        media_id: int,
        _inject: str,
        include_image_language: str = "",
        language: str = "",
    ) -> Images: ...


TMDBClient = _TMDBClient()
