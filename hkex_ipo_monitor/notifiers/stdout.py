from __future__ import annotations

from .base import BaseNotifier


class StdoutNotifier(BaseNotifier):
    def send(self, message: str) -> None:
        print(message)
