"""TradingAgent — ห่อ OpenRouter (OpenAI-compatible API) call สำหรับบอทแต่ละตัว

ใช้ OpenAI SDK ชี้ไปที่ OpenRouter เพื่อให้เลือกได้หลายโมเดลในแอปเดียว
(Claude, GPT, Gemini ฯลฯ)
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

from openai import OpenAI


def _make_client() -> OpenAI:
    return OpenAI(
        api_key=os.getenv("OPENROUTER_API_KEY"),
        base_url="https://openrouter.ai/api/v1",
        default_headers={
            "HTTP-Referer": os.getenv("OPENROUTER_REFERER", "http://localhost"),
            "X-Title": "TA-vs-FA Trading Bot",
        },
    )


@dataclass
class TradingAgent:
    name: str
    system_prompt: str
    model: str = "anthropic/claude-sonnet-4.5"
    max_tokens: int = 1024
    client: OpenAI = field(default_factory=_make_client)

    def respond(self, market_brief: str, transcript: list[dict]) -> str:
        """สร้างคำตอบรอบถัดไปของบอทตัวนี้

        - market_brief: ข้อความสรุปข้อมูลตลาด
        - transcript: ลิสต์ของ {"speaker": str, "text": str} ตามลำดับ
        """
        if transcript:
            convo = "\n\n".join(
                f"[{turn['speaker']}]: {turn['text']}" for turn in transcript
            )
            user_content = (
                f"ข้อมูลตลาด:\n\n{market_brief}\n\n"
                f"---\n\nบทสนทนาที่ผ่านมา:\n\n{convo}\n\n"
                f"---\n\nกรุณาตอบในนามของ \"{self.name}\" "
                f"ต่อจากบทสนทนา (3-6 บรรทัด ภาษาไทย)"
            )
        else:
            user_content = (
                f"ข้อมูลตลาด:\n\n{market_brief}\n\n"
                f"---\n\nกรุณาเปิดบทสนทนาในนามของ \"{self.name}\" "
                f"ด้วยมุมมองเริ่มต้นต่อสินทรัพย์นี้ (3-6 บรรทัด ภาษาไทย)"
            )

        response = self.client.chat.completions.create(
            model=self.model,
            max_tokens=self.max_tokens,
            messages=[
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": user_content},
            ],
        )
        return (response.choices[0].message.content or "").strip()
