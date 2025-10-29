import sys
from argparse import ArgumentParser
from time import sleep

from loguru import logger

from src.config import BOT_TOKEN, CHAT_ID
from src.service import ManagedChat
from src.telegram import Telegram

CHECK_NEWS_PER_S = 60


def main() -> None:
    argparser = ArgumentParser()
    argparser.add_argument("-P", "--publish-previous", action="store_true")
    args = argparser.parse_args()
    chat = ManagedChat(
        client=Telegram(BOT_TOKEN),
        chat_id=CHAT_ID,
        publish_previous=args.publish_previous,
    )
    try:
        while True:  # noqa: WPS457
            chat.publish_new_posts()
            sleep(CHECK_NEWS_PER_S)
    except KeyboardInterrupt:
        logger.info("stopped")
        sys.exit(0)


if __name__ == "__main__":
    main()
