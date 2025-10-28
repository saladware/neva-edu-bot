from typing import IO

import httpx
from loguru import logger

from src.exceptions import TooBigAttachmentError

CHUNK_SIZE = 4096

TIMEOUT_S = 60

KB = 1024

MAX_FILE_SIZE = 50 * KB**2  # noqa: WPS432


def human_readable_size(size_bytes: int) -> str:
    """
    Converts a file size in bytes to a human-readable format.
    """
    if size_bytes == 0:
        return "0B"
    size = float(size_bytes)
    units = ("B", "KB", "MB", "GB", "TB", "PB", "EB", "ZB", "YB")
    inc = 0
    while size >= KB and inc < len(units) - 1:
        size /= KB
        inc += 1
    return f"{size:.2f}{units[inc]}"


def download_file(
    url: str,
    buf: IO[bytes],
    chunk_size: int = CHUNK_SIZE,
    timeout: int = TIMEOUT_S,
    max_size: int = MAX_FILE_SIZE,
) -> None:
    """download big file chunked into binary buffer with size limit"""
    total_size = 0
    with httpx.stream("GET", url, follow_redirects=True, timeout=timeout) as response:
        response.raise_for_status()
        for chunk in response.iter_bytes(chunk_size):
            total_size += len(chunk)
            if total_size > max_size:
                raise TooBigAttachmentError(url, max_size)
            buf.write(chunk)
        buf.seek(0)
    logger.info("File {} was downloaded. Size={}", url, human_readable_size(total_size))
