from __future__ import annotations

from ..diff_engine import compare_snapshots
from ..reporter import diff_to_markdown, snapshot_to_markdown


def run(args, *, client, store, notifier) -> int:
    previous = store.load_latest_snapshot()
    current = client.fetch_snapshot()
    diff = compare_snapshots(previous, current)

    if args.save or previous is None or diff.has_changes:
        store.save_snapshot(current)

    if previous is None:
        message = (
            "No existing snapshot found. Created a baseline snapshot.\n\n"
            + snapshot_to_markdown(current, max_examples=args.max_examples)
        )
        print(message)
        return 0

    message = diff_to_markdown(diff, max_items=args.max_items)
    print(message)
    if diff.has_changes and args.notify != "stdout":
        notifier.send(message)
    return 0
