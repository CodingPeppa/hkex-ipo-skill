from __future__ import annotations

import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch

from hkex_ipo_monitor.commands import offer_details as offer_details_command
from hkex_ipo_monitor.models import DocumentLink, ListingEntry, Snapshot
from hkex_ipo_monitor.offer_details import OfferDetails, OfferDetailsError


def make_entry(company_name: str, source_id: str, posting_date: str) -> ListingEntry:
    return ListingEntry(
        identity_key=f"mainboard:{source_id}",
        source_id=source_id,
        company_name=company_name,
        market="mainboard",
        stage="prospectus_published",
        latest_posting_date=posting_date,
        stock_code=source_id,
        documents=[
            DocumentLink(
                label="Prospectus",
                url=f"https://example.com/{source_id}.pdf",
                kind="prospectus",
            )
        ],
    )


class FakeStore:
    def __init__(self, snapshot: Snapshot) -> None:
        self.snapshot = snapshot

    def load_latest_snapshot(self) -> Snapshot:
        return self.snapshot


class OfferDetailsCommandTests(unittest.TestCase):
    def test_continues_when_one_entry_fails(self) -> None:
        snapshot = Snapshot(
            snapshot_id="curr",
            captured_at="2026-03-17T00:00:00+00:00",
            source_updated_dates={},
            entries=[
                make_entry("Healthy Co.", "2729", "2026-03-16"),
                make_entry("Broken Co.", "2632", "2026-03-15"),
            ],
        )
        args = SimpleNamespace(
            query=None,
            limit=20,
            json=False,
            live=False,
            save_snapshot=False,
        )

        def fake_extract(entry: ListingEntry) -> OfferDetails:
            if entry.company_name == "Broken Co.":
                raise OfferDetailsError("bad pdf")
            return OfferDetails(
                company_name=entry.company_name,
                stock_code=entry.stock_code,
                offer_start="9:00 a.m. Monday, March 16, 2026",
                offer_close="11:30 a.m. / 12:00 noon on Thursday, March 19, 2026",
                price_range="HK$16.40 - HK$20.40",
                board_lot="200",
                entry_fee_hkd="HK$4,121.15",
                listing_date="Tuesday, March 24, 2026",
                subscription_status="open until Thursday, March 19, 2026",
                prospectus_url=f"https://example.com/{entry.stock_code}.pdf",
                announcement_url=None,
            )

        stdout = io.StringIO()
        stderr = io.StringIO()
        with patch.object(
            offer_details_command,
            "extract_offer_details_from_entry",
            side_effect=fake_extract,
        ), patch.object(
            offer_details_command,
            "offer_details_to_markdown",
            return_value="REPORT",
        ) as render_markdown, redirect_stdout(stdout), redirect_stderr(stderr):
            exit_code = offer_details_command.run(
                args,
                client=None,
                store=FakeStore(snapshot),
            )

        self.assertEqual(exit_code, 2)
        self.assertEqual(stdout.getvalue(), "REPORT\n")
        self.assertIn("Broken Co.: bad pdf", stderr.getvalue())
        self.assertEqual(len(render_markdown.call_args.args[0]), 1)


if __name__ == "__main__":
    unittest.main()
