from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

BASE_JSON_URL = "https://www1.hkexnews.hk/ncms/json/eds"
BASE_DOC_URL = "https://www1.hkexnews.hk/"
MAIN_NEW_LISTING_INFO_URL = (
    "https://www2.hkexnews.hk/New-Listings/New-Listing-Information/Main-Board?sc_lang=en"
)
GEM_NEW_LISTING_INFO_URL = (
    "https://www2.hkexnews.hk/New-Listings/New-Listing-Information/GEM?sc_lang=en"
)
DEFAULT_TIMEOUT = 30
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA_DIR = Path(
    os.getenv("HKEX_IPO_MONITOR_DATA_DIR", str(PROJECT_ROOT / "data"))
)
DEFAULT_DOWNLOAD_DIR = Path(
    os.getenv("HKEX_IPO_MONITOR_DOWNLOAD_DIR", str(DEFAULT_DATA_DIR / "downloads"))
)


@dataclass(frozen=True)
class SourceDefinition:
    name: str
    file_name: str
    market: str
    stage: str

    @property
    def url(self) -> str:
        return f"{BASE_JSON_URL}/{self.file_name}"


HKEX_SOURCES = [
    SourceDefinition("main_active_ap", "appactive_app_sehk_c.json", "mainboard", "active_ap"),
    SourceDefinition(
        "main_active_phip",
        "appactive_appphip_sehk_c.json",
        "mainboard",
        "active_phip",
    ),
    SourceDefinition("main_listed", "applisted_sehk_c.json", "mainboard", "listed"),
    SourceDefinition("main_inactive", "appinactive_sehk_c.json", "mainboard", "inactive"),
    SourceDefinition("main_returned", "appreturned_sehk_c.json", "mainboard", "returned"),
    SourceDefinition("gem_active_ap", "appactive_app_gem_c.json", "gem", "active_ap"),
    SourceDefinition("gem_active_phip", "appactive_appphip_gem_c.json", "gem", "active_phip"),
    SourceDefinition("gem_listed", "applisted_gem_c.json", "gem", "listed"),
    SourceDefinition("gem_inactive", "appinactive_gem_c.json", "gem", "inactive"),
    SourceDefinition("gem_returned", "appreturned_gem_c.json", "gem", "returned"),
]

PIPELINE_STAGE_ORDER = (
    "active_ap",
    "active_phip",
    "listed",
    "inactive",
    "returned",
)

OFFERING_STAGE_ORDER = (
    "prospectus_published",
    "new_listing_announcement",
    "allotment_results_published",
)

STAGE_LABELS = {
    "active_ap": "Active AP",
    "active_phip": "Active PHIP",
    "listed": "Listed",
    "inactive": "Inactive",
    "returned": "Returned",
    "new_listing_announcement": "New Listing Announcement",
    "prospectus_published": "Prospectus Published",
    "allotment_results_published": "Allotment Results Published",
}

MARKET_LABELS = {
    "mainboard": "Main Board",
    "gem": "GEM",
}
