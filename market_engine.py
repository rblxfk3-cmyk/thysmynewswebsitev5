# market_engine.py
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List
import httpx

MYT = timezone(timedelta(hours=8))

def get_myt_session(dt_myt: datetime) -> Dict[str, str]:
    hour = dt_myt.hour
    if 8 <= hour < 15:
        return {"code": "ASIA", "label": "Sesi Asia (Tokyo/SG)", "volatility_hint": "Rendah–Sederhana"}
    elif 15 <= hour < 20:
        return {"code": "LONDON", "label": "Sesi London (Killzone Awal)", "volatility_hint": "Tinggi"}
    elif 20 <= hour <= 23:
        return {"code": "NY_OVERLAP", "label": "London–New York Overlap", "volatility_hint": "Sangat Tinggi"}
    else:
        return {"code": "NY_LATE", "label": "Sesi Lewat NY / Rollover", "volatility_hint": "Sederhana"}

def compute_xau_bias(actual: float | None, forecast: float | None, previous: float | None, usd_inverse: bool = True) -> Dict[str, Any]:
    """
    Aturan telus (bukan arahan entry):
    Jika data USD lebih kuat daripada jangkaan (actual > forecast), lazimnya menekan XAUUSD (Bearish XAU).
    """
    if forecast is None or previous is None:
        return {"phase": "UNKNOWN", "bias": "NEUTRAL", "score": 0, "reason": "Data ramalan tidak lengkap."}

    if actual is None:
        diff = forecast - previous
        direction = "BULLISH XAU" if (diff < 0 and usd_inverse) else ("BEARISH XAU" if (diff > 0 and usd_inverse) else "NEUTRAL")
        return {
            "phase": "BEFORE",
            "bias": direction,
            "score": 1 if direction == "BULLISH XAU" else (-1 if direction == "BEARISH XAU" else 0),
            "reason": f"Jangkaan ({forecast}) berbanding Sebelumnya ({previous})."
        }

    surprise = actual - forecast
    if abs(surprise) < 1e-9:
        return {"phase": "AFTER", "bias": "NEUTRAL", "score": 0, "reason": "Actual menepati jangkaan pasaran."}

    bullish_xau = (surprise < 0) if usd_inverse else (surprise > 0)
    return {
        "phase": "AFTER",
        "bias": "BULLISH XAU" if bullish_xau else "BEARISH XAU",
        "score": 2 if bullish_xau else -2,
        "reason": f"Kejutan data: Actual {actual} vs Forecast {forecast}."
    }

async def fetch_gdelt_gold_news(live_enabled: bool) -> Dict[str, Any]:
    now_myt = datetime.now(MYT)
    if not live_enabled:
        return {"status": "unavailable", "source": "GDELT", "updated_myt": now_myt.isoformat(), "items": []}

    url = "https://api.gdeltproject.org/api/v2/doc/doc"
    params = {
        "query": '(gold OR XAUUSD OR "Federal Reserve" OR FOMC OR inflation OR treasury) sourcelang:english',
        "mode": "ArtList",
        "maxrecords": 15,
        "format": "json",
        "sort": "DateDesc",
    }
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
            articles = data.get("articles", [])
            items: List[Dict[str, Any]] = []
            for art in articles:
                title = art.get("title", "").strip()
                cat = _categorize_headline_bm(title)
                items.append({
                    "title": title,
                    "url": art.get("url", ""),
                    "domain": art.get("domain", ""),
                    "seen_myt": now_myt.strftime("%H:%M MYT"),
                    "category_bm": cat,
                })
            return {"status": "ok", "source": "GDELT (Masa Dikesan)", "updated_myt": now_myt.isoformat(), "items": items}
    except Exception as exc:
        return {"status": "stale_or_error", "source": "GDELT", "error": str(exc), "updated_myt": now_myt.isoformat(), "items": []}

def _categorize_headline_bm(title: str) -> str:
    t = title.lower()
    if any(k in t for k in ["fed", "powell", "fomc", "rate", "interest", "cpi", "inflation", "payroll"]):
        return "Dasar Monetari & Makro AS"
    if any(k in t for k in ["war", "sanction", "conflict", "missile", "tariff", "crisis"]):
        return "Geopolitik & Safe-Haven"
    if any(k in t for k in ["yield", "treasury", "bond", "dollar", "dxy"]):
        return "Hasil Bon & Dolar AS"
    return "Pasaran Global & Komoditi"
