from __future__ import annotations

import unittest

from hkex_ipo_monitor.diff_engine import compare_snapshots
from hkex_ipo_monitor.models import ListingEntry, Snapshot


def make_entry(
    company_name: str,
    stage: str,
    posting_date: str,
    *,
    source_id: str | None = None,
) -> ListingEntry:
    return ListingEntry(
        identity_key=f"mainboard:{company_name}",
        source_id=source_id or company_name,
        company_name=company_name,
        market="mainboard",
        stage=stage,
        latest_posting_date=posting_date,
    )


class DiffEngineTest(unittest.TestCase):
    def test_detects_new_entries_stage_changes_and_updates(self) -> None:
        previous = Snapshot(
            snapshot_id="prev",
            captured_at="2026-03-16T00:00:00+00:00",
            source_updated_dates={},
            entries=[
                make_entry("Alpha", "active_ap", "2026-03-10"),
                make_entry("Beta", "active_ap", "2026-03-09"),
            ],
        )
        current = Snapshot(
            snapshot_id="curr",
            captured_at="2026-03-17T00:00:00+00:00",
            source_updated_dates={},
            entries=[
                make_entry("Alpha", "active_phip", "2026-03-15"),
                make_entry("Gamma", "active_ap", "2026-03-16"),
            ],
        )

        diff = compare_snapshots(previous, current)

        self.assertEqual(len(diff.added), 1)
        self.assertEqual(diff.added[0].company_name, "Gamma")
        self.assertEqual(len(diff.removed), 1)
        self.assertEqual(diff.removed[0].company_name, "Beta")
        self.assertEqual(len(diff.stage_changes), 1)
        self.assertEqual(diff.stage_changes[0].company_name, "Alpha")
        self.assertEqual(diff.stage_changes[0].previous_stage, "active_ap")
        self.assertEqual(diff.stage_changes[0].current_stage, "active_phip")

    def test_uses_source_id_when_same_company_has_multiple_filings(self) -> None:
        previous = Snapshot(
            snapshot_id="prev",
            captured_at="2026-03-16T00:00:00+00:00",
            source_updated_dates={},
            entries=[
                make_entry(
                    "Henan United Information Technology Co., Ltd.",
                    "active_ap",
                    "2026-03-10",
                    source_id="107867",
                ),
                make_entry(
                    "Henan United Information Technology Co., Ltd.",
                    "inactive",
                    "2025-04-25",
                    source_id="107313",
                ),
            ],
        )
        current = Snapshot(
            snapshot_id="curr",
            captured_at="2026-03-17T00:00:00+00:00",
            source_updated_dates={},
            entries=[
                make_entry(
                    "Henan United Information Technology Co., Ltd.",
                    "active_phip",
                    "2026-03-15",
                    source_id="107867",
                ),
                make_entry(
                    "Henan United Information Technology Co., Ltd.",
                    "inactive",
                    "2025-04-25",
                    source_id="107313",
                ),
            ],
        )

        diff = compare_snapshots(previous, current)

        self.assertFalse(diff.added)
        self.assertFalse(diff.removed)
        self.assertEqual(len(diff.stage_changes), 1)
        self.assertEqual(diff.stage_changes[0].previous_entry.source_id, "107867")
        self.assertEqual(diff.stage_changes[0].current_entry.source_id, "107867")
        self.assertEqual(diff.stage_changes[0].previous_stage, "active_ap")
        self.assertEqual(diff.stage_changes[0].current_stage, "active_phip")


if __name__ == "__main__":
    unittest.main()
