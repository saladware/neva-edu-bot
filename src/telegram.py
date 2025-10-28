import json
from typing import IO, Literal

import httpx

BASE_URL = "https://api.telegram.org/"


class Telegram:
    """HTTPX telegram bot api client with `send_message` and `send_documents` methods"""

    def __init__(self, bot_token: str) -> None:
        self.bot_token = bot_token
        self.client = httpx.Client(base_url=BASE_URL, timeout=60)

    def send_message(
        self, chat_id: int, text: str, parse_mode: Literal["html"] = "html"
    ) -> int:
        res = self.client.post(
            url=self._method("sendMessage"),
            json={
                "chat_id": chat_id,
                "text": text,
                "parse_mode": parse_mode,
            },
        )
        res.raise_for_status()
        return int(res.json()["result"]["message_id"])

    def send_documents(
        self, chat_id: int, documents: list[IO[bytes]], reply_for: int | None = None
    ) -> None:
        media_docs = list[dict[str, str]]()
        files = dict[str, IO[bytes]]()
        for doc in documents:
            if not isinstance(doc.name, str):
                raise TypeError(doc.name)
            files[doc.name] = doc
            media_docs.append({"type": "document", "media": f"attach://{doc.name}"})
        payload: dict[str, str] = {
            "chat_id": str(chat_id),
            "media": json.dumps(media_docs),
        }
        if reply_for is not None:
            payload["reply_parameters"] = json.dumps({"message_id": reply_for})
        res = self.client.post(
            url=self._method("sendMediaGroup"),
            data=payload,
            files=files,
        )
        res.raise_for_status()

    def _method(self, method: str) -> str:
        return f"/bot{self.bot_token}/{method}"
