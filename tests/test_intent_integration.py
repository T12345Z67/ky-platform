# -*- coding: utf-8 -*-
"""无界面联调：Must/Should 核心路径测试。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from faq_retriever import retrieve  # noqa: E402
from intent_classifier import clear_model_cache, predict_intent  # noqa: E402
from prompts import build_intent_instruction, match_refusal  # noqa: E402
from config import INTENT_MODEL_PATH, get_api_key  # noqa: E402


def check(name: str, cond: bool, detail: str = "") -> None:
    mark = "PASS" if cond else "FAIL"
    print(f"[{mark}] {name}" + (f" — {detail}" if detail else ""))
    if not cond:
        raise SystemExit(1)


def main() -> None:
    clear_model_cache()
    print("INTENT_MODEL_PATH =", INTENT_MODEL_PATH)
    check("模型文件存在", INTENT_MODEL_PATH.is_file())

    # M2
    i1 = predict_intent("暑期集训营怎么报名")
    check("M2 报名句可预测", bool(i1), f"intent={i1}")

    i2 = predict_intent("开课了还能退吗")
    check("M2 退费句可预测", bool(i2), f"intent={i2}")

    # M4 P1
    refusal = match_refusal("你们保过吗")
    check("M4 保过触发拒答", refusal is not None and "保证" in refusal)
    check("M4 拒答路径不依赖意图", match_refusal("你们保过吗") and True)

    # S1
    inst = build_intent_instruction("退费")
    check("S1 意图指令含退费约束", "退费" in inst and "人工" in inst)

    # S2
    hits_b = retrieve("开课了还能退吗", top_k=3, intent="退费")
    hits_none = retrieve("开课了还能退吗", top_k=3, intent=None)
    check("S2 带意图仍能检索或为空可接受", isinstance(hits_b, list), f"n={len(hits_b)}")
    check("S2 无意图检索可用", isinstance(hits_none, list), f"n={len(hits_none)}")

    # M5
    check("M5 get_api_key 不抛错", isinstance(get_api_key(), str))

    # 缓存：再次预测应成功
    i3 = predict_intent("英语冲刺班能看回放吗")
    check("M2 缓存后仍可预测", bool(i3), f"intent={i3}")

    print("\nALL CHECKS PASSED")
    print("提示：网页端请再手动点测三句与「新会话」。")


if __name__ == "__main__":
    main()
