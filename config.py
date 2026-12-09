# config.py
import os
from functools import lru_cache
from pydantic import BaseModel

class Settings(BaseModel):
    app_base_url: str = os.getenv("APP_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
    session_secret: str = os.getenv("SESSION_SECRET", "")
    admin_email: str = os.getenv("ADMIN_EMAIL", "").strip().lower()
    demo_mode: bool = os.getenv("DEMO_MODE", "false").lower() == "true"
    live_data_enabled: bool = os.getenv("LIVE_DATA_ENABLED", "true").lower() == "true"
    enable_recorder: bool = os.getenv("ENABLE_RECORDER", "true").lower() == "true"

    # Supabase (format baharu + alias lama)
    supabase_url: str = os.getenv("SUPABASE_URL", "")
    supabase_publishable_key: str = (
        os.getenv("SUPABASE_PUBLISHABLE_KEY")
        or os.getenv("SUPABASE_ANON_KEY")
        or ""
    )
    supabase_secret_key: str = (
        os.getenv("SUPABASE_SECRET_KEY")
        or os.getenv("SUPABASE_SERVICE_ROLE_KEY")
        or ""
    )

    # Gemini AI (Pilihan - Free Tier)
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite")

    # ToyyibPay & Pelan Pro
    toyyibpay_mode: str = os.getenv("TOYYIBPAY_MODE", "sandbox").lower()
    toyyibpay_secret_key: str = os.getenv("TOYYIBPAY_SECRET_KEY", "")
    toyyibpay_category_code: str = os.getenv("TOYYIBPAY_CATEGORY_CODE", "")
    pro_price_rm: int = int(os.getenv("PRO_PRICE_RM", "29"))
    pro_duration_days: int = int(os.getenv("PRO_DURATION_DAYS", "30"))

    # Data Sumber Pilihan
    trading_economics_key: str = os.getenv("TRADING_ECONOMICS_KEY", "")
    telegram_bot_token: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    telegram_chat_id: str = os.getenv("TELEGRAM_CHAT_ID", "")

    @property
    def is_https(self) -> bool:
        return self.app_base_url.startswith("https://")

    @property
    def supabase_configured(self) -> bool:
        return bool(self.supabase_url and self.supabase_secret_key)

@lru_cache
def get_settings() -> Settings:
    s = Settings()
    if not s.session_secret and not s.demo_mode:
        raise RuntimeError("SESSION_SECRET wajib ditetapkan apabila DEMO_MODE=false.")
    return s
