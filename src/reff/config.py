import os

from dotenv import load_dotenv

load_dotenv()


class Config:
    BOT_TOKEN = os.environ["BOT_TOKEN"]
    DATABASE_URL = os.environ["DATABASE_URL"]
