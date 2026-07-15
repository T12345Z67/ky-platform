# -*- coding: utf-8 -*-
"""咨询意图分类：加载 Day2 Pipeline，对单句预测。"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import joblib

from config import INTENT_CONFIDENCE_THRESHOLD, INTENT_MODEL_PATH

KNOWN_INTENTS = ("报名", "课程", "费用", "退费", "学习", "售后", "其他")


class IntentModelError(RuntimeError):
    """模型文件缺失或无法推理。"""


@lru_cache(maxsize=1)
def _load_pipeline(path_str: str):
    path = Path(path_str)
    if not path.is_file():
        raise IntentModelError(f"未找到意图模型文件：{path}")
    try:
        model = joblib.load(path)
    except Exception as exc:  # noqa: BLE001
        raise IntentModelError(f"无法加载意图模型：{exc}") from exc
    if not hasattr(model, "predict"):
        raise IntentModelError("模型对象不支持 predict，请确认保存的是 sklearn Pipeline")
    return model


def get_model_path() -> Path:
    return Path(INTENT_MODEL_PATH)


def predict_intent(text: str, model_path: Path | None = None) -> str:
    """对原始用户问句预测意图标签（兼容旧调用）。"""
    label, _ = predict_intent_with_confidence(text, model_path=model_path)
    return label


def predict_intent_with_confidence(
    text: str,
    model_path: Path | None = None,
) -> tuple[str, float]:
    """
    返回 (意图, 置信度)。
    置信度取 predict_proba 最大值；若不可用则返回 -1.0（不阻断主流程）。
    """
    text = (text or "").strip()
    if not text:
        return "其他", 1.0
    path = Path(model_path) if model_path else get_model_path()
    model = _load_pipeline(str(path.resolve()))
    try:
        label = str(model.predict([text])[0])
    except Exception as exc:  # noqa: BLE001
        raise IntentModelError(f"意图预测失败：{exc}") from exc

    confidence = -1.0
    try:
        if hasattr(model, "predict_proba"):
            proba = model.predict_proba([text])[0]
            confidence = float(max(proba))
    except Exception:
        # sklearn 跨版本等导致 proba 失败时，意图仍可用
        confidence = -1.0
    return label, confidence


def is_low_confidence(confidence: float, threshold: float | None = None) -> bool:
    """置信度未知（<0）不视为低置信，避免误伤。"""
    if confidence < 0:
        return False
    th = INTENT_CONFIDENCE_THRESHOLD if threshold is None else threshold
    return confidence < th


def clear_model_cache() -> None:
    _load_pipeline.cache_clear()
