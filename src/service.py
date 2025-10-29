import mimetypes
import re
from collections import deque
from contextlib import ExitStack
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import sleep
from typing import IO, TYPE_CHECKING

import httpx
from loguru import logger

from src.parser import parse_posts
from src.utils.download import download_file

if TYPE_CHECKING:
    from src.entities import NewsPost
    from src.telegram import (
        Telegram,
    )

SEND_POST_DELAY_S = 0.2


def infer_file_extension(url: str) -> str | None:
    res = httpx.head(url, timeout=10, follow_redirects=True)
    content_disposition = res.headers.get("content-disposition")
    if content_disposition is not None:
        match = re.search(r'filename="([^"]+)"', content_disposition)
        if match:
            filename = match.group(1)
            ext = Path(filename).suffix
            if ext:
                logger.debug("ext from disposition {} {}", ext, url)
                return ext
            logger.warning("Found filename without ext {} {}", filename, url)
        logger.warning(
            "Found wrong content-disposition header ({}) URL: {}",
            content_disposition,
            url,
        )
    content_type = res.headers.get("content-type")
    if content_type:
        ext = mimetypes.guess_extension(content_type.split(";")[0].strip())
        if ext:
            logger.debug("ext from content_type {} {}", ext, url)
            return ext
    logger.error("ext was not inferred for URL {}", url)
    return None


def _filename_with_ext(name: str, url: str) -> str:
    if Path(name).suffix:
        return name
    ext = infer_file_extension(url) or ""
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
            try:
                self.publish_post(post)
            except Exception:
                logger.exception(
                    "some error occurred while publishing post {}", post.id
                )
                raise
            sleep(delay)
