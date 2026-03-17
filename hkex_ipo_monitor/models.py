from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


def normalize_company_key(company_name: str) -> str:
    chunks: list[str] = []
    for char in company_name.lower():
        if char.isalnum() or ("\u4e00" <= char <= "\u9fff"):
            chunks.append(char)
    return "".join(chunks)


def build_identity_key(
    market: str,
    company_name: str,
    *,
    source_id: str | None = None,
) -> str:
    source_key = (source_id or "").strip().lower()
    if source_key:
        return f"{market}:{source_key}"
    return f"{market}:{normalize_company_key(company_name)}"


@dataclass
class DocumentLink:
    label: str
    url: str
    published_date: str | None = None
    kind: str = "document"

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "DocumentLink":
        return cls(**payload)


@dataclass
class ListingEntry:
    identity_key: str
    source_id: str
    company_name: str
    market: str
    stage: str
    latest_posting_date: str | None = None
    source_updated_date: str | None = None
    source_file: str | None = None
    source_url: str | None = None
    stock_code: str | None = None
    sponsor: str | None = None
    status_code: str | None = None
    warning_pdf_url: str | None = None
    has_phip: bool = False
    documents: list[DocumentLink] = field(default_factory=list)
    previous_submissions: list[DocumentLink] = field(default_factory=list)

    def comparison_key(self) -> str:
        return build_identity_key(
            self.market,
            self.company_name,
            source_id=self.source_id,
        )

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["documents"] = [asdict(item) for item in self.documents]
        payload["previous_submissions"] = [
            asdict(item) for item in self.previous_submissions
        ]
        return payload

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "ListingEntry":
        payload = dict(payload)
        payload["documents"] = [
            DocumentLink.from_dict(item) for item in payload.get("documents", [])
        ]
        payload["previous_submissions"] = [
            DocumentLink.from_dict(item)
            for item in payload.get("previous_submissions", [])
        ]
        return cls(**payload)


@dataclass
class Snapshot:
    snapshot_id: str
    captured_at: str
    source_updated_dates: dict[str, str]
    entries: list[ListingEntry]

    def to_dict(self) -> dict[str, Any]:
        return {
            "snapshot_id": self.snapshot_id,
            "captured_at": self.captured_at,
            "source_updated_dates": dict(self.source_updated_dates),
            "entries": [entry.to_dict() for entry in self.entries],
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "Snapshot":
        return cls(
            snapshot_id=payload["snapshot_id"],
            captured_at=payload["captured_at"],
            source_updated_dates=dict(payload.get("source_updated_dates", {})),
            entries=[ListingEntry.from_dict(item) for item in payload.get("entries", [])],
        )

    def index(self) -> dict[str, ListingEntry]:
        return {entry.comparison_key(): entry for entry in self.entries}
