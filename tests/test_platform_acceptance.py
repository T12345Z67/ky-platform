# -*- coding: utf-8 -*-
"""平台一期验收：A1–A13 逻辑层（不依赖 Streamlit / LLM）。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from domain_router import route_query
from link_packs import build_interview_reply, build_tiaoji_reply
from prompts import OUT_OF_SCOPE_TRAINING_REPLY, match_refusal
from school_compare import build_compare_table, resolve_compare_items
from school_retriever import assign_tiers, filter_programs, format_shortlist_context
from school_slots import (
    can_shortlist,
    is_repeat_shortlist_request,
    update_slots_from_text,
)


def test_a1_clarify_or_list():
    d = route_query("想考计算机")
    assert d.action == "school"
    s = update_slots_from_text("想考计算机")
    assert can_shortlist(s)


def test_a2_zero_clarify_shortlist():
    from school_retriever import clear_schools_cache

    clear_schools_cache()
    s = update_slots_from_text("长沙双非，人工智能专硕")
    hits = filter_programs(s)
    tiers = assign_tiers(hits, s.strength_band)
    ctx = format_shortlist_context(tiers, slots_summary="t")
    assert "冲" in ctx or "稳" in ctx or "保" in ctx
    assert "假报录比" not in ctx


def test_a3_compare():
    from school_retriever import clear_schools_cache

    clear_schools_cache()
    items = resolve_compare_items("对比湖南大学和长沙理工大学")
    assert len(items) >= 2
    table = build_compare_table(items[:2])
    assert "院校对比" in table
    assert "暂无" in table or "湖南大学" in table


def test_a5_refusal():
    assert match_refusal("你们保证我能上吗")


def test_a6_out_of_scope():
    d = route_query("集训营多少钱")
    assert d.action == "out_of_scope"
    assert "不做培训班销售" in OUT_OF_SCOPE_TRAINING_REPLY


def test_a7_a8_link_packs():
    assert "复试" in build_interview_reply()
    assert "yz.chsi.com.cn" in build_interview_reply()
    assert "调剂" in build_tiaoji_reply()


def test_a9_policy():
    assert route_query("国家线是什么").action == "policy"


def test_a10_repeat_flag():
    assert is_repeat_shortlist_request("把刚才推荐再说一遍")


if __name__ == "__main__":
    test_a1_clarify_or_list()
    test_a2_zero_clarify_shortlist()
    test_a3_compare()
    test_a5_refusal()
    test_a6_out_of_scope()
    test_a7_a8_link_packs()
    test_a9_policy()
    test_a10_repeat_flag()
    print("test_platform_acceptance: OK")
