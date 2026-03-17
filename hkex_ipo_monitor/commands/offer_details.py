from __future__ import annotations

import json

from ..offer_details import (
    OfferDetailsError,
    extract_offer_details_from_entry,
    offer_details_to_markdown,
)


def _matches(entry, query: str) -> bool:
    lowered = query.lower()
    return (
        lowered in entry.company_name.lower()
        or lowered == (entry.stock_code or "").lower()
        or lowered in entry.source_id.lower()
    )


def run(args, *, client, store) -> int:
    snapshot = store.load_latest_snapshot()
    if snapshot is None and args.live:
        snapshot = client.fetch_snapshot()
        if args.save_snapshot:
            store.save_snapshot(snapshot)

    if snapshot is None:
        print("No saved offering snapshot found. Run `offer-scan --save` first.")
        return 1

    entries = [
        entry
        for entry in snapshot.entries
        if any(doc.label.lower() == "prospectus" or doc.kind == "prospectus" for doc in entry.documents)
    ]
    if args.query:
        entries = [entry for entry in entries if _matches(entry, args.query)]
    entries = sorted(
        entries,
        key=lambda item: (item.latest_posting_date or "", item.company_name),
        reverse=True,
    )
    if args.limit:
        entries = entries[: args.limit]

    if not entries:
        print("No matching prospectus entries found.")
        return 1

    try:
        details = [extract_offer_details_from_entry(entry) for entry in entries]
    except OfferDetailsError as exc:
        print(str(exc))
        return 2

    if args.json:
        print(json.dumps([item.to_dict() for item in details], ensure_ascii=False, indent=2))
        return 0

    print(offer_details_to_markdown(details))
    return 0
