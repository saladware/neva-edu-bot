import mimetypes
from collections import deque
from contextlib import ExitStack
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import sleep
from typing import IO, TYPE_CHECKING, Final

import httpx
from loguru import logger

from src.parser import parse_posts
from src.utils.download import download_file

if TYPE_CHECKING:
    from src.entities import NewsPost
    from src.telegram import (
        Telegram,
    )

SEND_POST_DELAY_S: Final[float] = 0.2


def _ensure_ext_head(url: str) -> str | None:
    with httpx.Client(timeout=10) as client:
        res = client.head(url, follow_redirects=True)
        ct = res.headers.get("content-type")
        if ct:
            ext = mimetypes.guess_extension(ct.split(";")[0].strip())
            return ext or None
    return None


def _filename_with_ext(name: str, url: str) -> str:
    if Path(name).suffix:
        return name
    ext = _ensure_ext_head(url) or ""
    return f"{name}{ext}"


class ManagedChat:
    def __init__(
        self,
        client: Telegram,
        chat_id: int,
        *,
        publish_previous: bool = False,
    ) -> None:
        self.client = client
        self.published_posts: deque[int] = deque[int](
            [] if publish_previous else [post.id for post in parse_posts()], maxlen=10
        )
        self.chat_id = chat_id

    def publish_new_posts(self) -> None:
        posts = sorted(parse_posts(), key=lambda post: post.posted_at)
        new_posts = [post for post in posts if post.id not in self.published_posts]
        if new_posts:
            logger.info("Found {} new posts", len(new_posts))
            self.publish_posts(new_posts)
            self.published_posts.extend([post.id for post in new_posts])
        logger.debug("No new posts")

    def publish_post(self, post: NewsPost) -> None:
        message_id = self.client.send_message(self.chat_id, str(post))
        logger.info("Post {} was published", post.id)
        if not post.attachments:
            return
        with ExitStack() as stack:
            files: list[IO[bytes]] = []
            for attachment in post.attachments:
                tempfile = stack.enter_context(NamedTemporaryFile(mode="w+b"))
                download_file(attachment.url, tempfile)
                tempfile.name = _filename_with_ext(attachment.name, attachment.url)
                files.append(tempfile)

            self.client.send_documents(self.chat_id, files, reply_for=message_id)
        logger.info("Attachments was sent for {}", post.id)

    def publish_posts(
        self,
        posts: list[NewsPost],
        delay: float = SEND_POST_DELAY_S,
    ) -> None:
        posts = sorted(posts, key=lambda post: post.posted_at)
        for post in posts:
            self.publish_post(post)
            sleep(delay)
