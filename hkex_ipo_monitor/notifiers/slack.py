from __future__ import annotations

import json
from urllib.request import Request, urlopen

from .base import BaseNotifier


class SlackNotifier(BaseNotifier):
    def __init__(self, webhook_url: str, timeout: int = 15) -> None:
        self.webhook_url = webhook_url
        self.timeout = timeout

    def send(self, message: str) -> None:
        payload = json.dumps({"text": message}).encode("utf-8")
        request = Request(
            self.webhook_url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=self.timeout):
            return None
