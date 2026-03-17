from __future__ import annotations

import argparse
import os
from pathlib import Path

from .commands import (
    fetch_docs,
    offer_details,
    offer_report,
    offer_scan,
    offer_watch,
    report,
    scan,
    watch,
)
from .config import DEFAULT_DATA_DIR, DEFAULT_DOWNLOAD_DIR
from .notifiers.feishu import FeishuNotifier
from .notifiers.slack import SlackNotifier
from .notifiers.stdout import StdoutNotifier
from .snapshot_store import SnapshotStore
from .source_hkex_json import HKEXJsonClient
from .source_new_listing_info import NewListingInfoClient


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Monitor HKEX IPO pipeline changes.")
    parser.add_argument(
        "--data-dir",
        default=str(DEFAULT_DATA_DIR),
        help="Directory for snapshots and state.",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    scan_parser = subparsers.add_parser("scan", help="Fetch a live snapshot.")
    scan_parser.add_argument("--save", action="store_true", help="Persist the snapshot.")
    scan_parser.add_argument(
        "--max-examples", type=int, default=8, help="Max example rows per stage."
    )

    offer_scan_parser = subparsers.add_parser(
        "offer-scan", help="Fetch live new-listing announcement and prospectus data."
    )
    offer_scan_parser.add_argument(
        "--save", action="store_true", help="Persist the offering snapshot."
    )
    offer_scan_parser.add_argument(
        "--max-examples", type=int, default=8, help="Max example rows per stage."
    )

    watch_parser = subparsers.add_parser("watch", help="Compare live data to latest snapshot.")
    watch_parser.add_argument(
        "--notify",
        choices=("stdout", "feishu", "slack"),
        default="stdout",
        help="Optional notifier.",
    )
    watch_parser.add_argument(
        "--save",
        action="store_true",
        help="Always save the live snapshot even when nothing changed.",
    )
    watch_parser.add_argument(
        "--max-items", type=int, default=20, help="Max items shown per diff section."
    )
    watch_parser.add_argument(
        "--max-examples", type=int, default=8, help="Used for baseline snapshot output."
    )

    offer_watch_parser = subparsers.add_parser(
        "offer-watch",
        help="Compare live new-listing announcement and prospectus data to latest snapshot.",
    )
    offer_watch_parser.add_argument(
        "--notify",
        choices=("stdout", "feishu", "slack"),
        default="stdout",
        help="Optional notifier.",
    )
    offer_watch_parser.add_argument(
        "--save",
        action="store_true",
        help="Always save the live offering snapshot even when nothing changed.",
    )
    offer_watch_parser.add_argument(
        "--max-items", type=int, default=20, help="Max items shown per diff section."
    )
    offer_watch_parser.add_argument(
        "--max-examples", type=int, default=8, help="Used for baseline snapshot output."
    )

    report_parser = subparsers.add_parser("report", help="Render saved snapshot reports.")
    report_parser.add_argument(
        "--live",
        action="store_true",
        help="Fetch a live snapshot if no saved snapshot exists.",
    )
    report_parser.add_argument(
        "--max-items", type=int, default=20, help="Max items shown per diff section."
    )
    report_parser.add_argument(
        "--max-examples", type=int, default=8, help="Max example rows per stage."
    )

    offer_report_parser = subparsers.add_parser(
        "offer-report", help="Render saved offering-stage reports."
    )
    offer_report_parser.add_argument(
        "--live",
        action="store_true",
        help="Fetch a live offering snapshot if no saved snapshot exists.",
    )
    offer_report_parser.add_argument(
        "--max-items", type=int, default=20, help="Max items shown per diff section."
    )
    offer_report_parser.add_argument(
        "--max-examples", type=int, default=8, help="Max example rows per stage."
    )

    offer_details_parser = subparsers.add_parser(
        "offer-details",
        help="Extract subscription-related details from prospectuses in the offering snapshot.",
    )
    offer_details_parser.add_argument(
        "query",
        nargs="?",
        help="Optional stock code or company name filter.",
    )
    offer_details_parser.add_argument(
        "--limit",
        type=int,
        default=20,
        help="Max number of companies to extract.",
    )
    offer_details_parser.add_argument(
        "--json",
        action="store_true",
        help="Print JSON instead of Markdown.",
    )
    offer_details_parser.add_argument(
        "--live",
        action="store_true",
        help="Fetch a live offering snapshot if no saved snapshot exists.",
    )
    offer_details_parser.add_argument(
        "--save-snapshot",
        action="store_true",
        help="Save the live offering snapshot when --live is used.",
    )

    docs_parser = subparsers.add_parser(
        "fetch-docs", help="Download published document links for a company."
    )
    docs_parser.add_argument("query", help="Company name, source id, or stock code.")
    docs_parser.add_argument(
        "--download-dir",
        default=str(DEFAULT_DOWNLOAD_DIR),
        help="Directory for downloaded documents.",
    )
    docs_parser.add_argument("--list-only", action="store_true", help="Only print links.")
    docs_parser.add_argument(
        "--include-previous",
        action="store_true",
        help="Include previous submission links.",
    )
    docs_parser.add_argument(
        "--include-html",
        action="store_true",
        help="Include HTML multi-file links.",
    )
    docs_parser.add_argument("--limit", type=int, default=10, help="Max number of files.")
    docs_parser.add_argument(
        "--live",
        action="store_true",
        help="Fetch a fresh snapshot before matching.",
    )
    docs_parser.add_argument(
        "--save-snapshot",
        action="store_true",
        help="Save the live snapshot when --live is used.",
    )

    return parser


def build_notifier(kind: str):
    if kind == "stdout":
        return StdoutNotifier()
    if kind == "feishu":
        webhook_url = os.getenv("FEISHU_WEBHOOK_URL")
        if not webhook_url:
            raise SystemExit("FEISHU_WEBHOOK_URL is required for --notify feishu")
        return FeishuNotifier(webhook_url)
    if kind == "slack":
        webhook_url = os.getenv("SLACK_WEBHOOK_URL")
        if not webhook_url:
            raise SystemExit("SLACK_WEBHOOK_URL is required for --notify slack")
        return SlackNotifier(webhook_url)
    raise SystemExit(f"Unsupported notifier: {kind}")


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    store = SnapshotStore(base_dir=Path(args.data_dir))
    client = HKEXJsonClient()
    offering_store = SnapshotStore(base_dir=Path(args.data_dir) / "offerings")
    offering_client = NewListingInfoClient()

    if args.command == "scan":
        return scan.run(args, client=client, store=store)
    if args.command == "offer-scan":
        return offer_scan.run(args, client=offering_client, store=offering_store)
    if args.command == "watch":
        notifier = build_notifier(args.notify)
        return watch.run(args, client=client, store=store, notifier=notifier)
    if args.command == "offer-watch":
        notifier = build_notifier(args.notify)
        return offer_watch.run(
            args,
            client=offering_client,
            store=offering_store,
            notifier=notifier,
        )
    if args.command == "report":
        return report.run(args, client=client, store=store)
    if args.command == "offer-report":
        return offer_report.run(args, client=offering_client, store=offering_store)
    if args.command == "offer-details":
        return offer_details.run(args, client=offering_client, store=offering_store)
    if args.command == "fetch-docs":
        return fetch_docs.run(args, client=client, store=store)

    raise SystemExit(f"Unsupported command: {args.command}")


if __name__ == "__main__":
    raise SystemExit(main())
