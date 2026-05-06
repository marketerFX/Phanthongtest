# บอทเอเจนต์ 2 ตัวคุยกันเรื่องเทรดหุ้น/ทอง

ระบบ multi-agent ที่มี AI 2 ตัวพูดคุยถกเถียงกันเป็นภาษาไทย เกี่ยวกับการเทรดหุ้นและทองคำ
โดยอ้างอิงข้อมูลราคาจริงจาก yfinance

- **นักเทคนิค (TA)** — วิเคราะห์จากกราฟ, RSI, MACD, MA, Bollinger Bands
- **นักปัจจัยพื้นฐาน (FA)** — วิเคราะห์จาก P/E, EPS, ROE, สำหรับทองดูที่ macro context

## วิธีติดตั้ง

```bash
pip install -r requirements.txt
cp .env.example .env
# แก้ .env ใส่ ANTHROPIC_API_KEY ของคุณ
```

## วิธีรัน

```bash
streamlit run app.py
```

แล้วเปิด browser ไปที่ URL ที่แสดง (โดยปกติคือ `http://localhost:8501`)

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
├── agents.py           # TradingAgent (Claude API call + prompt caching)
├── market_data.py      # yfinance helpers + indicators
├── prompts.py          # system prompts ภาษาไทย
├── requirements.txt
└── .env.example
```

## คำเตือน

ระบบนี้สร้างขึ้นเพื่อการ **ศึกษาและทดลองเชิงเทคนิคเท่านั้น** บทสนทนาของบอทไม่ใช่
คำแนะนำการลงทุน การลงทุนมีความเสี่ยง ผู้ลงทุนควรศึกษาข้อมูลและตัดสินใจด้วยตนเอง
