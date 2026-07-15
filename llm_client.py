# -*- coding: utf-8 -*-
"""DeepSeek / OpenAI 兼容 Chat Completions 客户端（支持流式）。"""
from __future__ import annotations

import json
from collections.abc import Iterator

import requests

from config import API_BASE, MODEL, REQUEST_TIMEOUT, TEMPERATURE, get_api_key


class LLMError(Exception):
    """调用大模型失败。"""


def _auth_headers() -> dict[str, str]:
    api_key = get_api_key()
    if not api_key:
        raise LLMError("未配置 API Key。请设置环境变量 DEEPSEEK_API_KEY 或在 .env 中填写。")
    return {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }


def chat(messages: list[dict], temperature: float | None = None) -> str:
    """非流式：返回完整回复（兼容旧调用 / 脚本）。"""
    return "".join(chat_stream(messages, temperature=temperature)).strip()


def chat_stream(
    messages: list[dict],
    temperature: float | None = None,
) -> Iterator[str]:
    """流式：逐段 yield 文本增量。"""
    url = f"{API_BASE}/v1/chat/completions"
    payload = {
        "model": MODEL,
        "messages": messages,
        "temperature": TEMPERATURE if temperature is None else temperature,
        "stream": True,
    }
    try:
        resp = requests.post(
            url,
            headers=_auth_headers(),
            json=payload,
            timeout=REQUEST_TIMEOUT,
            stream=True,
        )
    except requests.Timeout as exc:
        raise LLMError("请求超时，请稍后重试。") from exc
    except requests.RequestException as exc:
        raise LLMError(f"网络错误：{exc}") from exc

    if resp.status_code == 401:
        resp.close()
        raise LLMError("API Key 无效或未授权，请检查配置。")
    if resp.status_code >= 400:
        text = resp.text[:200]
        resp.close()
        raise LLMError(f"服务返回错误（HTTP {resp.status_code}）：{text}")

    try:
        for raw in resp.iter_lines(decode_unicode=True):
            if not raw:
                continue
            line = raw.strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                chunk = json.loads(data)
            except json.JSONDecodeError:
                continue
            choices = chunk.get("choices") or []
            if not choices:
                continue
            delta = (choices[0].get("delta") or {}).get("content")
            if delta:
                yield delta
    finally:
        resp.close()
