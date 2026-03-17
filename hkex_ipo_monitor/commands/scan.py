from __future__ import annotations

from ..reporter import snapshot_to_markdown


def run(args, *, client, store) -> int:
    snapshot = client.fetch_snapshot()
    if args.save:
        store.save_snapshot(snapshot)
    print(snapshot_to_markdown(snapshot, max_examples=args.max_examples))
    return 0
