# -*- coding: utf-8 -*-
"""择校槽位：快速抽取 + 默认值；仅专业方向为硬门槛。"""
from __future__ import annotations

from dataclasses import asdict, dataclass, fields


DEGREE_MAP = (
    (("学硕", "学术型", "学术硕士"), "学硕"),
    (("专硕", "专业学位", "专业型", "专业硕士"), "专硕"),
)

# 校名（含常用简称）；长词优先匹配
SCHOOL_NAME_KEYWORDS = (
    ("湖南师范大学", "湖南师范大学"),
    ("湖南科技大学", "湖南科技大学"),
    ("湖南工业大学", "湖南工业大学"),
    ("湖南工商大学", "湖南工商大学"),
    ("长沙理工大学", "长沙理工大学"),
    ("中南大学", "中南大学"),
    ("湖南大学", "湖南大学"),
    ("湘潭大学", "湘潭大学"),
    ("南华大学", "南华大学"),
    ("吉首大学", "吉首大学"),
    ("长沙学院", "长沙学院"),
    ("湖师大", "湖南师范大学"),
    ("长理", "长沙理工大学"),
    ("工商大", "湖南工商大学"),
    ("中南", "中南大学"),
    ("湖大", "湖南大学"),
    ("湘大", "湘潭大学"),
    ("南华", "南华大学"),
    ("吉首", "吉首大学"),
)

REGION_KEYWORDS = (
    ("长三角", "长三角"),
    ("京津冀", "京津冀"),
    ("珠三角", "珠三角"),
    ("湖南", "湖南"),
    ("长沙", "长沙"),
    ("湘潭", "湘潭"),
    ("株洲", "株洲"),
    ("衡阳", "衡阳"),
    ("岳阳", "岳阳"),
    ("湘", "湖南"),
    ("北京", "北京"),
    ("上海", "上海"),
    ("杭州", "杭州"),
    ("浙江", "浙江"),
    ("江苏", "江苏"),
    ("南京", "南京"),
    ("江浙", "江浙"),
    ("广东", "广东"),
    ("深圳", "深圳"),
    ("广州", "广州"),
    ("四川", "四川"),
    ("成都", "成都"),
    ("湖北", "湖北"),
    ("武汉", "武汉"),
    ("陕西", "陕西"),
    ("西安", "西安"),
    ("天津", "天津"),
    ("重庆", "重庆"),
)

TIER_KEYWORDS = (
    (("985",), "985"),
    (("211",), "211"),
    (("双一流",), "双一流"),
    (("双非", "普通院校"), "双非"),
)

STRENGTH_KEYWORDS = (
    (("薄弱", "基础一般", "求稳", "保底为主"), "薄弱"),
    (("较强", "基础较好", "冲名校", "冲击"), "较好"),
    (("中等", "一般水平", "实力中等"), "中等"),
)

MAJOR_KEYWORDS = (
    ("数据科学", "数据科学"),
    ("大数据", "数据科学"),
    ("人工智能", "人工智能"),
    ("智能科学", "人工智能"),
    ("计算机", "计算机"),
    ("软工", "软件工程"),
    ("软件工程", "软件工程"),
    ("电子信息", "电子信息"),
    ("通信", "信息与通信工程"),
)


@dataclass
class SchoolSlots:
    major_direction: str | None = None
    degree_type: str = "不限"
    region: str = "不限"
    school_tier: str = "不限"
    school_name: str | None = None
    strength_band: str = "中等"
    cross_major: str = "未知"
    constraints: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict | None) -> SchoolSlots:
        if not data:
            return cls()
        allowed = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in allowed})


def update_slots_from_text(text: str, state: SchoolSlots | None = None) -> SchoolSlots:
    """规则抽取；已有非默认值不被空解析覆盖。"""
    slots = state or SchoolSlots()
    t = (text or "").strip()
    if not t:
        return slots

    if slots.major_direction is None:
        for kw, norm in MAJOR_KEYWORDS:
            if kw in t:
                slots.major_direction = norm
                break

    if slots.school_name is None:
        for kw, norm in SCHOOL_NAME_KEYWORDS:
            if kw in t:
                slots.school_name = norm
                break

    # 「专硕学硕都可以 / 不限学硕专硕」→ 不限，避免只命中其中一个词
    if any(
        k in t
        for k in (
            "都可以",
            "均可",
            "不限学硕",
            "不限专硕",
            "学硕专硕都行",
            "专硕学硕都行",
            "学硕或专硕",
            "专硕或学硕",
        )
    ) and ("学硕" in t and "专硕" in t):
        slots.degree_type = "不限"
    else:
        for keys, val in DEGREE_MAP:
            if any(k in t for k in keys):
                slots.degree_type = val
                break

    for kw, val in REGION_KEYWORDS:
        if kw in t:
            slots.region = val
            break
    if "不限地区" in t or "地区不限" in t:
        slots.region = "不限"
    # 已点名学校时，地区槽位不再强约束（校名已隐含地区）
    if slots.school_name:
        slots.region = "不限"

    for keys, val in TIER_KEYWORDS:
        if any(k in t for k in keys):
            slots.school_tier = val
            break

    for keys, val in STRENGTH_KEYWORDS:
        if any(k in t for k in keys):
            slots.strength_band = val
            break

    if any(k in t for k in ("跨考", "跨专业")):
        slots.cross_major = "是"
    elif any(k in t for k in ("本专业", "不跨考")):
        slots.cross_major = "否"

    return slots


def can_shortlist(slots: SchoolSlots) -> bool:
    return bool(slots.major_direction and str(slots.major_direction).strip())


def slots_summary(slots: SchoolSlots) -> str:
    parts = [
        f"方向：{slots.major_direction or '未定'}",
        f"学位：{slots.degree_type}",
        f"地区：{slots.region}",
        f"层次：{slots.school_tier}",
        f"院校：{slots.school_name or '不限'}",
        f"实力档：{slots.strength_band}",
        f"跨考：{slots.cross_major}",
    ]
    if slots.constraints:
        parts.append(f"其他：{slots.constraints}")
    return " · ".join(parts)


def build_clarify_question(slots: SchoolSlots) -> str:
    """缺少方向时追问；至多给出简洁引导。"""
    if can_shortlist(slots):
        return ""
    return (
        "先确认一下你的**目标专业方向**（这是生成短名单唯一必需的信息）。\n"
        "例如：计算机 / 人工智能 / 数据科学。也可以一句话说全："
        "「长沙双非，人工智能专硕」。\n"
        "当前示范库深耕**湖南省**的计算机类 / 数据科学 / 人工智能相关点；"
        "其余条件未说明时，按**地区不限、层次不限、实力中等**先出一版（仍仅限库内）。"
    )


def wants_default_shortlist(text: str) -> bool:
    t = (text or "").strip()
    return any(
        k in t
        for k in ("先随便看看", "按不限", "先出一版", "不限出一版", "直接推荐", "先推荐")
    )


def is_repeat_shortlist_request(text: str) -> bool:
    t = (text or "").strip()
    return any(
        k in t for k in ("刚才推荐", "再说一遍", "重复一下推荐", "短名单再说", "推荐再说一遍")
    )
