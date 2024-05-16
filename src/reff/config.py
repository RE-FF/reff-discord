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
