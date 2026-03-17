from __future__ import annotations

import re
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .config import DEFAULT_DOWNLOAD_DIR, DEFAULT_TIMEOUT, DEFAULT_USER_AGENT
from .models import DocumentLink, ListingEntry, Snapshot


def _safe_segment(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9\u4e00-\u9fff._-]+", "_", value).strip("_")
    return cleaned or "document"


class DocumentDownloader:
    def __init__(
        self,
        *,
        download_dir: Path | str | None = None,
        timeout: int = DEFAULT_TIMEOUT,
        user_agent: str = DEFAULT_USER_AGENT,
    ) -> None:
        self.download_dir = Path(download_dir or DEFAULT_DOWNLOAD_DIR)
        self.download_dir.mkdir(parents=True, exist_ok=True)
        self.timeout = timeout
        self.user_agent = user_agent

    def find_matches(self, snapshot: Snapshot, query: str) -> list[ListingEntry]:
        needle = query.strip().lower()
        exact = []
        fuzzy = []
        for entry in snapshot.entries:
            candidates = [
                entry.company_name.lower(),
                entry.source_id.lower(),
                (entry.stock_code or "").lower(),
            ]
            if needle in candidates:
                exact.append(entry)
            elif any(needle in value for value in candidates if value):
                fuzzy.append(entry)
        return exact or fuzzy

    def collect_links(
        self,
        entry: ListingEntry,
        *,
        include_previous: bool = False,
        include_html: bool = False,
    ) -> list[DocumentLink]:
        links = list(entry.documents)
        if include_previous:
            links.extend(entry.previous_submissions)
        if not include_html:
            links = [item for item in links if item.kind != "html"]
        return links

    def download_links(
        self,
        entry: ListingEntry,
        *,
        include_previous: bool = False,
        include_html: bool = False,
        limit: int = 10,
    ) -> tuple[list[Path], list[str]]:
        links = self.collect_links(
            entry,
            include_previous=include_previous,
            include_html=include_html,
        )[:limit]
        target_dir = self.download_dir / _safe_segment(entry.company_name)
        target_dir.mkdir(parents=True, exist_ok=True)

        downloaded_paths: list[Path] = []
        failures: list[str] = []
        for index, link in enumerate(links, start=1):
            suffix = ".pdf" if link.kind == "pdf" else ".html"
            name = (
                f"{index:02d}_{_safe_segment(link.published_date or 'unknown')}"
                f"_{_safe_segment(link.label)}{suffix}"
            )
            path = target_dir / name
            request = Request(link.url, headers={"User-Agent": self.user_agent})
            try:
                with urlopen(request, timeout=self.timeout) as response:
                    path.write_bytes(response.read())
                downloaded_paths.append(path)
            except (HTTPError, URLError, TimeoutError, OSError) as exc:
                failures.append(f"{link.label}: {link.url} ({exc})")
        return downloaded_paths, failures
