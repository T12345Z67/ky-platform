# -*- coding: utf-8 -*-
"""库内院校对比表；缺字段显式「暂无」。"""
from __future__ import annotations

import re

from school_retriever import find_programs_by_school_names, get_by_ids, load_schools


COMPARE_PATTERNS = (
    re.compile(r"对比\s*(.+?)\s*和\s*(.+)"),
    re.compile(r"(.+?)\s*和\s*(.+?)\s*对比"),
    re.compile(r"(.+?)\s*vs\s*(.+)", re.I),
    re.compile(r"(.+?)\s*VS\s*(.+)"),
)


def parse_compare_names(text: str) -> tuple[str, str] | None:
    t = (text or "").strip()
    for pat in COMPARE_PATTERNS:
        m = pat.search(t)
        if m:
            a, b = m.group(1).strip(" 《》【】\"'"), m.group(2).strip(" 《》【】\"'")
            # 去掉末尾「一下」等
            b = re.sub(r"(一下|看看|怎么样|怎么选)$", "", b).strip()
            if a and b:
                return a, b
    return None


def is_compare_request(text: str) -> bool:
    t = (text or "").strip()
    if parse_compare_names(t):
        return True
    return "对比" in t and ("和" in t or "与" in t or "vs" in t.lower())


def _score_summary(item: dict) -> str:
    hist = item.get("score_history")
    if isinstance(hist, list) and hist:
        parts = []
        for row in sorted(hist, key=lambda x: int(x.get("year") or 0), reverse=True):
            yr, tot = row.get("year"), row.get("retest_total")
            parts.append(f"{yr}:{tot if tot is not None else '暂缺'}")
        return " / ".join(parts)
    summary = item.get("retest_line")
    return str(summary) if summary else "暂无"


def _cell(item: dict | None, key: str) -> str:
    if not item:
        return "暂无"
    if key == "score_history":
        return _score_summary(item)
    val = item.get(key)
    if val is None or val == "":
        return "暂无"
    if key == "official_urls" and isinstance(val, list):
        parts = []
        for u in val:
            title = u.get("title") or "链接"
            url = u.get("url") or ""
            parts.append(f"{title}: {url}" if url else title)
        return "；".join(parts) if parts else "暂无"
    if isinstance(val, list):
        return "、".join(str(x) for x in val) if val else "暂无"
    return str(val)


def build_compare_table(items: list[dict]) -> str:
    if len(items) < 2:
        return "需要两所示范库内院校才能对比。你可以回复：对比〈校A〉和〈校B〉。"
    a, b = items[0], items[1]
    rows = [
        ("院校", "school_name"),
        ("层次", "school_tier"),
        ("地区", "region"),
        ("专业", "major_name"),
        ("学位类型", "degree_type"),
        ("科目摘要", "exam_subjects_summary"),
        ("近三年复试线", "score_history"),
        ("报录比", "admission_ratio"),
        ("跨考友好度", "cross_major_friendly"),
        ("风险备注", "risk_notes"),
        ("核对动作", "official_check"),
        ("官方入口", "official_urls"),
        ("来源/更新", None),
    ]
    lines = [
        "### 院校对比（示范库）",
        "",
        "| 维度 | A | B |",
        "|------|---|---|",
    ]
    for title, key in rows:
        if key is None:
            va = f"{_cell(a, 'source')} / {_cell(a, 'updated_at')}"
            vb = f"{_cell(b, 'source')} / {_cell(b, 'updated_at')}"
        else:
            va, vb = _cell(a, key), _cell(b, key)
        lines.append(f"| {title} | {va} | {vb} |")
    lines.append("")
    lines.append(
        "说明：标记「暂无」表示示范库未收录该精确字段，请以研招网与院校研究生院最新公布为准。"
        "本表不构成录取预测。"
    )
    return "\n".join(lines)


def resolve_compare_items(
    text: str,
    *,
    last_shortlist_ids: list[str] | None = None,
) -> list[dict]:
    names = parse_compare_names(text)
    if names:
        items = find_programs_by_school_names(list(names))
        if len(items) >= 2:
            return items[:2]
        # 尝试在短名单 id 对应条目里按校名找
        if last_shortlist_ids:
            pool = get_by_ids(last_shortlist_ids)
            picked = []
            for name in names:
                hit = next((p for p in pool if name in str(p.get("school_name", ""))), None)
                if hit:
                    picked.append(hit)
            if len(picked) >= 2:
                return picked[:2]
        return items

    # 「对比前两所」
    if last_shortlist_ids and any(k in text for k in ("前两所", "前两个", "对比一下")):
        return get_by_ids(list(last_shortlist_ids)[:2])

    return []
