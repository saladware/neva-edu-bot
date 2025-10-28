from time import sleep

from src.config import BOT_TOKEN, CHAT_ID
from src.service import ManagedChat
from src.telegram import Telegram

CHECK_NEWS_PER_S = 60


def main() -> None:
    chat = ManagedChat(Telegram(BOT_TOKEN), CHAT_ID)
    while True:  # noqa: WPS457
        chat.publish_new_posts()
        sleep(CHECK_NEWS_PER_S)


if __name__ == "__main__":
    main()
