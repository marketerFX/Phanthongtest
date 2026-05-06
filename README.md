# บอทเอเจนต์ 2 ตัวคุยกันเรื่องเทรดหุ้น/ทอง

ระบบ multi-agent ที่มี AI 2 ตัวพูดคุยถกเถียงกันเป็นภาษาไทย เกี่ยวกับการเทรดหุ้นและทองคำ
โดยอ้างอิงข้อมูลราคาจริงจาก yfinance ใช้ **OpenRouter** เป็น backend
จึงเลือกได้หลายโมเดล (Claude, GPT, Gemini, ฯลฯ)

- **นักเทคนิค (TA)** — วิเคราะห์จากกราฟ, RSI, MACD, MA, Bollinger Bands
- **นักปัจจัยพื้นฐาน (FA)** — วิเคราะห์จาก P/E, EPS, ROE, สำหรับทองดูที่ macro context

## วิธีติดตั้ง

```bash
pip install -r requirements.txt
cp .env.example .env
# แก้ .env ใส่ OPENROUTER_API_KEY ของคุณ (สมัครที่ openrouter.ai)
```

## วิธีรัน

```bash
streamlit run app.py
```

แล้วเปิด browser ไปที่ URL ที่แสดง (โดยปกติคือ `http://localhost:8501`)

## โมเดลที่เลือกได้

UI มี preset ให้เลือก:
- `anthropic/claude-sonnet-4.5` (default — สมดุลที่สุด)
- `anthropic/claude-opus-4.5` (ฉลาดสุดของ Claude)
- `openai/gpt-4o`, `openai/gpt-4o-mini`
- `google/gemini-2.5-pro`, `google/gemini-2.5-flash`
- หรือพิมพ์ ID อื่นเองจาก [openrouter.ai/models](https://openrouter.ai/models)

> หมายเหตุ: ID โมเดลของ OpenRouter อาจเปลี่ยนตามที่ผู้ให้บริการ release รุ่นใหม่
> ถ้า preset ไหนใช้ไม่ได้ ลองเช็คชื่อล่าสุดที่หน้า openrouter.ai/models

## ตัวอย่าง ticker

| ประเภท | ตัวอย่าง |
|---|---|
| หุ้นไทย | `PTT.BK`, `AOT.BK`, `KBANK.BK`, `CPALL.BK`, `ADVANC.BK` |
| หุ้นสหรัฐ | `AAPL`, `NVDA`, `MSFT`, `GOOGL`, `TSLA` |
| ทองคำ | `GC=F` (ฟิวเจอร์ส), `GLD` (ETF), `IAU` (ETF) |

## ทดสอบโมดูลแยก

```bash
# ดูว่าดึงข้อมูลตลาดได้ถูกต้องไหม
python market_data.py PTT.BK
python market_data.py GC=F
```

## โครงสร้างโปรเจกต์

```
.
├── app.py              # Streamlit UI
├── conversation.py     # orchestrator สลับเทิร์น
├── agents.py           # TradingAgent (OpenAI SDK ชี้ที่ OpenRouter)
├── market_data.py      # yfinance helpers + indicators
├── prompts.py          # system prompts ภาษาไทย
├── requirements.txt
└── .env.example
```

## tip: ให้บอทสองตัวใช้คนละโมเดล

ปัจจุบัน UI ใช้โมเดลเดียวกันสำหรับทั้งคู่ ถ้าอยากให้ TA ใช้ GPT
และ FA ใช้ Claude (เพื่อความหลากหลายของมุมมอง) แก้ที่ `conversation.py`:

```python
ta = TradingAgent(name="นักเทคนิค", system_prompt=TECHNICAL_PROMPT, model="openai/gpt-4o")
fa = TradingAgent(name="นักปัจจัยพื้นฐาน", system_prompt=FUNDAMENTAL_PROMPT, model="anthropic/claude-sonnet-4.5")
```

## คำเตือน

ระบบนี้สร้างขึ้นเพื่อการ **ศึกษาและทดลองเชิงเทคนิคเท่านั้น** บทสนทนาของบอทไม่ใช่
คำแนะนำการลงทุน การลงทุนมีความเสี่ยง ผู้ลงทุนควรศึกษาข้อมูลและตัดสินใจด้วยตนเอง
