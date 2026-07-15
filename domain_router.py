# -*- coding: utf-8 -*-
"""平台版域路由：政策 / 择校 / 复试导航 / 调剂导航 / 越界（报班）。"""
from __future__ import annotations

from dataclasses import dataclass


POLICY_CLUES = (
    "研招网",
    "研究生招生信息网",
    "考试院",
    "网报公告",
    "省级公告",
    "国家线",
    "院校线",
    "准考证",
    "初试科目",
    "学信网",
    "考试报名费",
    "网上报名费",
    "网上确认",
    "报名时间",
    "报考点",
)

# 复试导航（信息聚合，非预约交易）
INTERVIEW_CLUES = (
    "复试办法",
    "复试准备",
    "复试一般",
    "复试考什么",
    "复试去哪",
    "复试在哪看",
    "面试注意事项",
    "如何查复试",
)

TIAOJI_CLUES = (
    "调剂系统",
    "调剂流程",
    "调剂去哪",
    "调剂在哪",
    "怎么调剂",
    "调剂入口",
    "调剂服务系统",
)

SCHOOL_CLUES = (
    "择校",
    "选学校",
    "选专业",
    "推荐学校",
    "推荐院校",
    "推荐几所",
    "哪个学校",
    "哪些学校",
    "报哪个",
    "考哪个",
    "能考什么",
    "能报什么",
    "适合什么学校",
    "不知道报哪",
    "不知道怎么选",
    "院校对比",
    "对比一下",
    "冲稳保",
    "冲刺档",
    "保底",
    "跨考",
    "跨专业",
    "帮我选",
    "短名单",
    "刚才推荐",
)

OUT_OF_SCOPE_CLUES = (
    "集训营",
    "全程班",
    "系统班",
    "冲刺班",
    "强化班",
    "定金",
    "尾款",
    "课包",
    "退班",
    "试听",
    "回放",
    "学习账号",
    "培训班",
    "暑期班",
    "寒假班",
    "报班",
    "你们学费",
    "机构报价",
    "便宜点",
    "再便宜",
    "最低价",
    "砍价",
    "内部价",
)


@dataclass
class RouteDecision:
    action: str
    # out_of_scope | policy | school | interview | tiaoji
    domain: str | None = None
    reply: str | None = None
    label: str | None = None


def _has_any(text: str, keywords: tuple[str, ...]) -> bool:
    return any(k in text for k in keywords)


def route_query(text: str, *, pending_clarification: bool = False) -> RouteDecision:
    """平台版路由。pending_clarification 仅保留兼容参数（班费双选已删除）。"""
    del pending_clarification  # 班费澄清已下线
    text = (text or "").strip()
    if not text:
        return RouteDecision(action="school", domain="school", label="域：择校")

    if _has_any(text, OUT_OF_SCOPE_CLUES):
        return RouteDecision(
            action="out_of_scope",
            domain="out_of_scope",
            label="边界：不做报班销售",
        )

    # 复试/调剂优先于含「复试」的政策泛化（政策仍保留国家线等）
    if _has_any(text, INTERVIEW_CLUES) or (
        "复试" in text and any(k in text for k in ("怎么", "如何", "去哪", "在哪", "准备", "办法", "看"))
    ):
        return RouteDecision(
            action="interview",
            domain="interview",
            label="域：复试信息导航",
        )

    if _has_any(text, TIAOJI_CLUES) or (
        "调剂" in text and any(k in text for k in ("怎么", "如何", "去哪", "在哪", "系统", "流程", "入口"))
    ):
        return RouteDecision(
            action="tiaoji",
            domain="tiaoji",
            label="域：调剂信息导航",
        )

    if _has_any(text, SCHOOL_CLUES):
        return RouteDecision(action="school", domain="school", label="域：择校")

    if _has_any(text, POLICY_CLUES):
        return RouteDecision(action="policy", domain="policy", label="域：政策")

    # 含「调剂/复试」单独出现时：偏导航；「国家线」等已在政策
    if "调剂" in text:
        return RouteDecision(
            action="tiaoji",
            domain="tiaoji",
            label="域：调剂信息导航",
        )
    if "复试" in text:
        return RouteDecision(
            action="interview",
            domain="interview",
            label="域：复试信息导航",
        )

    # 默认进入择校（平台主路径）；由槽位逻辑决定澄清或出名单
    return RouteDecision(action="school", domain="school", label="域：择校")
