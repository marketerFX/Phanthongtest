"""Streamlit UI — หน้า chat ให้บอท 2 ตัวคุยกันเรื่องเทรดหุ้น/ทอง"""

from __future__ import annotations

import os

import streamlit as st
from dotenv import load_dotenv

from conversation import run_conversation
from prompts import DISCLAIMER

load_dotenv()

st.set_page_config(page_title="บอทเทรด TA vs FA", page_icon="💬", layout="wide")

ASSET_PRESETS = {
    "หุ้นไทย": ["PTT.BK", "AOT.BK", "KBANK.BK", "CPALL.BK", "ADVANC.BK"],
    "หุ้นสหรัฐ": ["AAPL", "NVDA", "MSFT", "GOOGL", "TSLA"],
    "ทองคำ": ["GC=F", "GLD", "IAU"],
}

st.title("💬 บอทเอเจนต์ 2 ตัวคุยกันเรื่องเทรด")
st.caption("นักเทคนิค (TA) vs นักปัจจัยพื้นฐาน (FA) — ภาษาไทย ใช้ข้อมูลตลาดจริง")

with st.sidebar:
    st.header("ตั้งค่าบทสนทนา")

    asset_type = st.selectbox("ประเภทสินทรัพย์", list(ASSET_PRESETS.keys()))
    preset_options = ASSET_PRESETS[asset_type] + ["(พิมพ์เอง)"]
    chosen = st.selectbox("เลือก ticker", preset_options)

    if chosen == "(พิมพ์เอง)":
        ticker = st.text_input("ใส่ ticker", value="")
    else:
        ticker = chosen

    num_turns = st.slider("จำนวนเทิร์นสนทนา", min_value=4, max_value=10, value=6)

    MODEL_PRESETS = [
        "anthropic/claude-sonnet-4.5",
        "anthropic/claude-opus-4.5",
        "openai/gpt-4o",
        "openai/gpt-4o-mini",
        "google/gemini-2.5-pro",
        "google/gemini-2.5-flash",
        "(พิมพ์เอง)",
    ]
    model_choice = st.selectbox(
        "โมเดล (OpenRouter)",
        MODEL_PRESETS,
        index=0,
        help="ดู ID โมเดลทั้งหมดที่ openrouter.ai/models",
    )
    if model_choice == "(พิมพ์เอง)":
        model = st.text_input("ใส่ model ID", value="anthropic/claude-sonnet-4.5")
    else:
        model = model_choice

    start = st.button("🚀 เริ่มสนทนา", type="primary", use_container_width=True)

    st.divider()
    if not os.getenv("OPENROUTER_API_KEY"):
        st.error("ยังไม่ได้ตั้ง OPENROUTER_API_KEY (ใส่ในไฟล์ .env)")

# Main area
if start:
    if not ticker.strip():
        st.error("กรุณาระบุ ticker ก่อนเริ่มสนทนา")
        st.stop()

    if not os.getenv("OPENROUTER_API_KEY"):
        st.error("ไม่พบ OPENROUTER_API_KEY — ใส่ในไฟล์ .env แล้วรันใหม่")
        st.stop()

    try:
        with st.spinner(f"กำลังดึงข้อมูลตลาดของ {ticker}..."):
            stream = run_conversation(ticker.strip(), num_turns=num_turns, model=model)
            speaker, reply, brief = next(stream)
    except ValueError as e:
        st.error(str(e))
        st.stop()
    except Exception as e:
        st.error(f"เกิดข้อผิดพลาด: {e}")
        st.stop()

    with st.expander("📊 ข้อมูลตลาดที่บอททั้งสองใช้ร่วมกัน", expanded=False):
        st.markdown(brief.text)

    st.subheader(f"บทสนทนาเกี่ยวกับ {brief.asset_name}")

    avatars = {"นักเทคนิค": "📈", "นักปัจจัยพื้นฐาน": "📚"}

    with st.chat_message(speaker, avatar=avatars.get(speaker)):
        st.markdown(f"**{speaker}**\n\n{reply}")

    for speaker, reply, _ in stream:
        with st.chat_message(speaker, avatar=avatars.get(speaker)):
            st.markdown(f"**{speaker}**\n\n{reply}")

    st.success("จบบทสนทนา")
    st.info(DISCLAIMER)
else:
    st.info(
        "👈 เลือกสินทรัพย์ที่ sidebar แล้วกด **เริ่มสนทนา** "
        "บอท 2 ตัวจะถกกันโดยอ้างอิงข้อมูลจริงจาก yfinance"
    )
    st.caption(DISCLAIMER)
