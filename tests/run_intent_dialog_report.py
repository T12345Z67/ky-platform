# -*- coding: utf-8 -*-
"""
每类意图抽 2 条，模拟对话框流水线自动联调，并生成逐条详细报告。

用法（在 chatbot/ 目录）：
  python tests/run_intent_dialog_report.py
  python tests/run_intent_dialog_report.py --per-class 2 --seed 42 --no-llm
"""
from __future__ import annotations

import argparse
import random
import sys
import time
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import get_api_key  # noqa: E402
from domain_router import EXAM_FEE_USER_HINT, route_query  # noqa: E402
from faq_retriever import format_faq_context, retrieve  # noqa: E402
from intent_classifier import IntentModelError, clear_model_cache, predict_intent  # noqa: E402
from llm_client import LLMError, chat  # noqa: E402
from prompts import (  # noqa: E402
    SYSTEM_PROMPT,
    build_domain_instruction,
    build_intent_instruction,
    match_refusal,
)

DATA_CANDIDATES = [
    ROOT.parent / "数据" / "consulting_records_test.csv",
    ROOT.parent / "数据" / "consulting_records_train.csv",
]
INTENTS = ("报名", "课程", "费用", "退费", "学习", "售后", "其他")
REPORT_DIR = ROOT / "tests" / "reports"


def _read_csv(path: Path) -> pd.DataFrame:
    last_err: Exception | None = None
    for enc in ("utf-8-sig", "utf-8", "gbk"):
        try:
            return pd.read_csv(path, encoding=enc)
        except Exception as exc:  # noqa: BLE001
            last_err = exc
    raise RuntimeError(f"无法读取 {path}: {last_err}")


def sample_cases(df: pd.DataFrame, per_class: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    cases: list[dict] = []
    for intent in INTENTS:
        subset = df[df["intent"].astype(str).str.strip() == intent]
        if subset.empty:
            continue
        idxs = list(subset.index)
        rng.shuffle(idxs)
        pick = idxs[:per_class]
        for n, i in enumerate(pick, start=1):
            row = subset.loc[i]
            cases.append(
                {
                    "case_id": f"{intent}-{n:02d}",
                    "gold_intent": intent,
                    "question": str(row["question"]).strip(),
                    "channel": str(row.get("channel", "")),
                    "hour": row.get("hour", ""),
                    "resolved": row.get("resolved", ""),
                }
            )
    return cases


def build_api_messages(
    user_text: str,
    hits: list[dict],
    *,
    intent: str | None = None,
    domain: str | None = None,
    fee_type: str | None = None,
) -> list[dict]:
    faq_block = format_faq_context(hits)
    system_content = (
        SYSTEM_PROMPT
        + build_domain_instruction(domain, fee_type)
        + build_intent_instruction(intent)
    )
    user_payload = user_text if not faq_block else f"{user_text}\n\n{faq_block}"
    return [
        {"role": "system", "content": system_content},
        {"role": "user", "content": user_payload},
    ]


def run_one(question: str, *, call_llm: bool) -> dict:
    """复刻 app.handle_user_message 主路径（无 Streamlit 会话）。"""
    t0 = time.perf_counter()
    result: dict = {
        "question": question,
        "refusal": False,
        "action": None,
        "domain": None,
        "fee_type": None,
        "route_label": None,
        "route_reply": None,
        "pred_intent": None,
        "intent_ok": None,
        "faq_ids": [],
        "faq_titles": [],
        "called_llm": False,
        "reply": "",
        "error": None,
        "elapsed_ms": 0,
        "path": "",
    }

    try:
        refusal = match_refusal(question)
        if refusal:
            result.update(
                {
                    "refusal": True,
                    "action": "refusal",
                    "path": "硬安全拒答",
                    "reply": refusal,
                }
            )
            return result

        decision = route_query(question, pending_clarification=False)
        result["action"] = decision.action
        result["domain"] = decision.domain
        result["fee_type"] = decision.fee_type
        result["route_label"] = decision.label
        result["route_reply"] = decision.reply

        if decision.action == "clarify":
            result.update(path="费用澄清", reply=decision.reply or "")
            return result

        if decision.action == "course_fee":
            result.update(path="班费转人工", reply=decision.reply or "")
            return result

        if decision.action == "exam_fee":
            query_for_faq = f"{question} 研招网 报名费 网报公告"
            hits = retrieve(query_for_faq, top_k=3, intent=None)
            result["faq_ids"] = [h.get("id", "") for h in hits if h.get("id")]
            result["faq_titles"] = [h.get("question", "") for h in hits]
            result["path"] = "研招报名费 → FAQ+LLM"
            if call_llm:
                msgs = build_api_messages(
                    f"{question}\n\n（系统提示：{EXAM_FEE_USER_HINT}）",
                    hits,
                    domain="policy",
                    fee_type="exam_fee",
                )
                result["called_llm"] = True
                result["reply"] = chat(msgs)
            else:
                result["reply"] = "（跳过 LLM，仅测路由/检索）"
            return result

        if decision.action == "policy":
            hits = retrieve(question, top_k=3, intent=None)
            result["faq_ids"] = [h.get("id", "") for h in hits if h.get("id")]
            result["faq_titles"] = [h.get("question", "") for h in hits]
            result["path"] = "政策域 → FAQ+LLM"
            if call_llm:
                msgs = build_api_messages(question, hits, domain="policy")
                result["called_llm"] = True
                result["reply"] = chat(msgs)
            else:
                result["reply"] = "（跳过 LLM，仅测路由/检索）"
            return result

        # biz
        try:
            intent = predict_intent(question)
        except IntentModelError as exc:
            result["error"] = f"意图模型不可用：{exc}"
            result["path"] = "业务域 · 意图失败"
            result["reply"] = result["error"]
            return result

        result["pred_intent"] = intent
        hits = retrieve(question, top_k=3, intent=intent)
        result["faq_ids"] = [h.get("id", "") for h in hits if h.get("id")]
        result["faq_titles"] = [h.get("question", "") for h in hits]
        result["path"] = f"业务域 → 意图={intent} → FAQ+LLM"
        if call_llm:
            msgs = build_api_messages(question, hits, intent=intent, domain="biz")
            result["called_llm"] = True
            result["reply"] = chat(msgs)
        else:
            result["reply"] = "（跳过 LLM，仅测路由/检索）"
        return result
    except LLMError as exc:
        result["error"] = str(exc)
        result["reply"] = f"LLM 调用失败：{exc}"
        return result
    except Exception as exc:  # noqa: BLE001
        result["error"] = str(exc)
        result["reply"] = f"执行异常：{exc}"
        return result
    finally:
        result["elapsed_ms"] = int((time.perf_counter() - t0) * 1000)


def _md_escape(text: str) -> str:
    return text.replace("\r\n", "\n").strip()


def render_report(
    cases: list[dict],
    results: list[dict],
    *,
    data_path: Path,
    seed: int,
    call_llm: bool,
) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    n = len(cases)
    intent_match = 0
    intent_total = 0
    errors = 0
    for c, r in zip(cases, results):
        if r.get("error"):
            errors += 1
        if r.get("pred_intent") is not None:
            intent_total += 1
            if r["pred_intent"] == c["gold_intent"]:
                intent_match += 1
            r["intent_ok"] = r["pred_intent"] == c["gold_intent"]

    lines: list[str] = [
        "# 意图分类 · 对话框自动联调报告",
        "",
        "| 项目 | 内容 |",
        "|------|------|",
        f"| 生成时间 | {now} |",
        f"| 数据源 | `{data_path}` |",
        f"| 抽样 | 每类 {n // max(len(INTENTS), 1)} 条（共 {n} 条，seed={seed}） |",
        f"| 是否调用 LLM | {'是' if call_llm else '否（--no-llm）'} |",
        f"| API Key | {'已配置' if get_api_key() else '未检测到'} |",
        f"| 意图命中 | {intent_match}/{intent_total} "
        f"({(100 * intent_match / intent_total) if intent_total else 0:.1f}%) |",
        f"| 异常条数 | {errors} |",
        "",
        "## 汇总表",
        "",
        "| 编号 | 金标意图 | 预测意图 | 一致 | 路由 action | 路径 | 耗时(ms) | 状态 |",
        "|------|----------|----------|------|-------------|------|----------|------|",
    ]

    for c, r in zip(cases, results):
        pred = r.get("pred_intent") or "—"
        ok = r.get("intent_ok")
        ok_s = "—" if ok is None else ("✓" if ok else "✗")
        status = "异常" if r.get("error") else ("拒答/固定" if r.get("refusal") or r.get("action") in {"clarify", "course_fee"} else "完成")
        lines.append(
            f"| {c['case_id']} | {c['gold_intent']} | {pred} | {ok_s} | "
            f"{r.get('action') or '—'} | {r.get('path') or '—'} | "
            f"{r.get('elapsed_ms', 0)} | {status} |"
        )

    lines.extend(["", "## 逐条详细报告", ""])

    for c, r in zip(cases, results):
        ok = r.get("intent_ok")
        ok_s = "未走意图分类" if ok is None else ("一致" if ok else "不一致")
        lines.extend(
            [
                f"### {c['case_id']} · 金标「{c['gold_intent']}」",
                "",
                "#### 输入（模拟对话框）",
                "",
                "```text",
                _md_escape(c["question"]),
                "```",
                "",
                "| 字段 | 值 |",
                "|------|----|",
                f"| 金标意图 | {c['gold_intent']} |",
                f"| 预测意图 | {r.get('pred_intent') or '—'} |",
                f"| 意图比对 | {ok_s} |",
                f"| 拒答 | {'是' if r.get('refusal') else '否'} |",
                f"| 路由 action | {r.get('action') or '—'} |",
                f"| 路由 domain | {r.get('domain') or '—'} |",
                f"| 费用子类 | {r.get('fee_type') or '—'} |",
                f"| 界面标签 | {r.get('route_label') or '—'} |",
                f"| 处理路径 | {r.get('path') or '—'} |",
                f"| FAQ 命中 ID | {', '.join(r.get('faq_ids') or []) or '无'} |",
                f"| 调用 LLM | {'是' if r.get('called_llm') else '否'} |",
                f"| 耗时 | {r.get('elapsed_ms', 0)} ms |",
                f"| 异常 | {r.get('error') or '无'} |",
                "",
            ]
        )
        if r.get("faq_titles"):
            lines.append("#### FAQ 命中题目")
            lines.append("")
            for i, title in enumerate(r["faq_titles"], 1):
                lines.append(f"{i}. {title}")
            lines.append("")
        if r.get("route_reply") and r.get("action") in {"clarify", "course_fee"}:
            lines.extend(
                [
                    "#### 固定回复（路由）",
                    "",
                    "```text",
                    _md_escape(str(r["route_reply"])),
                    "```",
                    "",
                ]
            )
        lines.extend(
            [
                "#### 助手回复（对话框输出）",
                "",
                "```text",
                _md_escape(str(r.get("reply") or "（空）")),
                "```",
                "",
                "---",
                "",
            ]
        )

    lines.extend(
        [
            "## 说明",
            "",
            "- 本报告在逻辑层复刻对话框流水线：硬安全 → 域/费用路由 →（业务域）意图分类 → FAQ → LLM。",
            "- 不等同于浏览器 UI 自动化点击，但与 `app.py` 中 `handle_user_message` 主路径一致。",
            "- 若某条未走意图分类（政策域 / 澄清 / 班费 / 拒答），「意图比对」记为未走意图分类，不计入命中率分母。",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="每类抽 N 条对话框联调并出报告")
    parser.add_argument("--per-class", type=int, default=2, help="每类抽样条数")
    parser.add_argument("--seed", type=int, default=42, help="随机种子")
    parser.add_argument("--no-llm", action="store_true", help="不调用大模型，仅测路由/意图/FAQ")
    args = parser.parse_args()

    data_path = next((p for p in DATA_CANDIDATES if p.is_file()), None)
    if data_path is None:
        raise SystemExit("未找到 consulting_records_test/train.csv")

    df = _read_csv(data_path)
    if "question" not in df.columns or "intent" not in df.columns:
        raise SystemExit("CSV 需含 question、intent 列")

    cases = sample_cases(df, per_class=args.per_class, seed=args.seed)
    if not cases:
        raise SystemExit("抽样结果为空，请检查 intent 取值")

    call_llm = not args.no_llm
    if call_llm and not get_api_key():
        print("未检测到 API Key，自动改为 --no-llm 模式")
        call_llm = False

    clear_model_cache()
    print(f"数据源: {data_path}")
    print(f"用例数: {len(cases)}（每类 {args.per_class}，seed={args.seed}）")
    print(f"调用 LLM: {call_llm}")

    results: list[dict] = []
    for i, c in enumerate(cases, 1):
        print(f"[{i}/{len(cases)}] {c['case_id']} …", flush=True)
        r = run_one(c["question"], call_llm=call_llm)
        if r.get("pred_intent") is not None:
            r["intent_ok"] = r["pred_intent"] == c["gold_intent"]
        results.append(r)
        mark = "OK" if not r.get("error") else "ERR"
        print(
            f"  → {mark} action={r.get('action')} pred={r.get('pred_intent')} "
            f"{r.get('elapsed_ms')}ms",
            flush=True,
        )

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    out = REPORT_DIR / f"intent_dialog_report_{stamp}.md"
    out.write_text(
        render_report(
            cases,
            results,
            data_path=data_path,
            seed=args.seed,
            call_llm=call_llm,
        ),
        encoding="utf-8",
    )
    latest = REPORT_DIR / "intent_dialog_report_latest.md"
    latest.write_text(out.read_text(encoding="utf-8"), encoding="utf-8")
    print(f"\n报告已生成:\n  {out}\n  {latest}")


if __name__ == "__main__":
    main()
