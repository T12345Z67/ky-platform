# -*- coding: utf-8 -*-
"""复试 / 调剂 / 查证链接包。"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from config import LINK_PACKS_PATH
from prompts import INTERVIEW_TEMPLATE, TIAOJI_TEMPLATE


@lru_cache(maxsize=1)
def load_link_packs(path: str | None = None) -> dict:
    p = Path(path) if path else LINK_PACKS_PATH
    if not p.is_file():
        return {"verify": [], "interview": [], "tiaoji": []}
    with p.open(encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, dict) else {}


def clear_link_packs_cache() -> None:
    load_link_packs.cache_clear()


def format_pack(pack_name: str) -> str:
    packs = load_link_packs()
    items = packs.get(pack_name) or []
    if not items:
        return ""
    lines = ["**相关入口：**"]
    for it in items:
        title = it.get("title") or "链接"
        url = it.get("url") or ""
        note = it.get("note") or ""
        if url:
            lines.append(f"- [{title}]({url})" + (f"：{note}" if note else ""))
        else:
            lines.append(f"- {title}" + (f"：{note}" if note else ""))
    return "\n".join(lines)


def build_interview_reply() -> str:
    pack = format_pack("interview")
    verify = format_pack("verify")
    parts = [INTERVIEW_TEMPLATE.strip(), pack, verify]
    return "\n\n".join(p for p in parts if p)


def build_tiaoji_reply() -> str:
    pack = format_pack("tiaoji")
    verify = format_pack("verify")
    parts = [TIAOJI_TEMPLATE.strip(), pack, verify]
    return "\n\n".join(p for p in parts if p)
