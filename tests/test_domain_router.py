# -*- coding: utf-8 -*-
"""平台版域路由测试。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from domain_router import route_query


def test_out_of_scope():
    d = route_query("你们集训营怎么报名")
    assert d.action == "out_of_scope"


def test_school():
    d = route_query("想考计算机，推荐学校")
    assert d.action == "school"


def test_interview():
    d = route_query("复试办法一般去哪看")
    assert d.action == "interview"


def test_tiaoji():
    d = route_query("调剂系统在哪")
    assert d.action == "tiaoji"


def test_policy():
    d = route_query("国家线是什么")
    assert d.action == "policy"


def test_bargain_out():
    d = route_query("能不能再便宜点")
    assert d.action == "out_of_scope"


if __name__ == "__main__":
    test_out_of_scope()
    test_school()
    test_interview()
    test_tiaoji()
    test_policy()
    test_bargain_out()
    print("test_domain_router: OK")
