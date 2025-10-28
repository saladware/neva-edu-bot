class TooBigAttachmentError(Exception):
    def __init__(self, url: str, max_size: int) -> None:
        self.url = url
        self.max_size = max_size
        super().__init__(f"File size exceeds limit of {max_size} bytes. URL: {url}")
