"""ตัวควบคุมการสนทนา — สลับเทิร์นระหว่างนักเทคนิค vs นักปัจจัยพื้นฐาน"""

from __future__ import annotations

from collections.abc import Iterator

from agents import TradingAgent
from market_data import MarketBrief, format_market_brief
from prompts import FUNDAMENTAL_PROMPT, TECHNICAL_PROMPT


def build_agents(model: str = "anthropic/claude-sonnet-4.5") -> tuple[TradingAgent, TradingAgent]:
    ta = TradingAgent(name="นักเทคนิค", system_prompt=TECHNICAL_PROMPT, model=model)
    fa = TradingAgent(
        name="นักปัจจัยพื้นฐาน", system_prompt=FUNDAMENTAL_PROMPT, model=model
    )
    return ta, fa


def run_conversation(
    ticker: str,
    num_turns: int = 6,
    model: str = "anthropic/claude-sonnet-4.5",
) -> Iterator[tuple[str, str, MarketBrief]]:
    """Generator ที่ยิลด์ (speaker, message, brief) ทีละเทิร์น

    เริ่มที่นักเทคนิคก่อน (ดูราคา) แล้วสลับกับนักปัจจัยพื้นฐาน
    """
    brief = format_market_brief(ticker)
    ta, fa = build_agents(model=model)
    agents = [ta, fa]
    transcript: list[dict] = []

    for i in range(num_turns):
        speaker = agents[i % 2]
        reply = speaker.respond(brief.text, transcript)
        transcript.append({"speaker": speaker.name, "text": reply})
        yield speaker.name, reply, brief
