import asyncio
import os
from pathlib import Path

import disnake
from disnake.ext import commands
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from .config import Config
from .models import Base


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

        async def create_db_and_tables():
            async with self.db_engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)

        self.load_extensions(Path(os.path.dirname(os.path.realpath(__file__))) / "cogs")

        asyncio.run(create_db_and_tables())

    @property
    def session(self) -> async_sessionmaker[AsyncSession]:
        return self.db_sessionmaker

    async def on_ready(self):
        print("The bot is ready!")

    async def on_command_error(
        self, ctx: commands.Context, exception: commands.CommandError
    ) -> None:
        if isinstance(exception, commands.MissingRequiredArgument):
            await ctx.send_help(ctx.command)
        else:
            await super().on_command_error(ctx, exception)

    def run(self):
        super().run(Config.BOT_TOKEN)
