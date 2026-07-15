# -*- coding: utf-8 -*-
"""回答质量反馈：赞/踩写入本地 JSONL，供后续增广训练。"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from config import FEEDBACK_PATH


def append_feedback(record: dict) -> Path:
    """追加一条反馈。返回写入路径。"""
    path = Path(FEEDBACK_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    row = {
        "ts": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        **record,
    }
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return path
