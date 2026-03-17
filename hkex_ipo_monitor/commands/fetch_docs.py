from __future__ import annotations

from ..source_docs import DocumentDownloader


def run(args, *, client, store) -> int:
    snapshot = store.load_latest_snapshot()
    if snapshot is None or args.live:
        snapshot = client.fetch_snapshot()
        if args.save_snapshot:
            store.save_snapshot(snapshot)

    downloader = DocumentDownloader(download_dir=args.download_dir)
    matches = downloader.find_matches(snapshot, args.query)
    if not matches:
        print(f"No company found for query: {args.query}")
        return 1

    if len(matches) > 1:
        print("Multiple matches found. Please refine the query:")
        for entry in matches[:20]:
            suffix = f" [{entry.source_id}]" if entry.source_id else ""
            print(f"- {entry.company_name}{suffix} ({entry.market}, {entry.stage})")
        return 2

    entry = matches[0]
    links = downloader.collect_links(
        entry,
        include_previous=args.include_previous,
        include_html=args.include_html,
    )
    if args.list_only:
        print(f"# Documents for {entry.company_name}\n")
        for link in links[: args.limit]:
            print(f"- {link.label}: {link.url}")
        return 0

    downloaded, failures = downloader.download_links(
        entry,
        include_previous=args.include_previous,
        include_html=args.include_html,
        limit=args.limit,
    )
    if downloaded:
        print(f"Downloaded {len(downloaded)} files for {entry.company_name}:")
        for path in downloaded:
            print(f"- {path}")
    else:
        print(f"No files were downloaded for {entry.company_name}.")

    if failures:
        print("\nFailed links:")
        for item in failures:
            print(f"- {item}")

    return 0 if downloaded else 2
