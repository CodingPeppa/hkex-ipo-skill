from __future__ import annotations

import json
from pathlib import Path

from .config import DEFAULT_DATA_DIR
from .models import Snapshot


class SnapshotStore:
    def __init__(self, base_dir: Path | str | None = None) -> None:
        self.base_dir = Path(base_dir or DEFAULT_DATA_DIR)
        self.snapshots_dir = self.base_dir / "snapshots"
        self.state_file = self.base_dir / "state.json"
        self.snapshots_dir.mkdir(parents=True, exist_ok=True)

    def save_snapshot(self, snapshot: Snapshot) -> Path:
        path = self.snapshots_dir / f"{snapshot.snapshot_id}.json"
        path.write_text(
            json.dumps(snapshot.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        state = self._load_state()
        history = [item for item in state.get("history", []) if item != snapshot.snapshot_id]
        history.append(snapshot.snapshot_id)
        state["latest_snapshot_id"] = snapshot.snapshot_id
        state["history"] = history
        self.state_file.write_text(
            json.dumps(state, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return path

    def load_snapshot(self, snapshot_id: str) -> Snapshot | None:
        path = self.snapshots_dir / f"{snapshot_id}.json"
        if not path.exists():
            return None
        return Snapshot.from_dict(json.loads(path.read_text(encoding="utf-8")))

    def load_latest_snapshot(self) -> Snapshot | None:
        state = self._load_state()
        latest_snapshot_id = state.get("latest_snapshot_id")
        if latest_snapshot_id:
            return self.load_snapshot(latest_snapshot_id)

        ids = self.list_snapshot_ids(limit=1)
        if not ids:
            return None
        return self.load_snapshot(ids[-1])

    def load_previous_snapshot(self) -> Snapshot | None:
        ids = self.list_snapshot_ids(limit=2)
        if len(ids) < 2:
            return None
        return self.load_snapshot(ids[-2])

    def list_snapshot_ids(self, limit: int | None = None) -> list[str]:
        ids = sorted(path.stem for path in self.snapshots_dir.glob("*.json"))
        if limit is None:
            return ids
        return ids[-limit:]

    def _load_state(self) -> dict:
        if not self.state_file.exists():
            return {"history": []}
        return json.loads(self.state_file.read_text(encoding="utf-8"))
