# -*- coding: utf-8 -*-
"""为 schools_demo.json 写入近三年一志愿复试线（可核对来源；禁止臆造录取最低分）。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "data" / "schools_demo.json"

# 口径：一志愿复试线（院线/校线），非录取最低分。year=招生年份（如 2025 指 2024 年底初试）。
# confidence: high=院校公示；medium=多源一致；low=国家线近似或第三方单源。


def y(
    year: int,
    total: int | None,
    *,
    s100: int | None = None,
    s150: int | None = None,
    note: str = "",
    confidence: str = "medium",
    source: str = "",
) -> dict:
    return {
        "year": year,
        "retest_total": total,
        "single_100": s100,
        "single_gt100": s150,
        "metric": "一志愿复试线",
        "note": note,
        "confidence": confidence,
        "source": source,
    }


# 工学国家线 A 类（部分双非未二次划线时参考）
NAT = {
    2025: (260, 34, 51),
    2024: (273, 37, 56),
    2023: (273, 38, 57),
}


def nat_years(note: str) -> list[dict]:
    out = []
    for yr in (2025, 2024, 2023):
        t, a, b = NAT[yr]
        out.append(
            y(
                yr,
                t,
                s100=a,
                s150=b,
                note=note,
                confidence="low",
                source="教育部国家线A类工学（院网未公示更高专业线时的参考）",
            )
        )
    return out


SCORE_BY_ID: dict[str, list[dict]] = {
    "HN-001": [  # 湖大 计科学硕
        y(2025, 300, s100=50, s150=70, note="信息科学与工程学院口径；过线≠录取", confidence="medium", source="学院复试细则/公开汇总"),
        y(2024, 300, s100=50, s150=70, note="信息科学与工程学院口径", confidence="medium", source="公开汇总"),
        y(2023, 310, s100=50, s150=80, note="工学相关校/院线口径", confidence="high", source="研招网转载湖大复试基本分数线"),
    ],
    "HN-002": [  # 湖大 软件工程专硕（信息学院电子信息-软件方向常见）
        y(2025, 364, s100=50, s150=70, note="对照信息学院「电子信息-软件工程」方向公示；请核对当年代码", confidence="medium", source="学院复试名单/社群核对表"),
        y(2024, 319, s100=50, s150=70, note="对照电子信息-软件方向", confidence="medium", source="公开汇总"),
        y(2023, 335, s100=55, s150=85, note="历史口径，方向合并后请以当年细则为准", confidence="low", source="公开汇总"),
    ],
    "HN-003": [  # 中南 计科学硕
        y(2025, 340, s100=50, s150=80, note="计算机学院二次划线", confidence="high", source="中南计算机学院2025复试方案"),
        y(2024, 320, s100=55, s150=80, note="计算机学院", confidence="medium", source="公开汇总"),
        y(2023, 365, s100=55, s150=80, note="计算机学院二次划线", confidence="high", source="中南计算机学院2023复试分数线公示"),
    ],
    "HN-004": [  # 中南 人工智能
        y(2025, 360, s100=50, s150=80, note="对照计算机学院电子信息类口径；AI可能挂靠0854xx", confidence="medium", source="中南计算机学院2025复试方案"),
        y(2024, None, note="待核验学院当年细则", confidence="low", source=""),
        y(2023, 385, s100=55, s150=80, note="085402人工智能等", confidence="high", source="中南计算机学院2023复试分数线公示"),
    ],
    "HN-005": [  # 师大 计科 — 第三方有冲突，取较常见「学院二次划线」口径并标注
        y(2025, 305, note="第三方汇总的学院线；另有来源记为国家线260，务必查信息学院当年名单", confidence="low", source="公开汇总（存在口径冲突）"),
        y(2024, 273, note="接近/等于国家线；是否二次划线请查官网", confidence="low", source="公开汇总"),
        y(2023, 333, note="第三方汇总学院线", confidence="low", source="公开汇总"),
    ],
    "HN-006": [  # 湘大 计科
        y(2025, 268, s100=34, s150=51, note="信息工程学院公示口径（公开库）", confidence="medium", source="公开汇总"),
        y(2024, 278, s100=37, s150=56, note="信息工程学院", confidence="medium", source="公开汇总"),
        y(2023, 273, s100=38, s150=57, note="接近国家线", confidence="medium", source="公开汇总"),
    ],
    "HN-007": [  # 湘大 软工专硕 — 无独立可靠三年表时用国家线参考
        *nat_years("专硕未单独核验到完整三年院线时，先给国家线参考"),
    ],
    "HN-008": [  # 长沙理工 计科学硕 — 研院自主划线表
        y(2025, 320, note="计算机与通信工程学院自主划线", confidence="high", source="长沙理工研究生院2025复试方案"),
        y(2024, 292, note="计算机与通信工程学院自主划线", confidence="high", source="长沙理工研究生院2024复试方案"),
        y(2023, 273, s100=38, s150=57, note="未核验到更高专业线时按国家线A类工学参考", confidence="low", source="国家线A类工学"),
    ],
    "HN-009": [  # 长沙理工 电子信息AI方向
        *nat_years("挂靠方向；若未出现在自主划线表则常执行国家线，请查人工智能学院/电信学院细则"),
    ],
    "HN-010": nat_years("新点/挂靠；以研招网是否正式招生及学院细则为准"),
    "HN-011": nat_years("双非热门点；多数年份参考国家线，是否二次划线请查研究生院"),
    "HN-012": nat_years("请以湖南科技大学当年复试方案为准"),
    "HN-013": nat_years("请以湖南工业大学当年复试方案为准"),
    "HN-014": nat_years("请以南华大学当年复试方案为准"),
    "HN-015": [  # 湖大 电子信息专硕（信息学院多方向，取计算机技术方向常见口径）
        y(2025, 349, s100=50, s150=70, note="对照信息学院电子信息-计算机技术方向；AI/通信等方向线可能更高", confidence="medium", source="公开汇总/复试名单"),
        y(2024, 356, s100=50, s150=80, note="对照电子信息-计算机技术方向", confidence="medium", source="公开汇总"),
        y(2023, 370, s100=60, s150=90, note="历史口径，方向调整后请核对", confidence="low", source="公开汇总"),
    ],
    "HN-016": [  # 中南 数据科学方向 — 常跟计科或交叉学院
        y(2025, 340, s100=50, s150=80, note="交叉方向常对照计算机学院计科线；务必确认招生学院", confidence="low", source="对照HN-003计科线"),
        y(2024, 320, s100=55, s150=80, note="对照计科线", confidence="low", source="对照HN-003"),
        y(2023, 365, s100=55, s150=80, note="对照计科线", confidence="low", source="对照HN-003"),
    ],
    "HN-017": [  # 长沙理工 软件工程专硕 — 公示表常见对应 计算机技术085404
        y(2025, 322, note="对照计通学院「计算机技术085404」自主划线；若目录为软工学硕083500则2025线为282", confidence="medium", source="长沙理工研究生院2025复试方案"),
        y(2024, 316, note="对照计算机技术085404；软工学硕083500为287", confidence="medium", source="长沙理工研究生院2024复试方案"),
        y(2023, 273, s100=38, s150=57, note="未核验到更高线时按国家线参考", confidence="low", source="国家线A类工学"),
    ],
    "HN-018": nat_years("请以吉首大学当年复试方案为准"),
}


def summarize(history: list[dict]) -> str:
    parts = []
    for row in history:
        yr = row["year"]
        tot = row.get("retest_total")
        if tot is None:
            parts.append(f"{yr}:暂缺")
        else:
            parts.append(f"{yr}:{tot}")
    return "近3年一志愿复试线 " + " / ".join(parts) + "（院线≠录取最低分，以官网为准）"


def main() -> None:
    data = json.loads(PATH.read_text(encoding="utf-8"))
    programs = data["programs"]
    missing = []
    for p in programs:
        pid = p["id"]
        hist = SCORE_BY_ID.get(pid)
        if not hist:
            missing.append(pid)
            continue
        p["score_history"] = hist
        p["retest_line"] = summarize(hist)
        # 有 medium/high 分数字段则提升可展示价值说明
        confs = {h.get("confidence") for h in hist if h.get("retest_total") is not None}
        if "high" in confs:
            p["verify_status"] = "partial"
            p["source"] = (p.get("source") or "") + "｜含院校公示复试线"
        elif "medium" in confs:
            p["verify_status"] = "partial"
            p["source"] = (p.get("source") or "") + "｜含公开汇总复试线"
        p["updated_at"] = "2026-07-15"
    data["meta"]["version"] = "1.2"
    data["meta"]["updated_at"] = "2026-07-15"
    data["meta"]["score_note"] = (
        "score_history 为一志愿复试线（近三年优先），不是录取最低分/平均分；"
        "confidence=high 多为院校公示，low 含国家线参考或口径冲突，使用前请核对研院。"
    )
    PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"updated {len(programs)} programs; missing={missing}")


if __name__ == "__main__":
    main()
