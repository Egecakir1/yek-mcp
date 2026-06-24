"""Yapılandırma — .env'den okunur, credential ASLA loglanmaz."""
from __future__ import annotations

import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    base_url: str = os.getenv("YEK_BASE_URL", "https://portal.yek.gov.tr")
    storage_state: str = os.getenv("YEK_STORAGE_STATE", "storage_state.json")
    session_cookie: str | None = os.getenv("YEK_SESSION_COOKIE") or None
    rate_limit_rps: float = float(os.getenv("YEK_RATE_LIMIT_RPS", "1"))
    max_retries: int = int(os.getenv("YEK_MAX_RETRIES", "2"))
    backoff_base_seconds: float = float(
        os.getenv("YEK_BACKOFF_BASE_SECONDS", "0.5")
    )
    page_size: int = int(os.getenv("YEK_PAGE_SIZE", "10"))
    adapter: str = os.getenv("YEK_ADAPTER", "httpx")


settings = Settings()
