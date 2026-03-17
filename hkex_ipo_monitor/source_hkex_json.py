from __future__ import annotations

import json
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .config import DEFAULT_TIMEOUT, DEFAULT_USER_AGENT, HKEX_SOURCES, SourceDefinition
from .models import Snapshot
from .normalizer import normalize_entry


class HKEXFetchError(RuntimeError):
    """Raised when a HKEX source cannot be fetched or decoded."""


class HKEXJsonClient:
    def __init__(
        self,
        *,
        timeout: int = DEFAULT_TIMEOUT,
        user_agent: str = DEFAULT_USER_AGENT,
    ) -> None:
        self.timeout = timeout
        self.user_agent = user_agent

    def fetch_source(self, source: SourceDefinition) -> tuple[str | None, list]:
        request = Request(source.url, headers={"User-Agent": self.user_agent})
        try:
            with urlopen(request, timeout=self.timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise HKEXFetchError(f"Failed to fetch {source.file_name}: {exc}") from exc

        updated_date = payload.get("uDate")
        entries = [
            normalize_entry(item, source, updated_date) for item in payload.get("app", [])
        ]
        return updated_date, entries

    def fetch_snapshot(self, sources: list[SourceDefinition] | None = None) -> Snapshot:
        chosen_sources = sources or HKEX_SOURCES
        source_updated_dates: dict[str, str] = {}
        entries = []

        for source in chosen_sources:
            updated_date, normalized_entries = self.fetch_source(source)
            source_updated_dates[source.name] = updated_date or ""
            entries.extend(normalized_entries)

        entries.sort(key=lambda item: (item.market, item.stage, item.company_name))
        snapshot_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        captured_at = datetime.now(timezone.utc).isoformat()
        return Snapshot(
            snapshot_id=snapshot_id,
            captured_at=captured_at,
            source_updated_dates=source_updated_dates,
            entries=entries,
        )
