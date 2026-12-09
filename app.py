# app.py
from datetime import datetime
from fastapi import FastAPI, Request, HTTPException, Header
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from config import get_settings
from market_engine import MYT, get_myt_session, compute_xau_bias, fetch_gdelt_gold_news
from gemini_ai import ask_thysmy_bm, AI_STATUS

settings = get_settings()
app = FastAPI(title="THYSMY News Intelligence · V5", docs_url=None, redoc_url=None)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self';"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response

class AskPayload(BaseModel):
    question: str

@app.get("/", response_class=HTMLResponse)
async def dashboard_page(request: Request):
    now_myt = datetime.now(MYT)
    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "now_myt": now_myt.strftime("%d %b %Y, %H:%M MYT"),
            "session": get_myt_session(now_myt),
            "pro_price_rm": settings.pro_price_rm,
            "pro_days": settings.pro_duration_days,
        },
    )

@app.get("/api/workspace/overview")
async def workspace_overview():
    now_myt = datetime.now(MYT)
    session_info = get_myt_session(now_myt)
    news_feed = await fetch_gdelt_gold_news(settings.live_data_enabled)

    # Contoh struktur event kalendar MYT (disambung ke adapter BiQuote/TE sebenar)
    sample_events = [
        {
            "id": "us-cpi-mm",
            "time_myt": "21:30 MYT",
            "currency": "USD",
            "event": "Core CPI (m/m)",
            "impact": "HIGH",
            "actual": None,
            "forecast": 0.3,
            "previous": 0.3,
            "analysis": compute_xau_bias(None, 0.3, 0.3, usd_inverse=True),
        },
        {
            "id": "us-jobless",
            "time_myt": "21:30 MYT",
            "currency": "USD",
            "event": "Initial Jobless Claims",
            "impact": "MEDIUM",
            "actual": 218.0,
            "forecast": 225.0,
            "previous": 224.0,
            "analysis": compute_xau_bias(218.0, 225.0, 224.0, usd_inverse=True),
        },
    ]

    return {
        "timestamp_myt": now_myt.isoformat(),
        "session": session_info,
        "volatility_score": 78 if session_info["code"] in ("LONDON", "NY_OVERLAP") else 42,
        "events": sample_events,
        "news": news_feed,
    }

@app.post("/api/pro/ask")
async def pro_ask(
    payload: AskPayload,
    x_requested_with: str | None = Header(default=None),
):
    if x_requested_with != "THYSMY-Workspace":
        raise HTTPException(status_code=403, detail="Header keselamatan tidak sah.")
    now_myt = datetime.now(MYT)
    snapshot = {
        "time_myt": now_myt.strftime("%H:%M MYT"),
        "session": get_myt_session(now_myt),
        "volatility_score": 74,
        "headline_bias": "NEUTRAL-TO-BEARISH XAU (Menunggu Data AS)",
    }
    return await ask_thysmy_bm(payload.question.strip(), snapshot)

@app.get("/api/admin/health")
async def admin_health():
    return {
        "demo_mode": settings.demo_mode,
        "live_data_enabled": settings.live_data_enabled,
        "enable_recorder": settings.enable_recorder,
        "supabase_configured": settings.supabase_configured,
        "toyyibpay_mode": settings.toyyibpay_mode,
        "ai_status": {
            "configured": bool(settings.gemini_api_key),
            "connected": AI_STATUS["connected"],
            "model": settings.gemini_model,
            "last_error": AI_STATUS["last_error"],
        },
    }
