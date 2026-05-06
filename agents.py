"""TradingAgent — ห่อ Claude API call สำหรับบอทแต่ละตัว"""

from __future__ import annotations

from dataclasses import dataclass, field

import anthropic


@dataclass
class TradingAgent:
    name: str
    system_prompt: str
    model: str = "claude-opus-4-7"
    max_tokens: int = 1024
    client: anthropic.Anthropic = field(default_factory=anthropic.Anthropic)

    def respond(self, market_brief: str, transcript: list[dict]) -> str:
        """สร้างคำตอบรอบถัดไปของบอทตัวนี้

        - market_brief: ข้อความสรุปข้อมูลตลาด (คงที่ตลอดเซสชัน — ใช้ prompt caching)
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

        response = self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=[
                {
                    "type": "text",
                    "text": self.system_prompt,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=[{"role": "user", "content": user_content}],
        )

        for block in response.content:
            if block.type == "text":
                return block.text.strip()
        return ""
