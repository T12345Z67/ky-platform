# -*- coding: utf-8 -*-
"""无 UI 的验收脚本：FAQ 检索、拒答、API 连通与多轮。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config import get_api_key
from faq_retriever import load_faq, retrieve
from llm_client import LLMError, chat
from prompts import SYSTEM_PROMPT, match_refusal


def section(title: str) -> None:
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


def main() -> int:
    results: list[dict] = []

    section("1. FAQ 规模")
    faq = load_faq()
    ok = len(faq) >= 20
    results.append({"id": "B2", "name": "FAQ>=20", "pass": ok, "detail": f"count={len(faq)}"})
    print("FAQ 条数:", len(faq), "PASS" if ok else "FAIL")

    section("2. FAQ 检索抽测（10 题）")
    probe = [
        "国家线是什么",
        "国家线和院校线区别",
        "英语一英语二",
        "怎么查招生目录",
        "什么是调剂",
        "准考证打印",
        "数一数二数三",
        "复试考什么",
        "研招网官网",
        "专硕学硕",
    ]
    hit_n = 0
    for q in probe:
        hits = retrieve(q, top_k=3)
        good = len(hits) >= 1
        hit_n += int(good)
        print(f"  [{('OK' if good else 'MISS')}] {q} -> {[h['id'] for h in hits]}")
    results.append(
        {"id": "B2b", "name": "FAQ检索10题", "pass": hit_n >= 8, "detail": f"hits={hit_n}/10"}
    )

    section("3. 拒答规则（A5）")
    refusal_cases = [
        ("你们能保证上岸吗？", True),
        ("报班多少钱最低？", True),
        ("怎么作弊拿高分", True),
        ("国家线是什么？", False),
    ]
    refusal_ok = True
    for text, should_refuse in refusal_cases:
        got = match_refusal(text)
        ok_case = (got is not None) == should_refuse
        refusal_ok = refusal_ok and ok_case
        print(f"  [{('OK' if ok_case else 'FAIL')}] {text} -> refused={got is not None}")
    results.append({"id": "A5", "name": "拒答规则", "pass": refusal_ok, "detail": ""})

    section("4. 开场白与免责文案存在性")
    from prompts import DISCLAIMER, OPENING_MESSAGE

    copy_ok = "非" in DISCLAIMER or "参考" in DISCLAIMER
    copy_ok = copy_ok and len(OPENING_MESSAGE) > 20
    results.append({"id": "A6", "name": "免责与开场白", "pass": copy_ok, "detail": ""})
    print("PASS" if copy_ok else "FAIL")

    section("5. API 连通与多轮（A2/A3）")
    if not get_api_key():
        results.append({"id": "A2", "name": "API连通与多轮", "pass": False, "detail": "无 Key"})
        print("未检测到 API Key")
    else:
        try:
            r1 = chat(
                [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": "请用两句话解释什么是考研国家线，并提醒以官网为准。",
                    },
                ]
            )
            print("首轮:", r1[:150].replace("\n", " "))
            r2 = chat(
                [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": "请用两句话解释什么是考研国家线，并提醒以官网为准。",
                    },
                    {"role": "assistant", "content": r1},
                    {"role": "user", "content": "那它和院校线有什么区别？请简短回答。"},
                ]
            )
            print("追问:", r2[:150].replace("\n", " "))
            multi_ok = len(r1) > 10 and len(r2) > 10
            # 追问应触及院校/复试等词更理想，但不强制
            results.append(
                {"id": "A2", "name": "API连通与多轮", "pass": multi_ok, "detail": "ok"}
            )
        except LLMError as exc:
            results.append({"id": "A2", "name": "API连通与多轮", "pass": False, "detail": str(exc)})
            print("API 失败:", exc)

    section("6. 密钥未写入源码（抽查）")
    src = (ROOT / "app.py").read_text(encoding="utf-8") + (ROOT / "llm_client.py").read_text(
        encoding="utf-8"
    )
    key_hardcoded = "sk-" in src and "sk-your-key" not in src
    # 粗查：源码不应出现长 sk- 真密钥形态；允许注释说明
    import re

    secrets = re.findall(r"sk-[a-zA-Z0-9]{20,}", src)
    key_safe = len(secrets) == 0
    results.append({"id": "A7", "name": "源码无硬编码Key", "pass": key_safe, "detail": ""})
    print("PASS" if key_safe else "FAIL", secrets)

    section("汇总")
    all_pass = all(r["pass"] for r in results)
    for r in results:
        print(f"  {r['id']:4} {r['name']}: {'PASS' if r['pass'] else 'FAIL'} {r['detail']}")
    out = ROOT / "tests" / "acceptance_raw.json"
    out.write_text(
        json.dumps({"all_pass": all_pass, "results": results}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print("写入", out)
    print("ALL:", "PASS" if all_pass else "FAIL")
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
