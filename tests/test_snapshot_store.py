from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from hkex_ipo_monitor.models import ListingEntry, Snapshot
from hkex_ipo_monitor.snapshot_store import SnapshotStore


class SnapshotStoreTest(unittest.TestCase):
    def test_round_trip_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            store = SnapshotStore(base_dir=Path(tmp_dir))
            snapshot = Snapshot(
                snapshot_id="20260317T010101Z",
                captured_at="2026-03-17T01:01:01+00:00",
                source_updated_dates={"main_active_ap": "2026-03-16"},
                entries=[
                    ListingEntry(
                        identity_key="mainboard:testco",
                        source_id="123",
                        company_name="Test Co",
                        market="mainboard",
                        stage="active_ap",
                        latest_posting_date="2026-03-16",
                    )
                ],
            )

            store.save_snapshot(snapshot)
            loaded = store.load_latest_snapshot()

            self.assertIsNotNone(loaded)
            self.assertEqual(loaded.snapshot_id, snapshot.snapshot_id)
            self.assertEqual(len(loaded.entries), 1)
            self.assertEqual(loaded.entries[0].company_name, "Test Co")


if __name__ == "__main__":
    unittest.main()
