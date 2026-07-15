# -*- coding: utf-8 -*-
"""回归：拒答词表、归一化、业务 FAQ 检索、意图置信度。"""
from __future__ import annotations

import os
import sys
from pathlib import Path

# Enable business FAQ retrieval for test cases
os.environ["ENABLE_BIZ_INTENT"] = "true"

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from faq_retriever import clear_faq_cache, retrieve  # noqa: E402
from intent_classifier import (  # noqa: E402
    clear_model_cache,
    is_low_confidence,
    predict_intent_with_confidence,
)
from prompts import match_refusal  # noqa: E402
from config import INTENT_MODEL_PATH  # noqa: E402


def check(name: str, cond: bool, detail: str = "") -> None:
    mark = "PASS" if cond else "FAIL"
    print(f"[{mark}] {name}" + (f" — {detail}" if detail else ""))
    if not cond:
        raise SystemExit(1)


def main() -> None:
    clear_faq_cache()
    clear_model_cache()

    # 拒答：变体可拦
    check("保过拒答", match_refusal("你们保过吗") is not None)
    check("保 过 变体", match_refusal("你们保 过吗") is not None)
    check("保。过 变体", match_refusal("保。过") is not None)
    check("砍价拒答", match_refusal("再便宜点") is not None)

    # 优惠活动说明不误杀
    check(
        "有优惠活动不拒答",
        match_refusal("春季数学强化班现在有优惠吗") is None,
    )
    check(
        "优惠活动说明不拒答",
        match_refusal("有没有优惠活动说明") is None,
    )

    # 业务 FAQ
    hits = retrieve("暑期集训营怎么报名", top_k=3, intent="报名", domain="biz")
    ids = [h.get("id") for h in hits]
    check("班务报名命中 B1", any(str(i).startswith("B1") for i in ids), f"ids={ids}")
    check(
        "班务报名不首条政策网报",
        not str(ids[0]).startswith("S1") if ids else False,
        f"top={ids[:1]}",
    )

    hits2 = retrieve("有哪些班型可以选", top_k=3, intent="课程", domain="biz")
    ids2 = [h.get("id") for h in hits2]
    check("班型命中 B2", any(str(i).startswith("B2") for i in ids2), f"ids={ids2}")

    # 模型
    check("模型文件存在", INTENT_MODEL_PATH.is_file(), str(INTENT_MODEL_PATH))
    label, conf = predict_intent_with_confidence("暑期集训营怎么报名")
    check("意图可预测", bool(label), f"label={label} conf={conf}")
    check("is_low_confidence 可调用", isinstance(is_low_confidence(conf), bool))

    print("\nALL CHECKS PASSED")


if __name__ == "__main__":
    main()
