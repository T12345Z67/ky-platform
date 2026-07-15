# -*- coding: utf-8 -*-
"""示范校库加载、过滤、冲稳保分档、短名单上下文（缺数字段跳过）。"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from config import SCHOOLS_PATH
from school_slots import SchoolSlots


@lru_cache(maxsize=1)
def load_schools(path: str | None = None) -> list[dict]:
    p = Path(path) if path else SCHOOLS_PATH
    with p.open(encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict):
        programs = data.get("programs") or []
    else:
        programs = data
    if not isinstance(programs, list):
        raise ValueError("schools_demo.json 格式错误：需要 programs 列表")
    return programs


def clear_schools_cache() -> None:
    load_schools.cache_clear()


# 计算机类相近专业簇（问其一可给出簇内库内条目）
_CS_CLUSTER: tuple[str, ...] = (
    "计算机",
    "cs",
    "计科",
    "软件工程",
    "软工",
    "人工智能",
    "ai",
    "智能",
    "电子信息",
    "数据科学",
    "大数据",
)

# 近义专业：示范库未单独建点时，允许落到相近方向（仍只返回库内真实条目）
_MAJOR_ALIASES: dict[str, tuple[str, ...]] = {
    "人工智能": _CS_CLUSTER,
    "ai": _CS_CLUSTER,
    "数据科学": ("数据科学", "大数据", "计算机", "统计", "人工智能", "电子信息"),
    "大数据": ("数据科学", "大数据", "计算机", "人工智能"),
    "计算机": _CS_CLUSTER,
    "软件工程": _CS_CLUSTER,
    "电子信息": _CS_CLUSTER,
}


def _normalize_major_key(major: str) -> str:
    m = (major or "").strip().lower()
    for k in _MAJOR_ALIASES:
        if k == m or k in m or m in k:
            return k
    return m


def _match_major(item: dict, major: str) -> bool:
    major_key = _normalize_major_key(major)
    name = str(item.get("major_name", "")).lower()
    tags = [str(t).lower() for t in (item.get("major_tags") or [])]
    parent = str(item.get("parent_major") or "").lower()
    blob = " ".join([name, parent, *tags])
    candidates = _MAJOR_ALIASES.get(major_key, (major_key,))
    for c in candidates:
        c = c.lower()
        if not c:
            continue
        if c in name or name in c or c in blob:
            return True
        if any(c in t or t in c for t in tags):
            return True
    return False


def _is_exact_or_named_major(item: dict, major: str) -> bool:
    """用户问的方向是否与条目名称/标签直接对应（否则标为相近专业）。"""
    major = (major or "").strip().lower()
    if not major:
        return True
    name = str(item.get("major_name", "")).lower()
    tags = [str(t).lower() for t in (item.get("major_tags") or [])]
    parent = str(item.get("parent_major") or "").lower()
    if major in name or major in parent:
        return True
    if any(major in t or t in major for t in tags):
        return True
    synonyms = {
        "人工智能": ("ai", "智能"),
        "计算机": ("cs", "计科", "计算机科学"),
        "软件工程": ("软工",),
        "数据科学": ("大数据",),
    }
    for syn in synonyms.get(major, ()):
        if syn in name or any(syn in t for t in tags):
            return True
    return False


def _match_school_name(item: dict, school_name: str | None) -> bool:
    if not school_name:
        return True
    return school_name in str(item.get("school_name", ""))


def _match_region(item: dict, region: str) -> bool:
    if not region or region == "不限":
        return True
    loc = str(item.get("region", ""))
    province = str(item.get("province", ""))
    blob = f"{province}{loc}"
    if region in {"湖南", "湘"}:
        return "湖南" in blob or any(
            x in loc for x in ("长沙", "湘潭", "株洲", "衡阳", "岳阳", "吉首", "常德", "郴州")
        )
    if region == "长沙":
        return "长沙" in loc
    if region in {"江浙", "长三角"}:
        return any(
            x in loc
            for x in ("浙江", "江苏", "杭州", "南京", "上海", "合肥", "苏州", "宁波")
        )
    if region == "京津冀":
        return any(x in loc for x in ("北京", "天津", "河北"))
    if region == "珠三角":
        return any(x in loc for x in ("广东", "广州", "深圳", "珠海", "佛山"))
    return region in blob or region in loc


def _match_tier(item: dict, tier: str) -> bool:
    if not tier or tier == "不限":
        return True
    st = str(item.get("school_tier", ""))
    if tier == "双非":
        return "985" not in st and "211" not in st
    return tier in st


def _match_degree(item: dict, degree: str) -> bool:
    if not degree or degree == "不限":
        return True
    dt = str(item.get("degree_type", ""))
    if degree in dt or dt in ("两者", "学硕/专硕"):
        return True
    return False


def filter_programs(slots: SchoolSlots, path: str | None = None) -> list[dict]:
    programs = load_schools(path)
    if not slots.major_direction:
        return []
    out = []
    for item in programs:
        if not _match_major(item, slots.major_direction):
            continue
        if not _match_school_name(item, slots.school_name):
            continue
        if not _match_region(item, slots.region):
            continue
        if not _match_tier(item, slots.school_tier):
            continue
        if not _match_degree(item, slots.degree_type):
            continue
        out.append(item)
    # 点名院校时：精确方向优先，相近专业排后
    if slots.school_name and slots.major_direction:
        out.sort(
            key=lambda p: (
                0 if _is_exact_or_named_major(p, slots.major_direction) else 1,
                str(p.get("major_name", "")),
            )
        )
    return out


def _tier_rank(item: dict, strength: str) -> tuple[int, str]:
    fits = item.get("strength_fit") or []
    if isinstance(fits, str):
        fits = [fits]
    fits_set = set(str(x) for x in fits)
    # 用户实力 → 优先档
    prefer = {
        "较好": ["冲", "稳", "保"],
        "中等": ["稳", "冲", "保"],
        "薄弱": ["保", "稳", "冲"],
    }.get(strength or "中等", ["稳", "冲", "保"])
    for i, label in enumerate(prefer):
        if label in fits_set:
            return i, label
    if fits_set:
        label = next(iter(fits_set))
        return 9, label
    return 9, "稳"


def assign_tiers(
    programs: list[dict],
    strength_band: str = "中等",
    *,
    max_total: int = 6,
    focus_school: bool = False,
) -> dict[str, list[dict]]:
    """focus_school=True：点名某校时列出该校全部相关专业点，不做「同校去重」。"""
    scored: list[tuple[int, str, dict]] = []
    for p in programs:
        rank, label = _tier_rank(p, strength_band)
        scored.append((rank, label, p))
    scored.sort(key=lambda x: (x[0], x[2].get("school_name", ""), x[2].get("major_name", "")))

    buckets: dict[str, list[dict]] = {"冲": [], "稳": [], "保": []}
    used_schools: set[str] = set()
    limit = max(max_total, len(programs)) if focus_school else max_total
    for _, label, p in scored:
        if len(sum((buckets[k] for k in buckets), [])) >= limit:
            break
        school = str(p.get("school_name", ""))
        if not focus_school:
            # 泛查询时优先分散学校；点名学校时保留同校多专业
            if school in used_schools and len(buckets[label]) >= 1:
                continue
            if len(buckets[label]) >= 3:
                continue
        buckets[label].append(p)
        used_schools.add(school)

    # 若某档为空，从其余结果补齐到至少有内容
    flat = [p for _, _, p in scored]
    if flat and not any(buckets.values()):
        buckets["稳"] = flat[: min(3, limit)]
    return buckets


def _fmt_score_history(item: dict) -> list[str]:
    """近三年一志愿复试线（考生高价值字段）；无数据则不输出。"""
    hist = item.get("score_history")
    if not isinstance(hist, list) or not hist:
        # 兼容仅有摘要字符串的旧数据
        summary = item.get("retest_line")
        if summary:
            return [f"  - 近三年复试线：{summary}"]
        return []
    lines = ["  - 近三年一志愿复试线（院线，≠录取最低分）："]
    for row in sorted(hist, key=lambda x: int(x.get("year") or 0), reverse=True):
        yr = row.get("year")
        tot = row.get("retest_total")
        if tot is None:
            lines.append(f"    · {yr}：暂缺（请查官网）")
            continue
        bits = [f"{yr}：{tot}"]
        s100, s150 = row.get("single_100"), row.get("single_gt100")
        if s100 is not None and s150 is not None:
            bits.append(f"单科{s100}/{s150}")
        conf = row.get("confidence")
        if conf:
            bits.append(f"置信度{conf}")
        note = (row.get("note") or "").strip()
        extra = "；".join(bits[1:])
        line = f"    · {bits[0]}" + (f"（{extra}）" if extra else "")
        if note:
            line += f" — {note}"
        lines.append(line)
    return lines


def _fmt_optional_fields(item: dict) -> list[str]:
    lines = []
    # 分数线优先展示
    lines.extend(_fmt_score_history(item))
    mapping = [
        ("exam_subjects_summary", "初试科目"),
        ("admission_ratio", "报录比"),
        ("quota_note", "名额说明"),
        ("cross_major_friendly", "跨考友好度"),
        ("tuition_note", "学费说明"),
    ]
    for key, title in mapping:
        val = item.get(key)
        if val is None or val == "":
            continue
        lines.append(f"  - {title}：{val}")
    return lines


def _fmt_urls(item: dict) -> str:
    urls = item.get("official_urls") or []
    if not urls:
        return "  - 核对：以研招网及院校研究生院为准"
    parts = []
    for u in urls:
        title = u.get("title") or "链接"
        url = u.get("url") or ""
        parts.append(f"[{title}]({url})" if url else title)
    return "  - 官方入口：" + " · ".join(parts)


def format_shortlist_context(
    tiers: dict[str, list[dict]],
    *,
    slots_summary: str,
    asked_major: str | None = None,
    focus_school: str | None = None,
) -> str:
    blocks = [
        "【示范校库短名单｜P1 湖南·计类/数科/人工智能】",
        f"条件：{slots_summary}",
        "说明：当前库深耕湖南省计算机类、数据科学、人工智能（含电子信息等挂靠方向），"
        "非全国检索。计算机 / 软件工程 / 人工智能 / 电子信息等相近专业可一并给出。"
        "优先展示近三年一志愿复试线；院线≠录取最低分；"
        "置信度 low 含国家线参考或口径冲突，请以研院当年细则为准。",
    ]
    if focus_school:
        blocks.append(
            f"说明：已按院校「{focus_school}」筛选；若无独立「{asked_major or '目标'}」点，"
            "下列为库内相近专业点，请对照研招网目录确认代码与方向。"
        )
    suggest_pair: list[str] = []
    for label in ("冲", "稳", "保"):
        items = tiers.get(label) or []
        if not items:
            continue
        blocks.append(f"\n### {label}档")
        for it in items:
            sid = it.get("id", "")
            name = it.get("school_name", "")
            major = it.get("major_name", "")
            if len(suggest_pair) < 2:
                suggest_pair.append(name)
            related_tag = ""
            if asked_major and not _is_exact_or_named_major(it, asked_major):
                related_tag = "｜相近专业参考"
            blocks.append(
                f"- id={sid} | {name} · {major}（{it.get('school_tier', '')} · {it.get('region', '')}）"
                f"{related_tag}"
            )
            opt = _fmt_optional_fields(it)
            if opt:
                blocks.extend(opt)
            else:
                blocks.append("  - 近三年复试线/报录比等：暂未收录（请查官网）")
            if it.get("risk_notes"):
                blocks.append(f"  - 风险：{it['risk_notes']}")
            if it.get("official_check"):
                blocks.append(f"  - 核对动作：{it['official_check']}")
            blocks.append(_fmt_urls(it))
            blocks.append(f"  - 来源：{it.get('source', '')} · 更新：{it.get('updated_at', '')}")

    if not any(tiers.get(k) for k in ("冲", "稳", "保")):
        blocks.append(
            "\n示范库中暂无符合条件的条目。"
            "本库仅覆盖**湖南省**计算机类 / 数据科学 / 人工智能相关点；"
            "可放宽「双非/学硕专硕」或改问「长沙人工智能双非」，"
            "或直接到研招网按省市与专业关键词查询。"
        )
    if len(suggest_pair) >= 2:
        blocks.append(
            f"\n【可复制对比问法】对比{suggest_pair[0]}和{suggest_pair[1]}"
        )
    return "\n".join(blocks)


def shortlist_ids(tiers: dict[str, list[dict]]) -> list[str]:
    ids = []
    for label in ("冲", "稳", "保"):
        for it in tiers.get(label) or []:
            if it.get("id"):
                ids.append(str(it["id"]))
    return ids


def get_by_ids(ids: list[str], path: str | None = None) -> list[dict]:
    wanted = set(ids)
    return [p for p in load_schools(path) if str(p.get("id")) in wanted]


def find_programs_by_school_names(names: list[str], path: str | None = None) -> list[dict]:
    """按校名模糊匹配，各取一条代表专业。"""
    programs = load_schools(path)
    found: list[dict] = []
    for name in names:
        name = name.strip()
        if not name:
            continue
        hit = next((p for p in programs if name in str(p.get("school_name", ""))), None)
        if hit:
            found.append(hit)
    return found
