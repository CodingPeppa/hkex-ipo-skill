from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from io import BytesIO
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from .config import DEFAULT_TIMEOUT, DEFAULT_USER_AGENT
from .models import ListingEntry

HK_TZ = ZoneInfo("Asia/Hong_Kong")
ENTRY_FEE_FACTOR = (
    Decimal("1")
    + Decimal("0.01")
    + Decimal("0.000027")
    + Decimal("0.0000015")
    + Decimal("0.0000565")
)


class OfferDetailsError(RuntimeError):
    """Raised when prospectus details cannot be extracted."""


@dataclass
class OfferDetails:
    company_name: str
    stock_code: str | None
    offer_start: str | None
    offer_close: str | None
    price_range: str
    board_lot: str | None
    entry_fee_hkd: str | None
    listing_date: str | None
    subscription_status: str
    prospectus_url: str
    announcement_url: str | None

    def to_dict(self) -> dict:
        return asdict(self)


def _normalize_text(text: str) -> str:
    normalized = text.replace("\u200b", " ").replace("–", "-")
    normalized = re.sub(r"\s+", " ", normalized)
    replacements = {
        "tha n": "than",
        "P rice": "Price",
        "a to r": "at or",
        "1 1:30": "11:30",
        "1 1:45": "11:45",
        "1 1:00": "11:00",
        "11: 30": "11:30",
        "11: 45": "11:45",
    }
    for old, new in replacements.items():
        normalized = normalized.replace(old, new)
    for word in (
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
        "January",
        "February",
        "March",
        "April",
        "May",
        "June",
        "July",
        "August",
        "September",
        "October",
        "November",
        "December",
    ):
        normalized = re.sub(
            rf"\b{word[0]}\s+{word[1:]}\b",
            word,
            normalized,
            flags=re.I,
        )
    return normalized


def _find_prospectus_url(entry: ListingEntry) -> str:
    for item in entry.documents:
        if item.kind == "prospectus" or item.label.lower() == "prospectus":
            return item.url
    raise OfferDetailsError(f"No prospectus URL found for {entry.company_name}")


def _find_announcement_url(entry: ListingEntry) -> str | None:
    for item in entry.documents:
        if item.kind == "new_listing_announcement" or item.label.lower() == "new listing announcement":
            return item.url
    return None


def _extract_pdf_text(url: str, *, timeout: int, user_agent: str, max_pages: int = 12) -> str:
    request = Request(url, headers={"User-Agent": user_agent})
    try:
        with urlopen(request, timeout=timeout) as response:
            payload = response.read()
    except (HTTPError, URLError, TimeoutError) as exc:
        raise OfferDetailsError(f"Failed to download prospectus: {exc}") from exc

    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise OfferDetailsError(
            "pypdf is required for `offer-details`. Install it with `python3 -m pip install pypdf`."
        ) from exc

    reader = PdfReader(BytesIO(payload))
    return "\n".join((page.extract_text() or "") for page in reader.pages[:max_pages])


def _extract_price_range(text: str) -> tuple[str | None, str | None]:
    minimum_match = re.search(
        r"currently expected to be not less than HK\$([\d.]+)",
        text,
        re.I,
    )
    maximum_match = re.search(r"Maximum Offer Price\s*:\s*HK\$([\d.]+)", text, re.I)
    if not maximum_match:
        maximum_match = re.search(
            r"Offer Price will be no more than HK\$([\d.]+)",
            text,
            re.I,
        )
    return (
        minimum_match.group(1).rstrip(".") if minimum_match else None,
        maximum_match.group(1).rstrip(".") if maximum_match else None,
    )


def _extract_offer_period(text: str) -> tuple[str | None, str | None]:
    start_match = re.search(
        r"Hong Kong Public Offering commences .*?([0-9]{1,2}:[0-9]{2}\s*[ap]\.m\.)\s*(?:on\s+)?([A-Za-z]+,\s*[A-Za-z]+\s*\d{1,2},\s*\d{4})",
        text,
        re.I,
    )
    start = " ".join(start_match.groups()) if start_match else None

    close_match = re.search(
        r"Application lists(?: of the Hong Kong Public Offering)? close.*?12:00 noon on\s+([A-Za-z]+,\s*[A-Za-z]+\s*\d{1,2},\s*\d{4})",
        text,
        re.I,
    )
    if not close_match:
        close_match = re.search(
            r"Latest time(?: to| for) .*?11:30 a\.m\. on\s+([A-Za-z]+,\s*[A-Za-z]+\s*\d{1,2},\s*\d{4})",
            text,
            re.I,
        )

    close = (
        f"11:30 a.m. / 12:00 noon on {close_match.group(1)}" if close_match else None
    )
    return start, close


def _extract_listing_date(text: str) -> str | None:
    match = re.search(
        r"Dealings in .*?commence(?: at)? .*?9:00 a\.m\.\s*(?:on\s*)?[.\s]*([A-Za-z]+,\s*[A-Za-z]+\s*\d{1,2},\s*\d{4})",
        text,
        re.I,
    )
    return match.group(1) if match else None


def _extract_board_lot_and_fee(text: str, max_price: str | None) -> tuple[str | None, str | None]:
    lot_match = re.search(
        r"minimum of\s*([\d,]+)\s*Hong Kong Offer Shares",
        text,
        re.I,
    )
    board_lot = lot_match.group(1) if lot_match else None
    if board_lot is None:
        return None, None

    fee_match = re.search(
        rf"HK\$ HK\$ HK\$ HK\$ {re.escape(board_lot)} ([\d,]+\.\d{{2}})",
        text,
        re.I,
    )
    if fee_match:
        return board_lot, fee_match.group(1)

    if max_price is None:
        return board_lot, None

    gross = Decimal(max_price) * Decimal(board_lot.replace(",", ""))
    fee = (gross * ENTRY_FEE_FACTOR).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return board_lot, f"{fee:,.2f}"


def _parse_hk_date(date_text: str) -> datetime | None:
    try:
        return datetime.strptime(date_text.strip(), "%A, %B %d, %Y").replace(
            hour=12,
            minute=0,
            second=0,
            microsecond=0,
            tzinfo=HK_TZ,
        )
    except ValueError:
        return None


def _build_subscription_status(
    *,
    now: datetime,
    offer_start: str | None,
    offer_close: str | None,
    listing_date: str | None,
) -> str:
    if offer_close is None:
        return "unknown"

    close_date = offer_close.replace("11:30 a.m. / 12:00 noon on ", "")
    close_dt = _parse_hk_date(close_date)
    if close_dt is None:
        return "unknown"

    if offer_start:
        start_parts = offer_start.split(" ", 2)
        if len(start_parts) >= 3:
            start_date = _parse_hk_date(start_parts[2])
            if start_date and now < start_date:
                return f"upcoming until {offer_close}"

    if now < close_dt:
        return f"open until {offer_close}"

    if listing_date:
        return f"closed, listing expected {listing_date}"
    return "likely closed"


def extract_offer_details_from_text(
    *,
    company_name: str,
    stock_code: str | None,
    text: str,
    prospectus_url: str,
    announcement_url: str | None,
    now: datetime | None = None,
) -> OfferDetails:
    normalized = _normalize_text(text)
    min_price, max_price = _extract_price_range(normalized)
    offer_start, offer_close = _extract_offer_period(normalized)
    listing_date = _extract_listing_date(normalized)
    board_lot, entry_fee = _extract_board_lot_and_fee(normalized, max_price=max_price)

    if max_price:
        price_range = (
            f"HK${min_price} - HK${max_price}" if min_price else f"<= HK${max_price}"
        )
    else:
        price_range = "unknown"

    return OfferDetails(
        company_name=company_name,
        stock_code=stock_code,
        offer_start=offer_start,
        offer_close=offer_close,
        price_range=price_range,
        board_lot=board_lot,
        entry_fee_hkd=f"HK${entry_fee}" if entry_fee else None,
        listing_date=listing_date,
        subscription_status=_build_subscription_status(
            now=now or datetime.now(HK_TZ),
            offer_start=offer_start,
            offer_close=offer_close,
            listing_date=listing_date,
        ),
        prospectus_url=prospectus_url,
        announcement_url=announcement_url,
    )


def extract_offer_details_from_entry(
    entry: ListingEntry,
    *,
    timeout: int = DEFAULT_TIMEOUT,
    user_agent: str = DEFAULT_USER_AGENT,
    now: datetime | None = None,
) -> OfferDetails:
    prospectus_url = _find_prospectus_url(entry)
    announcement_url = _find_announcement_url(entry)
    text = _extract_pdf_text(prospectus_url, timeout=timeout, user_agent=user_agent)
    return extract_offer_details_from_text(
        company_name=entry.company_name,
        stock_code=entry.stock_code,
        text=text,
        prospectus_url=prospectus_url,
        announcement_url=announcement_url,
        now=now,
    )


def offer_details_to_markdown(details: list[OfferDetails]) -> str:
    lines = [
        "# HKEX Subscription Watch",
        "",
        "| Stock Code | Company | Offer Period | Price Range | Board Lot / Entry Fee | Listing Date | Status | Prospectus |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for item in details:
        board_lot_and_fee = " / ".join(
            [part for part in [item.board_lot and f"{item.board_lot} shares", item.entry_fee_hkd] if part]
        ) or "unknown"
        prospectus = f"[Prospectus]({item.prospectus_url})"
        lines.append(
            "| "
            + " | ".join(
                [
                    item.stock_code or "-",
                    item.company_name,
                    " -> ".join(part for part in [item.offer_start, item.offer_close] if part) or "unknown",
                    item.price_range,
                    board_lot_and_fee,
                    item.listing_date or "unknown",
                    item.subscription_status,
                    prospectus,
                ]
            )
            + " |"
        )
    lines.append("")
    return "\n".join(lines)
