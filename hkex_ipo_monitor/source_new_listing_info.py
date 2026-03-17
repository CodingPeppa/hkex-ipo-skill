from __future__ import annotations

import html
import re
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .config import (
    DEFAULT_TIMEOUT,
    DEFAULT_USER_AGENT,
    GEM_NEW_LISTING_INFO_URL,
    MAIN_NEW_LISTING_INFO_URL,
)
from .models import (
    DocumentLink,
    ListingEntry,
    Snapshot,
    build_identity_key,
    normalize_company_key,
)

UPDATED_RE = re.compile(r'<div class="last-updated">Updated:\s*([^<]+)</div>', re.I)
ROW_RE = re.compile(r"<tr>(.*?)</tr>", re.I | re.S)
CELL_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.I | re.S)
LINK_RE = re.compile(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', re.I | re.S)
TAG_RE = re.compile(r"<[^>]+>")
DATE_IN_URL_RE = re.compile(r"/(20\d{2})/(\d{2})(\d{2})/")


class NewListingInfoFetchError(RuntimeError):
    """Raised when the new listing information page cannot be fetched or parsed."""


def _clean_text(value: str) -> str:
    cleaned = TAG_RE.sub(" ", value)
    cleaned = html.unescape(cleaned).replace("\xa0", " ")
    return " ".join(cleaned.split())


def _extract_links(cell_html: str, label: str, kind: str) -> list[DocumentLink]:
    links: list[DocumentLink] = []
    for url, _text in LINK_RE.findall(cell_html):
        published_date = None
        match = DATE_IN_URL_RE.search(url)
        if match:
            year, month, day = match.groups()
            published_date = f"{year}-{month}-{day}"
        links.append(
            DocumentLink(
                label=label,
                url=html.unescape(url),
                published_date=published_date,
                kind=kind,
            )
        )
    return links


def _derive_stage(
    announcement_links: list[DocumentLink],
    prospectus_links: list[DocumentLink],
    allotment_links: list[DocumentLink],
) -> str | None:
    if allotment_links:
        return "allotment_results_published"
    if prospectus_links:
        return "prospectus_published"
    if announcement_links:
        return "new_listing_announcement"
    return None


def _latest_doc_date(*groups: list[DocumentLink], fallback: str | None = None) -> str | None:
    dates = sorted(
        {
            item.published_date
            for group in groups
            for item in group
            if item.published_date
        }
    )
    return dates[-1] if dates else fallback


def parse_new_listing_info_page(
    page_html: str,
    *,
    market: str,
    source_url: str,
    source_name: str,
) -> tuple[str | None, list[ListingEntry]]:
    updated_match = UPDATED_RE.search(page_html)
    updated_date = updated_match.group(1).strip() if updated_match else None

    marker = "NEW LISTINGS - ANNOUNCEMENTS, PROSPECTUSES"
    marker_index = page_html.find(marker)
    if marker_index == -1:
        raise NewListingInfoFetchError(
            f"Could not find new listing table marker in {source_name}"
        )

    table_match = re.search(
        r"<table[^>]*>(.*?)</table>", page_html[marker_index:], re.I | re.S
    )
    if not table_match:
        raise NewListingInfoFetchError(f"Could not find listing table in {source_name}")

    tbody_match = re.search(r"<tbody>(.*?)</tbody>", table_match.group(1), re.I | re.S)
    if not tbody_match:
        raise NewListingInfoFetchError(f"Could not find listing table body in {source_name}")

    entries: list[ListingEntry] = []
    for row_html in ROW_RE.findall(tbody_match.group(1)):
        cells = CELL_RE.findall(row_html)
        if len(cells) < 5:
            continue

        stock_code = _clean_text(cells[0]) or None
        company_name = _clean_text(cells[1])
        announcement_links = _extract_links(
            cells[2], "New Listing Announcement", "new_listing_announcement"
        )
        prospectus_links = _extract_links(
            cells[3], "Prospectus", "prospectus"
        )
        allotment_links = _extract_links(
            cells[4], "Allotment Results", "allotment_results"
        )
        stage = _derive_stage(announcement_links, prospectus_links, allotment_links)
        if not company_name or stage is None:
            continue

        source_id_suffix = stock_code or normalize_company_key(company_name)
        source_id = f"{source_name}:{source_id_suffix}"
        documents = announcement_links + prospectus_links + allotment_links
        identity_key = build_identity_key(
            market,
            company_name,
            source_id=source_id,
        )
        entries.append(
            ListingEntry(
                identity_key=identity_key,
                source_id=source_id,
                company_name=company_name,
                market=market,
                stage=stage,
                latest_posting_date=_latest_doc_date(
                    announcement_links,
                    prospectus_links,
                    allotment_links,
                    fallback=updated_date,
                ),
                source_updated_date=updated_date,
                source_file=source_name,
                source_url=source_url,
                stock_code=stock_code,
                documents=documents,
            )
        )

    entries.sort(key=lambda item: (item.market, item.stage, item.company_name))
    return updated_date, entries


class NewListingInfoClient:
    def __init__(
        self,
        *,
        timeout: int = DEFAULT_TIMEOUT,
        user_agent: str = DEFAULT_USER_AGENT,
    ) -> None:
        self.timeout = timeout
        self.user_agent = user_agent

    def _fetch_page(self, source_url: str, source_name: str, market: str) -> tuple[str | None, list[ListingEntry]]:
        request = Request(source_url, headers={"User-Agent": self.user_agent})
        try:
            with urlopen(request, timeout=self.timeout) as response:
                payload = response.read().decode("utf-8")
        except (HTTPError, URLError, TimeoutError, UnicodeDecodeError) as exc:
            raise NewListingInfoFetchError(
                f"Failed to fetch {source_name}: {exc}"
            ) from exc

        return parse_new_listing_info_page(
            payload,
            market=market,
            source_url=source_url,
            source_name=source_name,
        )

    def fetch_snapshot(self) -> Snapshot:
        source_updated_dates: dict[str, str] = {}
        entries: list[ListingEntry] = []

        for market, source_name, source_url in (
            ("mainboard", "main_new_listing_information", MAIN_NEW_LISTING_INFO_URL),
            ("gem", "gem_new_listing_information", GEM_NEW_LISTING_INFO_URL),
        ):
            updated_date, market_entries = self._fetch_page(source_url, source_name, market)
            source_updated_dates[source_name] = updated_date or ""
            entries.extend(market_entries)

        entries.sort(key=lambda item: (item.market, item.stage, item.company_name))
        snapshot_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        captured_at = datetime.now(timezone.utc).isoformat()
        return Snapshot(
            snapshot_id=snapshot_id,
            captured_at=captured_at,
            source_updated_dates=source_updated_dates,
            entries=entries,
        )
