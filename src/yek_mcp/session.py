"""Oturum yönetimi — storage_state diske güvenli yazma (chmod 600).

Login bir kerelik MANUEL yapılır (e-Devlet/2FA otomatize edilemez). Playwright ile
tarayıcı açılır, kullanıcı login olur, portal_sessions_ci3 cookie'si storage_state'e
kaydedilir. httpx adapter bu cookie'yi okuyup tüm aramalarda yeniden kullanır.
"""
from __future__ import annotations

import json
import os
import stat
from pathlib import Path


def save_storage_state(path: str, state: dict) -> None:
    """storage_state.json'u yaz ve sahip-only izinle (0600) kilitle."""
    p = Path(path)
    p.write_text(json.dumps(state), encoding="utf-8")
    try:
        os.chmod(p, stat.S_IRUSR | stat.S_IWUSR)  # 0600 (POSIX); Windows'ta no-op benzeri
    except OSError:
        pass


def load_storage_state(path: str) -> dict | None:
    p = Path(path)
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def session_cookie_from_state(state: dict) -> str | None:
    """storage_state içinden portal_sessions_ci3 cookie değerini çıkar."""
    for c in state.get("cookies", []):
        if c.get("name") == "portal_sessions_ci3":
            return c.get("value")
    return None
