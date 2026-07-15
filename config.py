# -*- coding: utf-8 -*-
"""运行配置：平台版（考研择校台）。"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

API_BASE = os.getenv("DEEPSEEK_API_BASE", "https://api.deepseek.com").rstrip("/")
MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
MAX_HISTORY = int(os.getenv("MAX_HISTORY", "10"))
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.3"))
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "60"))

FAQ_PATH = Path(os.getenv("FAQ_PATH", str(BASE_DIR / "data" / "faq.json"))).expanduser()
FEEDBACK_PATH = Path(
    os.getenv("FEEDBACK_PATH", str(BASE_DIR / "data" / "feedback.jsonl"))
).expanduser()
SCHOOLS_PATH = Path(
    os.getenv("SCHOOLS_PATH", str(BASE_DIR / "data" / "schools_demo.json"))
).expanduser()
LINK_PACKS_PATH = Path(
    os.getenv("LINK_PACKS_PATH", str(BASE_DIR / "data" / "link_packs.json"))
).expanduser()
EVENTS_PATH = Path(
    os.getenv("EVENTS_PATH", str(BASE_DIR / "data" / "events.jsonl"))
).expanduser()

# 教学保留：默认关闭原培训班 7 类意图
ENABLE_BIZ_INTENT = os.getenv("ENABLE_BIZ_INTENT", "false").lower() in {
    "1",
    "true",
    "yes",
    "on",
}

_DEFAULT_INTENT = BASE_DIR.parent / "models" / "intent_model.pkl"
INTENT_MODEL_PATH = Path(
    os.getenv("INTENT_MODEL_PATH", str(_DEFAULT_INTENT))
).expanduser()
INTENT_CONFIDENCE_THRESHOLD = float(os.getenv("INTENT_CONFIDENCE_THRESHOLD", "0.25"))

PRODUCT_NAME = os.getenv("PRODUCT_NAME", "考研择校台")

USER_ERROR_LLM = "服务暂时不可用，请稍后重试。"
USER_ERROR_INTENT_MODEL = "意图识别暂时不可用，请稍后重试。"


def get_api_key() -> str:
    key = os.getenv("DEEPSEEK_API_KEY", "").strip()
    if key:
        return key
    legacy = BASE_DIR / "deepseekAPI.txt"
    if legacy.exists():
        text = legacy.read_text(encoding="utf-8", errors="ignore")
        for token in text.replace("\n", " ").split():
            if token.startswith("sk-"):
                return token
    return ""
