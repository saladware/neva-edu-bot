import html
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urljoin

import httpx
from loguru import logger
from lxml.html import Element, HtmlElement, fromstring, tostring

from src.config import BASE_URL
from src.entities import Attachment, Author, NewsPost

NEWS_URL = urljoin(BASE_URL, "novosti")

GET_PAGE_TIMEOUT_S = 20

_RE_TARGET_ID = re.compile(r"document\.getElementById\('([^']+)'\)")
_RE_ADDY_TEXT = re.compile(
    r"var\s+addy_text\w*\s*=\s*((?:'[^']*'\s*\+\s*)*'[^']*');", re.DOTALL
)
_RE_ADDY_INIT = re.compile(
    r"var\s+addy\w*\s*=\s*((?:'[^']*'\s*\+\s*)*'[^']*');", re.DOTALL
)
_RE_STRING_LITS = re.compile(r"'([^']*)'")


def _concat_and_unescape(expr: str) -> str:
    return html.unescape("".join(_RE_STRING_LITS.findall(expr)))


def _uncloak_emails(tree: HtmlElement) -> None:
    scripts = tree.xpath(
        ".//script[contains(., 'var prefix') and contains(., 'var path')"
        " and contains(., 'getElementById(')]"
    )
    for script in scripts:
        code = script.text or ""

        m_id = _RE_TARGET_ID.search(code)
        if not m_id:
            continue
        target_id = m_id.group(1)

        m_fulls = list(_RE_ADDY_TEXT.finditer(code))
        email = None
        if m_fulls:
            email = _concat_and_unescape(m_fulls[-1].group(1))

        if not email:
            parts = list[str]()
            for mail in _RE_ADDY_INIT.finditer(code):
                parts.append(_concat_and_unescape(mail.group(1)))
            if parts:
                email = "".join(parts)

            if email and email.startswith("mailto:"):
                email = email[len("mailto:") :]

        if not email or "@" not in email:
            continue

        anchor = Element("a", href=f"mailto:{email}")
        anchor.text = email

        nodes = tree.xpath(f"//*[@id='{target_id}']")
        container = nodes[0] if nodes else script.getparent()
        if container is None:
            continue
        container.clear()
        container.append(anchor)

        script.drop_tree()


def parse_posts() -> list[NewsPost]:
    posts = list[NewsPost]()
    page = httpx.get(NEWS_URL, timeout=GET_PAGE_TIMEOUT_S, follow_redirects=True)
    root = fromstring(page.content)
    root.make_links_absolute(BASE_URL)
    for news_div in root.xpath("//div[contains(@class, 'news-item')]"):
        post = NewsPost(
            title=news_div.xpath(
                "normalize-space(./h2[@class='title-style-a semi']/a)"
            ),
            text=_extract_text(news_div.xpath('./div[@class="desc"]')[0]),
            posted_at=_parse_human_datetime(
                news_div.xpath(
                    "normalize-space(./div[@class='info']/span[@class='date'])"
                )
            ),
            author=Author("", ""),
            is_important=news_div.xpath("contains(@class, 'itemIsFeatured')"),
            url=news_div.xpath("string(./h2[@class='title-style-a semi']/a/@href)"),
            category=news_div.xpath("string(./div[@class='info']/a[1])"),
            keywords=_extract_keywords(news_div),
            attachments=_extract_files(news_div),
        )
        posts.append(post)
    return posts


_HUMAN_MONTHS = (
    "января",
    "февраля",
    "марта",
    "апреля",
    "мая",
    "июня",
    "июля",
    "августа",
    "сентября",
    "октября",
    "ноября",
    "декабря",
)


_MSK_TZ = timezone(timedelta(hours=3), name="MSK")


def _parse_human_datetime(human_datetime: str) -> datetime:
    """
    Parse datetime from Russian format like 'Четверг, 11 сентября 2025 19:05'.
    """
    parts = human_datetime.split()

    return datetime(
        year=int(parts[3]),
        month=_HUMAN_MONTHS.index(parts[2]) + 1,
        day=int(parts[1]),
        hour=int(parts[4][:2]),
        minute=int(parts[4][3:]),
        tzinfo=_MSK_TZ,
    )


_FORMATTING_TAGS = frozenset(
    ("strong", "b", "strike", "del", "underline", "u", "i", "em")
)


_antibot_email_pattern = re.compile(
    r'<a href="mailto:([^"]+)"></a>Этот адрес электронной почты защищен от спам-ботов\.'
    r" Для просмотра адреса в вашем браузере должен быть включен Javascript\."
)


_EXTRACT_TEXT_REPLACEMENTS: tuple[tuple[str, str], ...] = (
    ("<p>", ""),
    ("</p>", "\n"),
    ("<div>", ""),
    ("</div>", "\n"),
    ("<br>", "\n"),
    ("\n<li>", "\n<b>•</b> "),
    ("</li>", ""),
)


def _extract_text(desc_div: HtmlElement) -> str:
    desc_div = fromstring(tostring(desc_div))
    _uncloak_emails(desc_div)
    _replace_strong_a(desc_div)
    for element in desc_div.iter():
        match element.tag:
            case "span" | "ul" | "ol":
                element.drop_tag()
            case "script":
                element.drop_tree()
            case "a":
                href = element.attrib["href"]
                element.attrib.clear()
                element.attrib["href"] = href
            case _ if element.tag in _FORMATTING_TAGS:
                element.attrib.clear()
            case "div" | "p":
                element.attrib.clear()
            case "br" | "li":
                element.attrib.clear()
            case unexpected_tag:
                logger.warning("dropped unexpected tag: {}", unexpected_tag)
                element.drop_tag()

    text = tostring(desc_div, encoding="unicode")
    for old, new in _EXTRACT_TEXT_REPLACEMENTS:
        text = text.replace(old, new)
    text = re.sub(r"(?:\n\s*){3,}", "\n\n", text)
    return re.sub(_antibot_email_pattern, r'<a href="mailto:\1">\1</a>', text.strip())


def _replace_strong_a(tree: HtmlElement) -> None:
    for strong in tree.xpath("//strong[count(*)=1 and a]"):
        anchor = strong.find("a")
        if anchor is not None:
            a_attrs = dict(anchor.attrib)
            new_strong = Element("strong")
            if anchor.text:
                new_strong.text = anchor.text
            new_a = Element("a", attrib=a_attrs)
            new_a.append(new_strong)
            if anchor.tail:
                new_a.tail = anchor.tail
            strong.getparent().replace(strong, new_a)


def _extract_files(news_div: HtmlElement) -> list[Attachment]:
    files = list[Attachment]()
    for file_a in news_div.xpath(
        "./div[@class='add']/div[contains(text(), 'Прикрепленные файлы:')]/a"
    ):
        href: str = file_a.xpath("normalize-space(@href)")
        files.append(
            Attachment(
                name=file_a.xpath("normalize-space(.)"),
                url=urljoin(BASE_URL, href) if href.startswith("/") else href,
            )
        )
    return files


def _extract_keywords(news_div: HtmlElement) -> list[str]:
    keywords = list[str]()
    for keyword_a in news_div.xpath(
        "./div[@class='add']/div[contains(text(), 'Ключевые слова:')]/a"
    ):
        keywords.append(keyword_a.xpath("normalize-space(.)"))
    return keywords
