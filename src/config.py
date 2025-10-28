import os

from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://nevarono.spb.ru"

CHAT_ID = int(os.environ["NEVA_CHAT_ID"])

BOT_TOKEN = os.environ["NEVA_BOT_TOKEN"]
