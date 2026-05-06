"""ดึงข้อมูลตลาดจาก yfinance และคำนวณ indicators สำหรับใช้เป็น context ของบอท"""

from __future__ import annotations

import math
from dataclasses import dataclass

import pandas as pd
import yfinance as yf


@dataclass
class MarketBrief:
    ticker: str
    asset_name: str
    technical: dict
    fundamentals: dict
    text: str


def fetch_history(ticker: str, period: str = "6mo") -> pd.DataFrame:
    df = yf.Ticker(ticker).history(period=period, auto_adjust=True)
    if df.empty:
        raise ValueError(f"ไม่พบข้อมูลราคาของ '{ticker}' กรุณาตรวจสอบสัญลักษณ์อีกครั้ง")
    return df


def _rsi(series: pd.Series, period: int = 14) -> float:
    delta = series.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = gain / loss.replace(0, float("nan"))
    rsi = 100 - (100 / (1 + rs))
    val = rsi.iloc[-1]
    return float(val) if not math.isnan(val) else float("nan")


def _macd(series: pd.Series) -> tuple[float, float, float]:
    ema12 = series.ewm(span=12, adjust=False).mean()
    ema26 = series.ewm(span=26, adjust=False).mean()
    macd_line = ema12 - ema26
    signal = macd_line.ewm(span=9, adjust=False).mean()
    hist = macd_line - signal
    return float(macd_line.iloc[-1]), float(signal.iloc[-1]), float(hist.iloc[-1])


def _pct_change(series: pd.Series, periods: int) -> float:
    if len(series) <= periods:
        return float("nan")
    return float((series.iloc[-1] / series.iloc[-1 - periods] - 1) * 100)


def compute_technical(df: pd.DataFrame) -> dict:
    close = df["Close"]
    sma20 = float(close.rolling(20).mean().iloc[-1])
    sma50 = float(close.rolling(50).mean().iloc[-1]) if len(close) >= 50 else float("nan")
    rsi14 = _rsi(close, 14)
    macd_v, macd_signal, macd_hist = _macd(close)

    bb_mid = close.rolling(20).mean()
    bb_std = close.rolling(20).std()
    bb_upper = float((bb_mid + 2 * bb_std).iloc[-1])
    bb_lower = float((bb_mid - 2 * bb_std).iloc[-1])

    last = float(close.iloc[-1])
    high_30 = float(close.tail(30).max())
    low_30 = float(close.tail(30).min())

    return {
        "last_close": last,
        "sma20": sma20,
        "sma50": sma50,
        "rsi14": rsi14,
        "macd": macd_v,
        "macd_signal": macd_signal,
        "macd_hist": macd_hist,
        "bb_upper": bb_upper,
        "bb_lower": bb_lower,
        "resistance_30d": high_30,
        "support_30d": low_30,
        "pct_1d": _pct_change(close, 1),
        "pct_1w": _pct_change(close, 5),
        "pct_1m": _pct_change(close, 21),
    }


def fetch_fundamentals(ticker: str) -> dict:
    """ดึง fundamentals จาก yfinance เท่าที่มี — ทองคำส่วนใหญ่จะว่าง"""
    try:
        info = yf.Ticker(ticker).info or {}
    except Exception:
        info = {}

    keys = [
        "shortName",
        "longName",
        "sector",
        "industry",
        "trailingPE",
        "forwardPE",
        "trailingEps",
        "marketCap",
        "dividendYield",
        "returnOnEquity",
        "profitMargins",
        "currency",
    ]
    return {k: info.get(k) for k in keys}


def _fmt_num(x, suffix: str = "", digits: int = 2) -> str:
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "ไม่มีข้อมูล"
    if isinstance(x, (int, float)):
        if abs(x) >= 1e12:
            return f"{x/1e12:,.{digits}f} ล้านล้าน{suffix}"
        if abs(x) >= 1e9:
            return f"{x/1e9:,.{digits}f} พันล้าน{suffix}"
        if abs(x) >= 1e6:
            return f"{x/1e6:,.{digits}f} ล้าน{suffix}"
        return f"{x:,.{digits}f}{suffix}"
    return str(x)


def format_market_brief(ticker: str) -> MarketBrief:
    df = fetch_history(ticker)
    tech = compute_technical(df)
    fund = fetch_fundamentals(ticker)

    asset_name = fund.get("shortName") or fund.get("longName") or ticker
    currency = fund.get("currency") or ""

    lines = [
        f"## สรุปข้อมูลตลาด: {asset_name} ({ticker})",
        "",
        "### ข้อมูลเทคนิค (Technical)",
        f"- ราคาปิดล่าสุด: {_fmt_num(tech['last_close'])} {currency}",
        f"- เปลี่ยนแปลง 1 วัน: {_fmt_num(tech['pct_1d'], '%')}",
        f"- เปลี่ยนแปลง 1 สัปดาห์: {_fmt_num(tech['pct_1w'], '%')}",
        f"- เปลี่ยนแปลง 1 เดือน: {_fmt_num(tech['pct_1m'], '%')}",
        f"- SMA20 / SMA50: {_fmt_num(tech['sma20'])} / {_fmt_num(tech['sma50'])}",
        f"- RSI(14): {_fmt_num(tech['rsi14'])}",
        f"- MACD / Signal / Hist: {_fmt_num(tech['macd'], digits=3)} / "
        f"{_fmt_num(tech['macd_signal'], digits=3)} / {_fmt_num(tech['macd_hist'], digits=3)}",
        f"- Bollinger Bands (20,2): {_fmt_num(tech['bb_lower'])} – {_fmt_num(tech['bb_upper'])}",
        f"- High/Low 30 วัน: {_fmt_num(tech['resistance_30d'])} / {_fmt_num(tech['support_30d'])}",
        "",
        "### ข้อมูลปัจจัยพื้นฐาน (Fundamentals)",
    ]

    if any(fund.get(k) is not None for k in ("trailingPE", "trailingEps", "marketCap")):
        lines.extend([
            f"- Sector / Industry: {fund.get('sector') or '-'} / {fund.get('industry') or '-'}",
            f"- P/E (trailing/forward): {_fmt_num(fund.get('trailingPE'))} / "
            f"{_fmt_num(fund.get('forwardPE'))}",
            f"- EPS (trailing): {_fmt_num(fund.get('trailingEps'))}",
            f"- Market Cap: {_fmt_num(fund.get('marketCap'))} {currency}",
            f"- Dividend Yield: {_fmt_num((fund.get('dividendYield') or 0) * 100, '%')}",
            f"- ROE: {_fmt_num((fund.get('returnOnEquity') or 0) * 100, '%')}",
            f"- Profit Margin: {_fmt_num((fund.get('profitMargins') or 0) * 100, '%')}",
        ])
    else:
        lines.append(
            "- (สินทรัพย์นี้ไม่มีข้อมูลงบการเงินใน yfinance — เช่น สัญญาทองคำหรือ ETF "
            "ให้พิจารณาจากบริบทเศรษฐกิจมหภาคแทน เช่น อัตราดอกเบี้ย, ค่าเงิน USD, เงินเฟ้อ)"
        )

    return MarketBrief(
        ticker=ticker,
        asset_name=asset_name,
        technical=tech,
        fundamentals=fund,
        text="\n".join(lines),
    )


if __name__ == "__main__":
    import sys

    sym = sys.argv[1] if len(sys.argv) > 1 else "PTT.BK"
    print(format_market_brief(sym).text)
