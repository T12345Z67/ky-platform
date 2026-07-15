# -*- coding: utf-8 -*-
"""考研择校台 — Streamlit 网页入口（平台版）。"""
from __future__ import annotations

import html

import streamlit as st
import streamlit.components.v1 as components

from analytics import append_event
from config import (
    MAX_HISTORY,
    PRODUCT_NAME,
    USER_ERROR_LLM,
    get_api_key,
)
from domain_router import RouteDecision, route_query
from faq_retriever import format_faq_context, retrieve
from feedback import append_feedback
from link_packs import build_interview_reply, build_tiaoji_reply
from llm_client import LLMError, chat_stream
from prompts import (
    DISCLAIMER,
    OPENING_MESSAGE,
    OUT_OF_SCOPE_TRAINING_REPLY,
    SYSTEM_PROMPT,
    build_domain_instruction,
    build_school_instruction,
    match_refusal,
)
from school_compare import (
    build_compare_table,
    is_compare_request,
    resolve_compare_items,
)
from school_retriever import (
    assign_tiers,
    filter_programs,
    format_shortlist_context,
    get_by_ids,
    shortlist_ids,
)
from school_slots import (
    SchoolSlots,
    build_clarify_question,
    can_shortlist,
    is_repeat_shortlist_request,
    slots_summary,
    update_slots_from_text,
    wants_default_shortlist,
)

st.set_page_config(
    page_title=PRODUCT_NAME,
    page_icon="◎",
    layout="wide",
    initial_sidebar_state="expanded",
)

QUICK_QUESTIONS = [
    "长沙双非，人工智能专硕近三年分数线？",
    "湖南大学计算机学硕近三年复试线",
    "对比湖南大学和长沙理工大学的分数线",
    "长沙理工大学计算机近三年复试线",
    "复试办法一般去哪看？",
    "调剂系统在哪？",
]

GROK_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,400;0,9..40,500;0,9..40,600;0,9..40,700;1,9..40,400&display=swap');

html, body, [data-testid="stAppViewContainer"], .stApp {
  background: #212121 !important;
  color: #ffffff !important;
  font-family: "DM Sans", "Segoe UI", sans-serif !important;
  font-size: 18px !important;
}
[data-testid="stHeader"] {
  background: transparent !important;
  height: 3.5rem !important;
  min-height: 3.5rem !important;
  visibility: visible !important;
  opacity: 1 !important;
  z-index: 999998 !important;
}
#MainMenu { visibility: hidden; }
footer { visibility: hidden; height: 0; }
[data-testid="stDecoration"] { display: none; }
[data-testid="stStatusWidget"] { visibility: hidden; }

[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"],
[data-testid="stExpandSidebarButton"] {
  visibility: visible !important;
  display: flex !important;
  opacity: 1 !important;
  position: fixed !important;
  top: 0.65rem !important;
  left: 0.65rem !important;
  z-index: 999999 !important;
  pointer-events: auto !important;
}
[data-testid="stSidebarCollapsedControl"] button,
[data-testid="collapsedControl"] button,
[data-testid="stHeader"] button[kind="header"],
[data-testid="stHeader"] button[data-testid="stBaseButton-headerNoPadding"] {
  visibility: visible !important;
  opacity: 1 !important;
  color: #ececec !important;
  background: #2f2f2f !important;
  border: 1px solid #555 !important;
  border-radius: 8px !important;
  width: 2.4rem !important;
  height: 2.4rem !important;
}

.block-container {
  padding-top: 1.25rem !important;
  padding-bottom: 2rem !important;
  padding-left: 2rem !important;
  padding-right: 2rem !important;
  max-width: 768px !important;
  margin-left: auto !important;
  margin-right: auto !important;
}

section[data-testid="stSidebar"] {
  background: #171717 !important;
  border-right: 1px solid #2f2f2f !important;
  min-width: 280px !important;
}
section[data-testid="stSidebar"] > div {
  background: #171717 !important;
  padding-top: 1rem !important;
}
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
section[data-testid="stSidebar"] label { color: #c5c5c5 !important; }
section[data-testid="stSidebar"] .stButton button {
  background: #212121 !important;
  color: #ececec !important;
  border: 1px solid #3a3a3a !important;
  border-radius: 10px !important;
  justify-content: flex-start !important;
  text-align: left !important;
  padding: 0.65rem 0.9rem !important;
  font-size: 0.95rem !important;
  white-space: normal !important;
  height: auto !important;
  line-height: 1.35 !important;
}
section[data-testid="stSidebar"] .stButton button:hover {
  background: #2a2a2a !important;
  border-color: #555 !important;
  color: #fff !important;
}
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] > div:first-child .stButton button {
  background: #2f2f2f !important;
  border-color: #2f2f2f !important;
}
.sidebar-caption {
  color: #8e8e8e; font-size: 0.82rem; margin: 1.1rem 0 0.45rem;
  text-transform: uppercase; letter-spacing: 0.06em;
}
.sidebar-foot { color: #6a6a6a; font-size: 0.78rem; line-height: 1.45; margin-top: 1.2rem; }

[data-testid="stChatMessage"] { background: transparent !important; border: none !important; padding: 0.55rem 0 !important; }
[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] p,
[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] li {
  color: #e8e8e8 !important; font-size: 1.08rem !important; line-height: 1.7 !important;
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
  background: #2f2f2f !important; border-radius: 18px !important;
  padding: 0.85rem 1rem !important; margin: 0.4rem 0 !important;
}

div[data-testid="stForm"] {
  border: 1px solid #3a3a3a !important; background: #2f2f2f !important;
  border-radius: 999px !important; padding: 0.28rem 0.4rem 0.28rem 0.35rem !important;
  margin: 0.35rem 0 0.85rem !important;
}
div[data-testid="stForm"] [data-testid="stHorizontalBlock"] { align-items: center !important; gap: 0.2rem !important; }
div[data-testid="stForm"] [data-testid="stTextInput"] label { display: none !important; }
div[data-testid="stForm"] [data-testid="stTextInput"] input {
  background: transparent !important; border: none !important; box-shadow: none !important;
  color: #fff !important; font-size: 1.1rem !important;
  padding: 0.95rem 0.55rem 0.95rem 1.05rem !important; caret-color: #fff;
}
div[data-testid="stForm"] [data-testid="stTextInput"] input::placeholder { color: #8e8e8e !important; }
div[data-testid="stForm"] [data-testid="InputInstructions"],
div[data-testid="stForm"] [data-testid="stTextInput"] [data-testid="InputInstructions"] { display: none !important; }
div[data-testid="stForm"] [data-testid="stTextInput"] > div,
div[data-testid="stForm"] [data-testid="stTextInput"] > div > div,
div[data-testid="stForm"] [data-baseweb="input"] {
  border: none !important; background: transparent !important; box-shadow: none !important;
}
div[data-testid="stForm"] .stFormSubmitButton button {
  background: #fff !important; color: #0a0a0a !important; border: none !important;
  border-radius: 999px !important; width: 44px !important; height: 44px !important;
  min-width: 44px !important; min-height: 44px !important; padding: 0 !important;
  font-size: 1.25rem !important; font-weight: 600 !important; box-shadow: none !important;
}
div[data-testid="stForm"] .stFormSubmitButton button:hover { background: #e8e8e8 !important; }

div[data-testid="stButton"] button {
  background: transparent !important; color: #d6d6d6 !important;
  border: 1px solid #3a3a3a !important; border-radius: 999px !important;
  padding: 0.55rem 1rem !important; font-size: 0.95rem !important; box-shadow: none !important;
}
.hero-wrap {
  min-height: 42vh;
  display: flex;
  flex-direction: column;
  justify-content: flex-end;
  padding: 4rem 0 0.25rem;
}
.hero-title {
  color: #fff;
  font-size: 2rem;
  font-weight: 600;
  letter-spacing: -0.02em;
  margin: 0;
  line-height: 1.35;
  text-align: center;
}
.api-hint { color: #8e8e8e; font-size: 0.85rem; margin-top: 0.35rem; }
.faq-hit { color: #7a7a7a; font-size: 0.85rem; margin-top: 0.55rem; }
.chat-area { min-height: 20vh; }
</style>
"""


def _init_state() -> None:
    if "messages" not in st.session_state:
        st.session_state.messages = []
    elif (
        len(st.session_state.messages) == 1
        and st.session_state.messages[0].get("role") == "assistant"
        and st.session_state.messages[0].get("content") == OPENING_MESSAGE
    ):
        st.session_state.messages = []
    if "busy" not in st.session_state:
        st.session_state.busy = False
    if "last_faq_hits" not in st.session_state:
        st.session_state.last_faq_hits = []
    if "last_safety" not in st.session_state:
        st.session_state.last_safety = None
    if "last_domain_label" not in st.session_state:
        st.session_state.last_domain_label = None
    if "pending_question" not in st.session_state:
        st.session_state.pending_question = None
    if "pending_stream" not in st.session_state:
        st.session_state.pending_stream = None
    if "school_slots" not in st.session_state:
        st.session_state.school_slots = SchoolSlots().to_dict()
    if "last_shortlist_ids" not in st.session_state:
        st.session_state.last_shortlist_ids = []
    if "last_shortlist_markdown" not in st.session_state:
        st.session_state.last_shortlist_markdown = None


def _trim_history(messages: list[dict]) -> list[dict]:
    keep = MAX_HISTORY * 2
    if len(messages) > keep:
        return messages[-keep:]
    return messages


def _build_api_messages(
    prior_messages: list[dict],
    user_text: str,
    *,
    domain: str | None = None,
    extra_system: str = "",
    faq_hits: list[dict] | None = None,
) -> list[dict]:
    faq_block = format_faq_context(faq_hits or [])
    system_content = SYSTEM_PROMPT + build_domain_instruction(domain) + extra_system
    user_payload = user_text if not faq_block else f"{user_text}\n\n{faq_block}"

    api_messages: list[dict] = [{"role": "system", "content": system_content}]
    for m in prior_messages:
        if m["role"] == "assistant" and m.get("safety"):
            continue
        if m["role"] == "assistant" and m["content"] == OPENING_MESSAGE:
            continue
        if m["role"] in ("user", "assistant"):
            api_messages.append({"role": m["role"], "content": m["content"]})

    body = api_messages[1:]
    keep = MAX_HISTORY * 2
    if len(body) > keep:
        body = body[-keep:]
    api_messages = [api_messages[0]] + body
    api_messages.append({"role": "user", "content": user_payload})
    return api_messages


def _append_assistant(
    content: str,
    *,
    safety: str | None = None,
    domain_label: str | None = None,
    domain: str | None = None,
) -> None:
    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": content,
            "safety": safety,
            "domain_label": domain_label,
            "domain": domain,
        }
    )
    st.session_state.messages = _trim_history(st.session_state.messages)
    st.session_state.busy = False


def _finish_fixed(
    content: str,
    *,
    safety: str | None = None,
    domain_label: str | None = None,
    domain: str | None = None,
    clear_faq: bool = True,
) -> None:
    if clear_faq:
        st.session_state.last_faq_hits = []
    st.session_state.last_domain_label = domain_label
    if safety:
        st.session_state.last_safety = safety
    _append_assistant(
        content,
        safety=safety,
        domain_label=domain_label,
        domain=domain,
    )


def _set_stream_job(
    api_messages: list[dict],
    *,
    domain_label: str | None = None,
    domain: str | None = None,
) -> None:
    st.session_state.pending_stream = {
        "api_messages": api_messages,
        "domain_label": domain_label,
        "domain": domain,
    }


def _make_shortlist_reply(slots: SchoolSlots) -> str:
    programs = filter_programs(slots)
    focus = bool(slots.school_name)
    tiers = assign_tiers(
        programs,
        slots.strength_band,
        focus_school=focus,
        max_total=12 if focus else 6,
    )
    ctx = format_shortlist_context(
        tiers,
        slots_summary=slots_summary(slots),
        asked_major=slots.major_direction,
        focus_school=slots.school_name,
    )
    ids = shortlist_ids(tiers)
    st.session_state.last_shortlist_ids = ids
    st.session_state.last_shortlist_markdown = ctx
    append_event(
        "school_shortlist_shown",
        ids=ids,
        major=slots.major_direction,
        school=slots.school_name,
        count=len(ids),
    )
    # 结构化为主，减少幻觉；有 API 时仍可用 LLM 润色
    return ctx

def _handle_school(user_text: str, prior: list[dict], decision: RouteDecision) -> None:
    slots = SchoolSlots.from_dict(st.session_state.school_slots)
    slots = update_slots_from_text(user_text, slots)
    st.session_state.school_slots = slots.to_dict()

    # 复述
    if is_repeat_shortlist_request(user_text) and st.session_state.last_shortlist_markdown:
        _finish_fixed(
            st.session_state.last_shortlist_markdown,
            domain_label=decision.label,
            domain="school",
        )
        return

    # 对比
    if is_compare_request(user_text) or (
        "对比" in user_text and st.session_state.last_shortlist_ids
    ):
        items = resolve_compare_items(
            user_text,
            last_shortlist_ids=st.session_state.last_shortlist_ids,
        )
        if len(items) < 2 and st.session_state.last_shortlist_ids:
            items = get_by_ids(list(st.session_state.last_shortlist_ids)[:2])
        table = build_compare_table(items)
        append_event("school_compare_used", n=len(items))
        _finish_fixed(table, domain_label="域：择校｜对比", domain="school")
        return

    if not can_shortlist(slots) and not wants_default_shortlist(user_text):
        q = build_clarify_question(slots)
        _finish_fixed(q, domain_label=decision.label, domain="school")
        return

    if not can_shortlist(slots):
        _finish_fixed(
            build_clarify_question(slots),
            domain_label=decision.label,
            domain="school",
        )
        return

    ctx = _make_shortlist_reply(slots)
    # 有 Key 则流式润色；失败时 _render_stream_reply 回退 ctx
    if get_api_key():
        api_messages = _build_api_messages(
            prior,
            user_text,
            domain="school",
            extra_system=build_school_instruction(slots_summary(slots), ctx),
        )
        api_messages[-1]["content"] = f"{user_text}\n\n{ctx}"
        st.session_state.pending_stream = {
            "api_messages": api_messages,
            "domain_label": decision.label,
            "domain": "school",
            "fallback_markdown": ctx,
        }
    else:
        _finish_fixed(ctx, domain_label=decision.label, domain="school")


def handle_user_message(user_text: str) -> None:
    user_text = user_text.strip()
    if not user_text or st.session_state.busy:
        return

    st.session_state.busy = True
    st.session_state.pending_stream = None
    prior = list(st.session_state.messages)
    st.session_state.messages.append({"role": "user", "content": user_text})
    st.session_state.last_safety = None
    st.session_state.last_domain_label = None

    refusal = match_refusal(user_text)
    if refusal:
        _finish_fixed(
            refusal,
            safety="已拦截",
            domain_label="安全规则：已拦截",
            domain="safety",
        )
        return

    decision: RouteDecision = route_query(user_text)
    st.session_state.last_domain_label = decision.label
    st.session_state.messages[-1]["domain_label"] = decision.label
    append_event("domain_enter", domain=decision.domain, action=decision.action)

    if decision.action == "out_of_scope":
        _finish_fixed(
            OUT_OF_SCOPE_TRAINING_REPLY,
            domain_label=decision.label,
            domain="out_of_scope",
        )
        return

    if decision.action == "interview":
        append_event("link_pack_shown", pack="interview")
        _finish_fixed(
            build_interview_reply(),
            domain_label=decision.label,
            domain="interview",
        )
        return

    if decision.action == "tiaoji":
        append_event("link_pack_shown", pack="tiaoji")
        _finish_fixed(
            build_tiaoji_reply(),
            domain_label=decision.label,
            domain="tiaoji",
        )
        return

    if decision.action == "policy":
        hits = retrieve(user_text, top_k=3, domain="policy")
        st.session_state.last_faq_hits = [h.get("id", "") for h in hits if h.get("id")]
        if get_api_key():
            api_messages = _build_api_messages(
                prior,
                user_text,
                domain="policy",
                faq_hits=hits,
            )
            _set_stream_job(
                api_messages,
                domain_label=decision.label,
                domain="policy",
            )
        else:
            body = format_faq_context(hits) or (
                "暂未命中本地政策 FAQ。请以中国研究生招生信息网当年通知为准：https://yz.chsi.com.cn/"
            )
            _finish_fixed(body, domain_label=decision.label, domain="policy")
        return

    # school（默认）
    _handle_school(user_text, prior, decision)


def _render_stream_reply() -> None:
    job = st.session_state.get("pending_stream")
    if not job:
        return

    api_messages = job["api_messages"]
    domain_label = job.get("domain_label")
    domain = job.get("domain")
    # 择校：大模型失败时回退已生成的结构化短名单，避免只剩「服务不可用」
    fallback = job.get("fallback_markdown") or st.session_state.get(
        "last_shortlist_markdown"
    )

    with st.chat_message("assistant"):
        if domain_label:
            st.caption(str(domain_label))
        try:
            reply = st.write_stream(chat_stream(api_messages))
            if not isinstance(reply, str):
                reply = "".join(reply) if reply else ""
            reply = reply.strip() or "（模型未返回内容）"
        except LLMError as exc:
            print(f"[llm] {exc}")
            if fallback and domain == "school":
                reply = (
                    "（大模型暂时不可用，以下为示范库结构化短名单，未做口语润色）\n\n"
                    + str(fallback)
                )
            else:
                reply = USER_ERROR_LLM
            st.markdown(reply)
        except Exception as exc:  # noqa: BLE001
            print(f"[llm] {exc}")
            if fallback and domain == "school":
                reply = (
                    "（大模型暂时不可用，以下为示范库结构化短名单，未做口语润色）\n\n"
                    + str(fallback)
                )
            else:
                reply = USER_ERROR_LLM
            st.markdown(reply)

    st.session_state.pending_stream = None
    _append_assistant(reply, domain_label=domain_label, domain=domain)
    st.rerun()


def _reset_session() -> None:
    st.session_state.messages = []
    st.session_state.last_faq_hits = []
    st.session_state.last_safety = None
    st.session_state.last_domain_label = None
    st.session_state.busy = False
    st.session_state.pending_question = None
    st.session_state.pending_stream = None
    st.session_state.school_slots = SchoolSlots().to_dict()
    st.session_state.last_shortlist_ids = []
    st.session_state.last_shortlist_markdown = None


def _render_sidebar() -> None:
    with st.sidebar:
        if st.button("新聊天", key="new_chat", use_container_width=True):
            _reset_session()
            st.rerun()

        st.markdown('<div class="sidebar-caption">常见入口</div>', unsafe_allow_html=True)
        for idx, q in enumerate(QUICK_QUESTIONS):
            if st.button(
                q,
                key=f"faq_{idx}",
                disabled=st.session_state.busy,
                use_container_width=True,
            ):
                st.session_state.pending_question = q
                st.rerun()

        status = "已配置" if get_api_key() else "未检测到（结构化短名单仍可用）"
        st.markdown(
            f'<div class="sidebar-caption">设置</div>'
            f'<div class="api-hint">API Key：{status}</div>'
            f'<div class="sidebar-foot">{html.escape(DISCLAIMER)}</div>',
            unsafe_allow_html=True,
        )


def _render_input() -> None:
    with st.form("ask_form", clear_on_submit=True, border=False):
        c1, c2 = st.columns([12, 1], gap="small")
        with c1:
            text = st.text_input(
                "question",
                placeholder="有问题，尽管问（择校 / 对比 / 复试或调剂入口）",
                label_visibility="collapsed",
                disabled=st.session_state.busy,
            )
        with c2:
            submitted = st.form_submit_button("↑", disabled=st.session_state.busy)
        if submitted and text and text.strip():
            st.session_state.pending_question = text.strip()
            st.rerun()


def _find_prev_user(messages: list[dict], assistant_idx: int) -> dict | None:
    for j in range(assistant_idx - 1, -1, -1):
        if messages[j].get("role") == "user":
            return messages[j]
    return None


def _render_feedback(msg_idx: int, msg: dict, messages: list[dict]) -> None:
    if msg.get("role") != "assistant":
        return
    rated = msg.get("feedback")
    if rated in ("up", "down"):
        st.caption("已反馈：有帮助" if rated == "up" else "已反馈：需改进")
        return

    c1, c2, _ = st.columns([1, 1, 8])
    with c1:
        if st.button("有帮助", key=f"fb_up_{msg_idx}", disabled=st.session_state.busy):
            prev = _find_prev_user(messages, msg_idx)
            append_feedback(
                {
                    "rating": "up",
                    "question": (prev or {}).get("content", ""),
                    "answer": msg.get("content", ""),
                    "domain": msg.get("domain") or (prev or {}).get("domain"),
                    "domain_label": msg.get("domain_label")
                    or (prev or {}).get("domain_label"),
                    "safety": msg.get("safety"),
                    "faq_hits": list(st.session_state.get("last_faq_hits") or []),
                }
            )
            st.session_state.messages[msg_idx]["feedback"] = "up"
            st.rerun()
    with c2:
        if st.button("需改进", key=f"fb_down_{msg_idx}", disabled=st.session_state.busy):
            prev = _find_prev_user(messages, msg_idx)
            append_feedback(
                {
                    "rating": "down",
                    "question": (prev or {}).get("content", ""),
                    "answer": msg.get("content", ""),
                    "domain": msg.get("domain") or (prev or {}).get("domain"),
                    "domain_label": msg.get("domain_label")
                    or (prev or {}).get("domain_label"),
                    "safety": msg.get("safety"),
                    "faq_hits": list(st.session_state.get("last_faq_hits") or []),
                }
            )
            st.session_state.messages[msg_idx]["feedback"] = "down"
            st.rerun()


def _inject_sidebar_fab() -> None:
    components.html(
        """
<script>
(function () {
  const doc = window.parent.document;
  if (doc.getElementById("ky-sidebar-fab")) return;
  const fab = doc.createElement("button");
  fab.id = "ky-sidebar-fab";
  fab.type = "button";
  fab.title = "打开侧栏";
  fab.textContent = "☰";
  Object.assign(fab.style, {
    position: "fixed", top: "12px", left: "12px", zIndex: "2147483647",
    width: "40px", height: "40px", borderRadius: "8px", border: "1px solid #555",
    background: "#2f2f2f", color: "#fff", cursor: "pointer", fontSize: "20px",
    lineHeight: "38px", padding: "0", display: "none",
  });
  function clickExpand() {
    const sels = [
      '[data-testid="stSidebarCollapsedControl"] button',
      '[data-testid="collapsedControl"] button',
      '[data-testid="stHeader"] button',
    ];
    for (const sel of sels) {
      const nodes = doc.querySelectorAll(sel);
      for (const el of nodes) {
        if (el && typeof el.click === "function") { el.click(); return true; }
      }
    }
    return false;
  }
  fab.onclick = function (e) { e.preventDefault(); clickExpand(); };
  doc.body.appendChild(fab);
  function sidebarCollapsed() {
    const sb = doc.querySelector('section[data-testid="stSidebar"]');
    if (!sb) return true;
    const rect = sb.getBoundingClientRect();
    return rect.right < 24 || rect.width < 40;
  }
  setInterval(function () {
    fab.style.display = sidebarCollapsed() ? "block" : "none";
  }, 300);
})();
</script>
        """,
        height=0,
    )


def main() -> None:
    _init_state()
    if st.session_state.busy and not st.session_state.pending_stream:
        st.session_state.busy = False
    st.markdown(GROK_CSS, unsafe_allow_html=True)
    _inject_sidebar_fab()

    if st.session_state.pending_question:
        q = st.session_state.pending_question
        st.session_state.pending_question = None
        handle_user_message(q)
        if not st.session_state.pending_stream:
            st.rerun()

    _render_sidebar()

    only_opening = len(st.session_state.messages) == 0 and not st.session_state.pending_stream
    msgs = st.session_state.messages

    if only_opening:
        st.markdown(
            f'<div class="hero-wrap">'
            f'<div class="hero-title">{html.escape(PRODUCT_NAME)}：缩小范围，点开官网核对。</div>'
            f"</div>",
            unsafe_allow_html=True,
        )
        _render_input()
    else:
        st.markdown('<div class="chat-area">', unsafe_allow_html=True)
        for msg_idx, msg in enumerate(msgs):
            with st.chat_message(msg["role"]):
                if msg["role"] == "user" and msg.get("domain_label"):
                    st.caption(str(msg["domain_label"]))
                if msg["role"] == "assistant" and msg.get("safety"):
                    st.caption(f"安全规则：{msg['safety']}")
                elif msg["role"] == "assistant" and msg.get("domain_label"):
                    st.caption(str(msg["domain_label"]))
                st.markdown(msg["content"])
                if msg["role"] == "assistant":
                    _render_feedback(msg_idx, msg, msgs)

        if st.session_state.pending_stream:
            _render_stream_reply()
        st.markdown("</div>", unsafe_allow_html=True)
        _render_input()

        status_bits = []
        if st.session_state.last_safety:
            status_bits.append(f"安全规则：{st.session_state.last_safety}")
        if st.session_state.last_domain_label:
            status_bits.append(str(st.session_state.last_domain_label))
        if st.session_state.last_shortlist_ids:
            status_bits.append(
                "短名单：" + ", ".join(st.session_state.last_shortlist_ids[:6])
            )
        if st.session_state.last_faq_hits:
            status_bits.append("参考 FAQ：" + ", ".join(st.session_state.last_faq_hits))
        if status_bits:
            st.markdown(
                f'<div class="faq-hit">{" ｜ ".join(status_bits)}</div>',
                unsafe_allow_html=True,
            )

        components.html(
            "<script>window.parent.document.querySelector('section.main').scrollTo("
            "{top: 99999, behavior: 'smooth'});</script>",
            height=0,
        )


if __name__ == "__main__":
    main()
