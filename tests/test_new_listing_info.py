from __future__ import annotations

import unittest

from hkex_ipo_monitor.source_new_listing_info import parse_new_listing_info_page


SAMPLE_HTML = """
<div class="last-updated">Updated: 16 Mar 2026</div>
<p>NEW LISTINGS - ANNOUNCEMENTS, PROSPECTUSES &amp; ALLOTMENT RESULTS</p>
<table>
  <tbody>
    <tr>
      <td>2632</td>
      <td>Jiangsu New Vision Automotive Electronics Co., Ltd.<br /></td>
      <td><a href="https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0316/2026031600003.pdf">Download</a></td>
      <td><a href="https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0316/2026031600011.pdf">Download</a></td>
      <td>&nbsp;</td>
    </tr>
    <tr>
      <td>2999</td>
      <td>Example Allotment Limited</td>
      <td><a href="https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0315/2026031500001.pdf">Download</a></td>
      <td><a href="https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0315/2026031500002.pdf">Download</a></td>
      <td><a href="https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0319/2026031900003.pdf">Download</a></td>
    </tr>
    <tr>
      <td>1888</td>
      <td>Announcement Only Inc.</td>
      <td><a href="https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0314/2026031400001.pdf">Download</a></td>
      <td>&nbsp;</td>
      <td>&nbsp;</td>
    </tr>
  </tbody>
</table>
"""


class NewListingInfoTests(unittest.TestCase):
    def test_parses_new_listing_info_page(self) -> None:
        updated_date, entries = parse_new_listing_info_page(
            SAMPLE_HTML,
            market="mainboard",
            source_url="https://example.com/main",
            source_name="main_new_listing_information",
        )

        self.assertEqual(updated_date, "16 Mar 2026")
        self.assertEqual(len(entries), 3)

        by_code = {entry.stock_code: entry for entry in entries}
        self.assertEqual(by_code["2632"].stage, "prospectus_published")
        self.assertEqual(by_code["2632"].latest_posting_date, "2026-03-16")
        self.assertEqual(by_code["2999"].stage, "allotment_results_published")
        self.assertEqual(by_code["2999"].latest_posting_date, "2026-03-19")
        self.assertEqual(by_code["1888"].stage, "new_listing_announcement")
        self.assertEqual(by_code["1888"].latest_posting_date, "2026-03-14")


if __name__ == "__main__":
    unittest.main()
