from abc import abstractmethod
from asyncio import TaskGroup, run
from typing import Any, Protocol

import disnake
import httpx
from aiolimiter import AsyncLimiter
from disnake.ext import commands
from urlextract import URLExtract

from ..bot import REFF
from ..config import Config


class Archive(commands.Cog):
    """We going to rescue your shit."""

    def __init__(self, bot: REFF):
        self.bot = bot
        self.url_extract = URLExtract()
        self.client = httpx.AsyncClient()

    @commands.group(
        brief="we going to rescue your shit",
        invoke_without_command=True,
    )
    async def archive(self, ctx: commands.Context, *, args):
        pass

    @commands.Cog.listener(disnake.Event.message)
    async def auto_archive(self, message: disnake.Message):
        if message.author.bot:
            return
        urls = self.url_extract.find_urls(text=message.clean_content, only_unique=True)
        async with TaskGroup() as tg:
            for url in urls:
                tg.create_task(ArchiveOrg.archive(url, session=self.client))

    def cog_unload(self) -> None:
        run(self.client.aclose())


def setup(bot: REFF):
    bot.add_cog(Archive(bot))


class ArchiveService(Protocol):
    DEFAULT_USER_AGENT: str = "REFF Watcher (https://github.com/RE-FF/reff-discord)"

    @classmethod
    @abstractmethod
    async def archive(cls, url: str, session: Any) -> str | dict | None: ...


class ArchiveOrg(ArchiveService):
    """Capture webpage using Save Page Now 2 (SPN2) API

    Documentation: https://docs.google.com/document/d/1Nsv52MvSjbLb2PCpHlat0gkzw0EvtSgpKHu4mk0MnrA/edit
    """

    LIMITER = AsyncLimiter(12)

    @classmethod
    async def archive(cls, url: str, session: httpx.AsyncClient) -> str | dict | None:
        headers = {
            "Accept": "application/json",
            "User-Agent": cls.DEFAULT_USER_AGENT,
            "Authorization": f"LOW {Config.SPN2_ACCESS}:{Config.SPN2_SECRET}",
        }
        async with cls.LIMITER:
            result = await session.post(
                "https://web.archive.org/save",
                headers=headers,
                timeout=None,
                data=dict(url=url),
            )
            if result.status_code == httpx.codes.OK:
                return result.json()
            else:
                return None
