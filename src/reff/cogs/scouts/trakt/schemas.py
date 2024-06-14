from enum import StrEnum
from typing import Any

from declarativex import HTTPException
from pydantic import (
    AliasChoices,
    BaseModel,
    Field,
    ValidationInfo,
    computed_field,
    field_validator,
    model_validator,
)
from pydantic.dataclasses import dataclass

from ..tmdb import Images, MediaType, TMDBClient


class Ids(BaseModel):
    slug: str | None = None
    trakt: int | None = None
    imdb: str | None = None
    tmdb: int | None = None
    tvdb: int | None = None
    tvrage: int | None = None


class ItemType(StrEnum):
    MOVIE = "movie"
    SHOW = "show"
    SEASON = "season"
    EPISODE = "episode"


class Movie(BaseModel):
    title: str
    year: int | None
    ids: Ids

    @computed_field
    @property
    def url(self) -> str:
        return f"https://trakt.tv/movies/{self.ids.slug}"

    async def images(self) -> Images | None:
        if self.ids.tmdb:
            try:
                return await TMDBClient.images(
                    media_type=MediaType.MOVIE,
                    media_id=self.ids.tmdb,
                    include_image_language="en,null",
                )
            except HTTPException:
                return None


class Show(BaseModel):
    title: str
    year: int | None
    ids: Ids

    @computed_field
    @property
    def url(self) -> str:
        return f"https://trakt.tv/shows/{self.ids.slug}"

    async def images(self) -> Images | None:
        if self.ids.tmdb:
            try:
                return await TMDBClient.images(
                    media_type=MediaType.TV,
                    media_id=self.ids.tmdb,
                    include_image_language="en,null",
                )
            except HTTPException:
                return None


class Season(BaseModel):
    number: int
    ids: Ids
    show: Show

    @computed_field
    @property
    def url(self) -> str:
        return f"https://trakt.tv/shows/{self.show.ids.slug}/seasons/{self.number}"

    async def images(self) -> Images | None:
        if self.show.ids.tmdb:
            try:
                return await TMDBClient.images(
                    MediaType.TV,
                    self.show.ids.tmdb,
                    season=self.number,
                    include_image_language="en,null",
                )
            except HTTPException:
                return None


class Episode(BaseModel):
    title: str
    season: int
    number: int
    ids: Ids
    show: Show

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


class InjectShowValidator(BaseModel):
    @model_validator(mode="before")
    @classmethod
    def inject_show(cls, data: Any):
        if isinstance(data, dict):
            if data["type"] in (ItemType.EPISODE, ItemType.SEASON):
                data[data["type"]]["show"] = data["show"]
        return data

    @staticmethod
    def set_validation_model(v, validation_info: ValidationInfo):
        vals = validation_info.data
        if vals["type"] == ItemType.SHOW:
            return Show.model_validate(v)
        elif vals["type"] == ItemType.MOVIE:
            return Movie.model_validate(v)

        return v


class HistoryItem(InjectShowValidator):
    id: int
    type: ItemType
    action: str
    watched_at: str
    item: Movie | Episode = Field(validation_alias=AliasChoices("movie", "episode"))


class ListItem(InjectShowValidator):
    id: int
    type: ItemType
    rank: int
    listed_at: str
    notes: str | None
    item: Movie | Show | Season | Episode = Field(
        validation_alias=AliasChoices("movie", "show", "season", "episode")
    )

    _set_item_validation_model = field_validator("item", mode="plain")(
        InjectShowValidator.set_validation_model
    )


@dataclass
class Profile:
    username: str
    ids: Ids
