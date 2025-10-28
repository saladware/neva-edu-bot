from dataclasses import dataclass
from typing import TYPE_CHECKING
from urllib.parse import urljoin, urlsplit

from src.config import BASE_URL

if TYPE_CHECKING:
    from datetime import datetime


@dataclass(frozen=True, slots=True)
class Author:
    name: str
    url: str


@dataclass(frozen=True, slots=True)
class Attachment:
    name: str
    url: str


def hashtag(keyword: str) -> str:
    snaked_keyword = "_".join(keyword.split())
    return f"#{snaked_keyword}"


@dataclass(frozen=True, slots=True)
class NewsPost:
    title: str
    category: str
    text: str
    url: str
    posted_at: datetime
    keywords: list[str]
    is_important: bool
    author: Author
    attachments: list[Attachment]

    @property
    def id(self) -> int:
        slug = urlsplit(self.url).path.split("/")[3]
        return int(slug[: slug.find("-")])

    @property
    def short_url(self) -> str:
        return urljoin(BASE_URL, f"novosti/1/{self.id}")

    def __str__(self) -> str:
        important_mark = "⚠️ " if self.is_important else ""
        keyword_hashtags = " ".join(map(hashtag, self.keywords))
        return (
            f"{important_mark}"
            f'<b><a href="{self.url}">{self.title}</a></b>\n\n'
            f"{self.text}\n\n"
            f"{self.posted_at:%d.%m.%Y  %H:%M}\n\n"
            f"{hashtag(self.category)} {keyword_hashtags}"
        )
