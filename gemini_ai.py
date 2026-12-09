# gemini_ai.py
from typing import Dict, Any
import httpx
from config import get_settings

AI_STATUS = {"configured": False, "connected": False, "last_error": None}

def rule_based_guide_bm(question: str, snapshot: Dict[str, Any]) -> str:
    session = snapshot.get("session", {}).get("label", "Sesi Semasa")
    bias = snapshot.get("headline_bias", "NEUTRAL")
    vol = snapshot.get("volatility_score", 50)
    return (
        f"[Panduan Aturan THYSMY · Mod Tanpa AI]\n"
        f"• Konteks Sesi: {session} | Skor Volatiliti: {vol}/100.\n"
        f"• Bias Makro Semasa: {bias} (berdasarkan perbandingan data aktual/ramalan, bukan isyarat entry).\n"
        f"• Cadangan Pengurusan Risiko: Semak spread broker, elakkan masuk posisi 2–5 minit tepat sebelum berita berimpak tinggi, "
        f"dan pastikan saiz lot selari dengan had kerugian harian anda."
    )

async def ask_thysmy_bm(question: str, snapshot: Dict[str, Any]) -> Dict[str, Any]:
    settings = get_settings()
    AI_STATUS["configured"] = bool(settings.gemini_api_key)

    if not settings.gemini_api_key:
        return {"mode": "rule_fallback", "answer": rule_based_guide_bm(question, snapshot)}

    prompt = (
        "Anda ialah penganalisis fundamental XAUUSD dalam Bahasa Melayu untuk THYSMY News Intelligence. "
        "Jawab ringkas, objektif, berpandukan snapshot pasaran berikut sahaja, dan JANGAN beri arahan buy/sell.\n\n"
        f"Snapshot Pasaran: {snapshot}\n"
        f"Soalan Pengguna: {question}"
    )
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent"

    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            res = await client.post(
                endpoint,
                params={"key": settings.gemini_api_key},
                json={"contents": [{"parts": [{"text": prompt}]}]},
            )
            res.raise_for_status()
            payload = res.json()
            text = payload["candidates"][0]["content"]["parts"][0]["text"]
            AI_STATUS["connected"] = True
            AI_STATUS["last_error"] = None
            return {"mode": "gemini_live", "model": settings.gemini_model, "answer": text.strip()}
    except Exception as exc:
        AI_STATUS["connected"] = False
        AI_STATUS["last_error"] = str(exc)
        return {"mode": "rule_fallback", "answer": rule_based_guide_bm(question, snapshot)}
