# -*- coding: utf-8 -*-
"""槽位抽取与出名单门槛。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from school_slots import (
    SchoolSlots,
    can_shortlist,
    update_slots_from_text,
)


def test_fast_path():
    s = update_slots_from_text("长沙双非，人工智能专硕")
    assert s.major_direction == "人工智能"
    assert s.degree_type == "专硕"
    assert s.region == "长沙"
    assert s.school_tier == "双非"
    assert can_shortlist(s)


def test_direction_only():
    s = update_slots_from_text("想考计算机")
    assert can_shortlist(s)
    assert s.region == "不限"


def test_no_direction():
    s = SchoolSlots()
    assert not can_shortlist(s)


def test_hunan_alias():
    s = update_slots_from_text("湖南数据科学")
    assert s.major_direction == "数据科学"
    assert s.region == "湖南"


def test_school_name_and_professional_master():
    s = update_slots_from_text("湖南大学 人工智能专业硕士分数线")
    assert s.major_direction == "人工智能"
    assert s.school_name == "湖南大学"
    assert s.degree_type == "专硕"
    assert can_shortlist(s)


if __name__ == "__main__":
    test_fast_path()
    test_direction_only()
    test_no_direction()
    test_hunan_alias()
    test_school_name_and_professional_master()
    print("test_school_slots: OK")
