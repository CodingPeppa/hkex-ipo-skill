from __future__ import annotations

import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

from hkex_ipo_monitor.offer_details import extract_offer_details_from_text


SAMPLE_TEXT = """
GLOBAL OFFERING
Maximum Offer Price : HK$20.40 per H Share, plus brokerage of 1.0%
The Offer Price is expected to be fixed by agreement between the Sponsor-Overall Coordinators and us.
The Offer Price will be no more than HK$20.40 and is currently expected to be not less than HK$16.40.
Hong Kong Public Offering commences 9:00 a.m. on Monday, March 16, 2026
Latest time to complete electronic applications under White Form eIPO service at 11:30 a.m. on Thursday, March 19, 2026
Application lists of the Hong Kong Public Offering close 12:00 noon on Thursday, March 19, 2026
Dealings in H Shares on the Stock Exchange expected to commence at 9:00 a.m. on Tuesday, March 24, 2026
minimum of 200 Hong Kong Offer Shares and in multiples of that number of Hong Kong Offer Shares
HK$ HK$ HK$ HK$ 200 4,121.15 400 8,242.29
"""


class OfferDetailsTests(unittest.TestCase):
    def test_extracts_subscription_fields(self) -> None:
        details = extract_offer_details_from_text(
            company_name="Example Co.",
            stock_code="2729",
            text=SAMPLE_TEXT,
            prospectus_url="https://example.com/prospectus.pdf",
            announcement_url="https://example.com/announcement.pdf",
            now=datetime(2026, 3, 17, 9, 0, tzinfo=ZoneInfo("Asia/Hong_Kong")),
        )

        self.assertEqual(details.price_range, "HK$16.40 - HK$20.40")
        self.assertEqual(details.board_lot, "200")
        self.assertEqual(details.entry_fee_hkd, "HK$4,121.15")
        self.assertEqual(details.listing_date, "Tuesday, March 24, 2026")
        self.assertIn("Thursday, March 19, 2026", details.offer_close or "")
        self.assertIn("open until", details.subscription_status)

    def test_handles_split_weekday_and_missing_on(self) -> None:
        noisy_text = """
        Hong Kong Public Offering commences ............ .9:00 a.m. Monday, March 16, 2026
        Latest time for completing electronic applications under the HK eIPO White Form service through 11:30 a.m. on Thursday, March 19, 2026
        Application lists of the Hong Kong Public Offering close 12:00 noon on Thursday, March 19, 2026
        Dealings in H Shares on the Stock Exchange expected to commence at 9:00 a.m. on ...............................T uesday, March 24, 2026
        Offer Price will be no more than HK$48.00 per Offer Share and is currently expected to be not less than HK$42.00
        minimum of 50 Hong Kong Offer Shares
        HK$ HK$ HK$ HK$ 50 2,424.20
        """
        details = extract_offer_details_from_text(
            company_name="Noisy Example",
            stock_code="2632",
            text=noisy_text,
            prospectus_url="https://example.com/prospectus.pdf",
            announcement_url=None,
            now=datetime(2026, 3, 17, 9, 0, tzinfo=ZoneInfo("Asia/Hong_Kong")),
        )

        self.assertEqual(details.offer_start, "9:00 a.m. Monday, March 16, 2026")
        self.assertEqual(details.listing_date, "Tuesday, March 24, 2026")


if __name__ == "__main__":
    unittest.main()
