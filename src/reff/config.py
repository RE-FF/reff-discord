import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass
class Config:
    BOT_TOKEN: str = os.environ["BOT_TOKEN"]
    POSTGRES_URL: str = os.environ["POSTGRES_URL"]
    SPN2_ACCESS: str = os.environ["SPN2_ACCESS"]
    SPN2_SECRET: str = os.environ["SPN2_SECRET"]
    TRAKT_CLIENT_ID: str = os.environ["TRAKT_CLIENT_ID"]
    TMDB_API_READACCESS: str = os.environ["TMDB_API_READACCESS"]
    EXCHANGERATE_TOKEN: str = os.environ["EXCHANGERATE_TOKEN"]
