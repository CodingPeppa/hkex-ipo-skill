from __future__ import annotations

from datetime import datetime
from urllib.parse import urljoin

from .config import BASE_DOC_URL, SourceDefinition
from .models import DocumentLink, ListingEntry, build_identity_key


def parse_date(raw: str | None) -> str | None:
    if not raw:
        return None
    value = raw.strip()
    for pattern in ("%d/%m/%Y", "%Y-%m-%d", "%Y/%m/%d", "%Y%m%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(value, pattern).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return value


def absolute_url(url: str | None) -> str | None:
    if not url:
        return None
    if url.startswith("http://") or url.startswith("https://"):
        return url
    return urljoin(BASE_DOC_URL, url)


def _label(value: str | None, fallback: str) -> str:
    cleaned = (value or "").strip()
    return cleaned or fallback


def extract_documents(items: list[dict], default_prefix: str) -> list[DocumentLink]:
    documents: list[DocumentLink] = []
    for item in items:
        published_date = parse_date(item.get("d"))
        file_title = item.get("nF")
        pdf_url = absolute_url(item.get("u1"))
        html_url = absolute_url(item.get("u2"))

        if pdf_url:
            documents.append(
                DocumentLink(
                    label=_label(item.get("nS1") or file_title, f"{default_prefix} PDF"),
                    url=pdf_url,
                    published_date=published_date,
                    kind="pdf",
                )
            )
        if html_url:
            documents.append(
                DocumentLink(
                    label=_label(item.get("nS2") or file_title, f"{default_prefix} HTML"),
                    url=html_url,
                    published_date=published_date,
                    kind="html",
                )
            )
    return documents


def normalize_entry(
    raw_item: dict,
    source: SourceDefinition,
    source_updated_date: str | None,
) -> ListingEntry:
    company_name = str(raw_item.get("a", "")).strip()
    source_id = str(raw_item.get("id") or raw_item.get("st") or company_name)
    identity_key = build_identity_key(
        source.market,
        company_name,
        source_id=source_id,
    )

    latest_posting_date = parse_date(raw_item.get("d") or raw_item.get("rd"))
    documents = extract_documents(raw_item.get("ls", []), "Current")
    previous_submissions = extract_documents(raw_item.get("ps", []), "Previous")

    sponsor = raw_item.get("s") if source.stage == "returned" else None
    stock_code = str(raw_item.get("st")).zfill(5) if raw_item.get("st") else None

    return ListingEntry(
        identity_key=identity_key,
        source_id=source_id,
        company_name=company_name,
        market=source.market,
        stage=source.stage,
        latest_posting_date=latest_posting_date,
        source_updated_date=parse_date(source_updated_date),
        source_file=source.file_name,
        source_url=source.url,
        stock_code=stock_code,
        sponsor=sponsor,
        status_code=raw_item.get("s"),
        warning_pdf_url=absolute_url(raw_item.get("w")),
        has_phip=bool(raw_item.get("hasPhip")) or source.stage == "active_phip",
        documents=documents,
        previous_submissions=previous_submissions,
    )
