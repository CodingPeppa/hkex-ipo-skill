from __future__ import annotations

from collections import defaultdict
from typing import Iterable

from .config import MARKET_LABELS, PIPELINE_STAGE_ORDER, STAGE_LABELS
from .diff_engine import SnapshotDiff
from .models import ListingEntry, Snapshot


def _entry_line(entry: ListingEntry) -> str:
    extras: list[str] = []
    if entry.latest_posting_date:
        extras.append(entry.latest_posting_date)
    if entry.stock_code:
        extras.append(f"stock code {entry.stock_code}")
    return f"- {entry.company_name}" + (f" ({', '.join(extras)})" if extras else "")


def _resolve_stage_order(
    stages: Iterable[str],
    preferred_order: Iterable[str] | None,
) -> list[str]:
    stage_set = set(stages)
    ordered: list[str] = []

    for stage in preferred_order or PIPELINE_STAGE_ORDER:
        if stage in stage_set and stage not in ordered:
            ordered.append(stage)

    for stage in sorted(stage_set, key=lambda item: STAGE_LABELS.get(item, item)):
        if stage not in ordered:
            ordered.append(stage)

    return ordered


def snapshot_to_markdown(
    snapshot: Snapshot,
    max_examples: int = 8,
    *,
    title: str = "HKEX IPO Snapshot",
    stage_order: Iterable[str] | None = None,
    highlight_stages: Iterable[str] | None = None,
) -> str:
    grouped: dict[str, dict[str, list[ListingEntry]]] = defaultdict(lambda: defaultdict(list))
    for entry in snapshot.entries:
        grouped[entry.market][entry.stage].append(entry)

    lines = [
        f"# {title}",
        "",
        f"Snapshot ID: `{snapshot.snapshot_id}`",
        f"Captured At: `{snapshot.captured_at}`",
        "",
    ]

    for market in ("mainboard", "gem"):
        if market not in grouped:
            continue
        lines.append(f"## {MARKET_LABELS.get(market, market)}")
        lines.append("")
        ordered_stages = _resolve_stage_order(grouped[market].keys(), stage_order)
        for stage in ordered_stages:
            entries = grouped[market].get(stage, [])
            lines.append(f"- {STAGE_LABELS.get(stage, stage)}: {len(entries)}")
        lines.append("")

        preferred_highlights = [
            stage for stage in (highlight_stages or ordered_stages[:2]) if stage in grouped[market]
        ]
        for stage in preferred_highlights:
            entries = grouped[market].get(stage, [])
            if not entries:
                continue
            lines.append(f"### Recent {STAGE_LABELS.get(stage, stage)}")
            lines.append("")
            sorted_entries = sorted(
                entries,
                key=lambda item: (item.latest_posting_date or "", item.company_name),
                reverse=True,
            )
            for entry in sorted_entries[:max_examples]:
                lines.append(_entry_line(entry))
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def diff_to_markdown(
    diff: SnapshotDiff,
    max_items: int = 20,
    *,
    title: str = "HKEX IPO Watch",
) -> str:
    lines = [
        f"# {title}",
        "",
        f"Current Snapshot: `{diff.current_snapshot_id}`",
    ]
    if diff.previous_snapshot_id:
        lines.append(f"Previous Snapshot: `{diff.previous_snapshot_id}`")
    lines.append("")

    if not diff.has_changes:
        lines.append("No company-level changes detected.")
        lines.append("")
        return "\n".join(lines)

    def append_section(title: str, items: list, render) -> None:
        if not items:
            return
        lines.append(f"## {title}")
        lines.append("")
        for item in items[:max_items]:
            lines.append(render(item))
        if len(items) > max_items:
            lines.append(f"- ... and {len(items) - max_items} more")
        lines.append("")

    append_section(
        "New Entries",
        diff.added,
        lambda item: (
            f"- {item.company_name} ({MARKET_LABELS.get(item.market, item.market)}): "
            f"{STAGE_LABELS.get(item.current_stage or '', item.current_stage or '')}"
        ),
    )
    append_section(
        "Stage Changes",
        diff.stage_changes,
        lambda item: (
            f"- {item.company_name} ({MARKET_LABELS.get(item.market, item.market)}): "
            f"{STAGE_LABELS.get(item.previous_stage or '', item.previous_stage or '')} -> "
            f"{STAGE_LABELS.get(item.current_stage or '', item.current_stage or '')}"
        ),
    )
    append_section(
        "Posting Updates",
        diff.posting_updates,
        lambda item: (
            f"- {item.company_name} ({MARKET_LABELS.get(item.market, item.market)}): "
            f"{item.previous_entry.latest_posting_date or 'n/a'} -> "
            f"{item.current_entry.latest_posting_date or 'n/a'}"
        ),
    )
    append_section(
        "Removed Entries",
        diff.removed,
        lambda item: (
            f"- {item.company_name} ({MARKET_LABELS.get(item.market, item.market)}): "
            f"was {STAGE_LABELS.get(item.previous_stage or '', item.previous_stage or '')}"
        ),
    )
    return "\n".join(lines).rstrip() + "\n"
