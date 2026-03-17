from __future__ import annotations

from ..config import OFFERING_STAGE_ORDER
from ..diff_engine import compare_snapshots
from ..reporter import diff_to_markdown, snapshot_to_markdown


def run(args, *, client, store) -> int:
    latest = store.load_latest_snapshot()
    previous = store.load_previous_snapshot()

    if latest is None and args.live:
        latest = client.fetch_snapshot()

    if latest is None:
        print("No saved offering snapshot found. Run `offer-scan --save` first.")
        return 1

    parts = [
        snapshot_to_markdown(
            latest,
            max_examples=args.max_examples,
            title="HKEX New Listing Snapshot",
            stage_order=OFFERING_STAGE_ORDER,
            highlight_stages=("prospectus_published", "new_listing_announcement"),
        )
    ]
    if previous is not None:
        parts.append(
            diff_to_markdown(
                compare_snapshots(previous, latest),
                max_items=args.max_items,
                title="HKEX New Listing Watch",
            )
        )
    print("\n".join(parts).rstrip() + "\n")
    return 0
