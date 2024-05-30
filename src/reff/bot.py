import importlib
import inspect
import pkgutil
from typing import override

import disnake
import httpx
from disnake.ext import commands
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from .config import Config


class REFF(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix=".", intents=disnake.Intents.all(), reload=True)
        self.config = Config
        self.db_engine = create_async_engine(
            self.config.POSTGRES_URL,
            echo=True,
        )
        self.db_sessionmaker = async_sessionmaker(
            self.db_engine,
            expire_on_commit=False,
        )
        self.session = httpx.AsyncClient(
            follow_redirects=True,
            http2=True,
            headers={
                "User-Agent": "REFF Watcher (https://github.com/RE-FF/reff-discord)"
            },
        )

        self.load_cogs()

    @property
    def db_session(self) -> async_sessionmaker[AsyncSession]:
        return self.db_sessionmaker

    async def on_ready(self):
        print("The bot is ready!")

    @override
    async def on_command_error(
        self, context: commands.Context, exception: commands.CommandError
    ) -> None:
        if isinstance(exception, commands.MissingRequiredArgument):
            await context.send_help(context.command)
        else:
            await super().on_command_error(context, exception)

    def load_cogs(self):
        from reff import cogs

        try:
            import declarativex

            setattr(declarativex, "global_client", self.session)  # see _monkey
        except ImportError:
            pass

        cogs_found = set()
        for module_info in pkgutil.walk_packages(cogs.__path__, f"{cogs.__name__}."):
            module = importlib.import_module(module_info.name)
            if inspect.isfunction(getattr(module, "setup", None)):
                cogs_found.add(module_info.name)

        for cog in cogs_found:
            print(f"Loading: {cog}")
            self.load_extension(cog)

    def run(self):
        super().run(Config.BOT_TOKEN)
