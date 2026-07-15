# -*- coding: utf-8 -*-
"""会话级轻量埋点 → data/events.jsonl。"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from config import EVENTS_PATH


def append_event(event: str, **payload) -> Path:
    path = Path(EVENTS_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    row = {
        "ts": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "event": event,
        **payload,
    }
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return path
