"""Bir kerelik MANUEL login — `python -m yek_mcp.login`.

Tarayıcı açılır, kullanıcı portal.yek.gov.tr'de (gerekirse e-Devlet/2FA ile) login olur.
Login bitince Enter'a basılır; portal_sessions_ci3 dahil oturum storage_state.json'a
0600 izinle kaydedilir. Sonra httpx adapter bu cookie'yi yeniden kullanır.
"""
from __future__ import annotations

import asyncio

from .config import settings
from .session import save_storage_state


async def _run() -> None:
    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        ctx = await browser.new_context()
        page = await ctx.new_page()
        await page.goto(settings.base_url)
        print("\n>>> Tarayıcıda login ol (gerekirse e-Devlet/SMS).")
        input(">>> Login bitince bu pencerede ENTER'a bas...")
        state = await ctx.storage_state()
        save_storage_state(settings.storage_state, state)
        print(f">>> Oturum kaydedildi: {settings.storage_state} (0600)")
        await browser.close()


def main() -> None:
    asyncio.run(_run())


if __name__ == "__main__":
    main()
