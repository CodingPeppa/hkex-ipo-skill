from __future__ import annotations

from ..config import OFFERING_STAGE_ORDER
from ..reporter import snapshot_to_markdown


def run(args, *, client, store) -> int:
    snapshot = client.fetch_snapshot()
    if args.save:
        store.save_snapshot(snapshot)
    print(
        snapshot_to_markdown(
            snapshot,
            max_examples=args.max_examples,
            title="HKEX New Listing Snapshot",
            stage_order=OFFERING_STAGE_ORDER,
            highlight_stages=("prospectus_published", "new_listing_announcement"),
        )
    )
    return 0
