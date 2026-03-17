from __future__ import annotations

from dataclasses import dataclass, field

from .models import ListingEntry, Snapshot


@dataclass
class ChangeItem:
    identity_key: str
    company_name: str
    market: str
    previous_stage: str | None
    current_stage: str | None
    previous_entry: ListingEntry | None = None
    current_entry: ListingEntry | None = None
    reason: str | None = None


@dataclass
class SnapshotDiff:
    previous_snapshot_id: str | None
    current_snapshot_id: str
    added: list[ChangeItem] = field(default_factory=list)
    removed: list[ChangeItem] = field(default_factory=list)
    stage_changes: list[ChangeItem] = field(default_factory=list)
    posting_updates: list[ChangeItem] = field(default_factory=list)

    @property
    def has_changes(self) -> bool:
        return any(
            [
                self.added,
                self.removed,
                self.stage_changes,
                self.posting_updates,
            ]
        )


def _document_signature(entry: ListingEntry) -> tuple[str, ...]:
    return tuple(
        sorted(link.url for link in (entry.documents + entry.previous_submissions))
    )


def compare_snapshots(previous: Snapshot | None, current: Snapshot) -> SnapshotDiff:
    diff = SnapshotDiff(
        previous_snapshot_id=previous.snapshot_id if previous else None,
        current_snapshot_id=current.snapshot_id,
    )
    if previous is None:
        return diff

    previous_map = previous.index()
    current_map = current.index()

    for identity_key in sorted(current_map.keys() - previous_map.keys()):
        entry = current_map[identity_key]
        diff.added.append(
            ChangeItem(
                identity_key=identity_key,
                company_name=entry.company_name,
                market=entry.market,
                previous_stage=None,
                current_stage=entry.stage,
                current_entry=entry,
                reason="new_entry",
            )
        )

    for identity_key in sorted(previous_map.keys() - current_map.keys()):
        entry = previous_map[identity_key]
        diff.removed.append(
            ChangeItem(
                identity_key=identity_key,
                company_name=entry.company_name,
                market=entry.market,
                previous_stage=entry.stage,
                current_stage=None,
                previous_entry=entry,
                reason="missing_from_current_snapshot",
            )
        )

    for identity_key in sorted(previous_map.keys() & current_map.keys()):
        old_entry = previous_map[identity_key]
        new_entry = current_map[identity_key]

        if old_entry.stage != new_entry.stage:
            diff.stage_changes.append(
                ChangeItem(
                    identity_key=identity_key,
                    company_name=new_entry.company_name,
                    market=new_entry.market,
                    previous_stage=old_entry.stage,
                    current_stage=new_entry.stage,
                    previous_entry=old_entry,
                    current_entry=new_entry,
                    reason="stage_changed",
                )
            )
            continue

        if (
            old_entry.latest_posting_date != new_entry.latest_posting_date
            or _document_signature(old_entry) != _document_signature(new_entry)
            or old_entry.stock_code != new_entry.stock_code
        ):
            diff.posting_updates.append(
                ChangeItem(
                    identity_key=identity_key,
                    company_name=new_entry.company_name,
                    market=new_entry.market,
                    previous_stage=old_entry.stage,
                    current_stage=new_entry.stage,
                    previous_entry=old_entry,
                    current_entry=new_entry,
                    reason="posting_or_documents_changed",
                )
            )

    return diff
