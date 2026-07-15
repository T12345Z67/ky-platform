# -*- coding: utf-8 -*-
"""校库检索与缺数字段。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from school_retriever import (
    assign_tiers,
    filter_programs,
    format_shortlist_context,
    load_schools,
    shortlist_ids,
)
from school_slots import SchoolSlots, update_slots_from_text


def test_load_min_schools():
    from school_retriever import clear_schools_cache

    clear_schools_cache()
    programs = load_schools()
    schools = {p["school_name"] for p in programs}
    assert len(programs) >= 15
    assert len(schools) >= 8
    assert all(p.get("province") == "湖南" for p in programs)


def test_filter_and_tiers():
    from school_retriever import clear_schools_cache

    clear_schools_cache()
    slots = update_slots_from_text("长沙双非，人工智能专硕")
    hits = filter_programs(slots)
    assert hits, "应命中湖南库内人工智能/电子信息相关条目"
    assert all("985" not in str(h.get("school_tier", "")) for h in hits)
    assert all("长沙" in str(h.get("region", "")) for h in hits)
    tiers = assign_tiers(hits, slots.strength_band)
    ids = shortlist_ids(tiers)
    assert ids
    ctx = format_shortlist_context(tiers, slots_summary="test")
    assert "湖南" in ctx or "示范校库" in ctx
    assert "8.2:1" not in ctx


def test_no_fabricate_in_empty_ratio_items():
    """库中无报录比时，短名单不得出现伪造比例数字。"""
    from school_retriever import clear_schools_cache

    clear_schools_cache()
    slots = SchoolSlots(major_direction="计算机", region="湖南", degree_type="不限")
    hits = filter_programs(slots)
    assert hits
    for h in hits:
        assert h.get("admission_ratio") in (None, "")
    tiers = assign_tiers(hits, "中等")
    ctx = format_shortlist_context(tiers, slots_summary="x")
    assert "报录比：" not in ctx  # 精确字段为空则不输出该行
    assert "8.2:1" not in ctx
    assert "湖南" in ctx or "示范" in ctx


def test_score_history_in_shortlist():
    """短名单应优先展示近三年复试线，且不编造未收录年份的假分数。"""
    from school_retriever import clear_schools_cache

    clear_schools_cache()
    slots = SchoolSlots(major_direction="计算机", region="湖南", degree_type="学硕")
    hits = filter_programs(slots)
    assert hits
    assert any(isinstance(h.get("score_history"), list) and h["score_history"] for h in hits)
    tiers = assign_tiers(hits, "中等")
    ctx = format_shortlist_context(tiers, slots_summary="分数线")
    assert "近三年" in ctx and "复试线" in ctx
    assert "999" not in ctx


def test_related_majors_for_named_school():
    """点名湖大+人工智能时，应给出计科/软工/电子信息等相近点及分数线。"""
    from school_retriever import clear_schools_cache

    clear_schools_cache()
    slots = update_slots_from_text("湖南大学 人工智能专业硕士分数线")
    hits = filter_programs(slots)
    assert hits
    assert all(h["school_name"] == "湖南大学" for h in hits)
    names = {h["major_name"] for h in hits}
    assert any("软件" in n or "电子信息" in n or "计算机" in n for n in names)
    tiers = assign_tiers(hits, slots.strength_band, focus_school=True, max_total=12)
    ctx = format_shortlist_context(
        tiers,
        slots_summary="t",
        asked_major=slots.major_direction,
        focus_school=slots.school_name,
    )
    assert "湖南大学" in ctx
    assert "相近专业" in ctx or "软件工程" in ctx or "电子信息" in ctx
    assert "复试线" in ctx


if __name__ == "__main__":
    test_load_min_schools()
    test_filter_and_tiers()
    test_no_fabricate_in_empty_ratio_items()
    test_score_history_in_shortlist()
    test_related_majors_for_named_school()
    print("test_school_retriever: OK")
