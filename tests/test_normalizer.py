from __future__ import annotations

import unittest

from hkex_ipo_monitor.config import SourceDefinition
from hkex_ipo_monitor.normalizer import normalize_entry


class NormalizerTest(unittest.TestCase):
    def test_normalizes_active_record(self) -> None:
        source = SourceDefinition("main_active_ap", "appactive_app_sehk_c.json", "mainboard", "active_ap")
        raw = {
            "id": 108311,
            "d": "16/03/2026",
            "a": "SmartMore Inc.",
            "s": "A",
            "w": "sehk/2026/108311/documents/warn26031600229_c.pdf",
            "hasPhip": False,
            "ls": [
                {
                    "d": "16/03/2026",
                    "nF": "申請版本（第一次呈交）",
                    "nS1": "全文檔案",
                    "u1": "sehk/2026/108311/documents/sehk26031600231_c.pdf",
                    "u2": "sehk/2026/108311/2026031600228_c.htm",
                }
            ],
            "ps": [],
        }

        entry = normalize_entry(raw, source, "16/03/2026")
        self.assertEqual(entry.company_name, "SmartMore Inc.")
        self.assertEqual(entry.stage, "active_ap")
        self.assertEqual(entry.latest_posting_date, "2026-03-16")
        self.assertEqual(len(entry.documents), 2)
        self.assertTrue(entry.documents[0].url.startswith("https://www1.hkexnews.hk/"))

    def test_normalizes_returned_record(self) -> None:
        source = SourceDefinition("main_returned", "appreturned_sehk_c.json", "mainboard", "returned")
        raw = {
            "a": "Example Corp",
            "s": "Sponsor Co",
            "rd": "24/11/2025",
        }

        entry = normalize_entry(raw, source, "24/12/2025")
        self.assertEqual(entry.company_name, "Example Corp")
        self.assertEqual(entry.stage, "returned")
        self.assertEqual(entry.sponsor, "Sponsor Co")
        self.assertEqual(entry.latest_posting_date, "2025-11-24")


if __name__ == "__main__":
    unittest.main()
