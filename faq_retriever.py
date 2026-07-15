# -*- coding: utf-8 -*-
"""FAQ 加载与关键词检索（平台版：默认仅政策）。"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from config import FAQ_PATH


def _tokenize(text: str) -> set[str]:
    text = text.lower()
    tokens: set[str] = set()
    tokens.update(re.findall(r"[a-z0-9]{2,}", text))
    for chunk in re.findall(r"[\u4e00-\u9fff]+", text):
        if len(chunk) <= 3:
            tokens.add(chunk)
        for n in (2, 3):
            for i in range(0, len(chunk) - n + 1):
                tokens.add(chunk[i : i + n])
    return tokens


def _is_biz_item(item: dict) -> bool:
    if str(item.get("domain", "")).lower() == "biz":
        return True
    scene = str(item.get("scene", ""))
    return scene.startswith("B")


@lru_cache(maxsize=1)
def load_faq(path: str | None = None) -> list[dict]:
    from config import ENABLE_BIZ_INTENT
    faq_path = Path(path) if path else FAQ_PATH
    with faq_path.open(encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("FAQ 文件格式应为列表")
    if not ENABLE_BIZ_INTENT:
        # 平台版默认剔除业务 B*
        return [x for x in data if not _is_biz_item(x)]
    return data


def clear_faq_cache() -> None:
    load_faq.cache_clear()


def retrieve(
    query: str,
    top_k: int = 3,
    path: str | None = None,
    intent: str | None = None,
    *,
    domain: str | None = None,
) -> list[dict]:
    """domain=biz 时平台版返回空；policy/None 检索政策 FAQ。"""
    from config import ENABLE_BIZ_INTENT
    del intent  # 业务意图加权已下线
    if domain == "biz" and not ENABLE_BIZ_INTENT:
        return []

    faq = load_faq(path)
    if ENABLE_BIZ_INTENT:
        if domain == "biz":
            faq = [x for x in faq if _is_biz_item(x)]
        elif domain == "policy":
            faq = [x for x in faq if not _is_biz_item(x)]

    q_tokens = _tokenize(query)
    q_norm = re.sub(r"\s+", "", query.lower())
    if not q_tokens and not q_norm:
        return []

    scored: list[tuple[float, dict]] = []
    for item in faq:
        question = str(item.get("question", ""))
        aliases = " ".join(item.get("aliases") or [])
        answer = str(item.get("answer", ""))
        blob = f"{question} {aliases} {answer}"
        tokens = _tokenize(blob)
        overlap = float(len(q_tokens & tokens))
        qa = re.sub(r"\s+", "", (question + aliases).lower())
        if q_norm and q_norm in qa:
            overlap += 5
        else:
            for t in q_tokens:
                if len(t) >= 2 and t in qa:
                    overlap += 0.8
        if overlap > 0:
            scored.append((overlap, item))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [item for _, item in scored[:top_k]]


def format_faq_context(hits: list[dict]) -> str:
    if not hits:
        return ""
    blocks = []
    for h in hits:
        blocks.append(
            f"- id={h.get('id')} | 问：{h.get('question')}\n"
            f"  答：{h.get('answer')}\n"
            f"  来源：{h.get('source', '')}"
        )
    return "【FAQ 参考】\n" + "\n".join(blocks)
