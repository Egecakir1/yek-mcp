"""Playwright fallback using the same parsers as the default HTTP adapter."""
from __future__ import annotations

from pathlib import Path
from urllib.parse import urlencode

from ..client import AuthError, YekClient
from ..config import settings
from ..models import Collection, Library, SearchResult, WorkDetail
from ..parsing import parse_collections, parse_detail, parse_libraries, parse_search
from .httpx_adapter import _RateLimiter, _search_params


class PlaywrightAdapter(YekClient):
    def __init__(self) -> None:
        self._storage_state = settings.storage_state
        self._playwright = None
        self._browser = None
        self._context = None
        self._page = None
        self._rl = _RateLimiter(settings.rate_limit_rps)

    async def _ensure_page(self):
        if self._page is not None:
            return self._page
        if not Path(self._storage_state).exists():
            raise AuthError(
                "Oturum yok. Önce `python -m yek_mcp.login` ile manuel login ol."
            )
        from playwright.async_api import async_playwright

        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(headless=True)
        self._context = await self._browser.new_context(
            storage_state=self._storage_state,
            locale="tr-TR",
        )
        self._page = await self._context.new_page()
        return self._page

    async def _html(self, path: str, params: dict | None = None) -> str:
        page = await self._ensure_page()
        await self._rl.wait()
        query = f"?{urlencode(params)}" if params else ""
        await page.goto(
            f"{settings.base_url.rstrip('/')}{path}{query}",
            wait_until="domcontentloaded",
        )
        if "login" in page.url.lower():
            raise AuthError("Login sayfasına yönlendirildi — oturum süresi dolmuş.")
        return await page.content()

    async def search(
        self,
        query: str,
        *,
        field: str = "ALL_FIELDS",
        library: str | None = None,
        collection: str | None = None,
        page: int = 1,
    ) -> SearchResult:
        offset = max(0, (page - 1) * settings.page_size)
        path = "/works/search/full" + (f"/{offset}" if offset else "")
        params = _search_params(query, field, offset=offset)
        html = await self._html(path, params)
        return parse_search(
            html, query=query, page=page, page_size=settings.page_size
        )

    async def get_detail(self, work_id: str) -> WorkDetail:
        html = await self._html(f"/works/detail/{work_id}")
        return parse_detail(html, work_id=work_id)

    async def list_libraries(self) -> list[Library]:
        html = await self._html(
            "/works/search/full",
            {"key": "", "search_key_type": 3, "search_form_type": "ALL_FIELDS"},
        )
        return parse_libraries(html)

    async def list_collections(self, library: str | None = None) -> list[Collection]:
        html = await self._html(
            "/works/search/full",
            {"key": "", "search_key_type": 3, "search_form_type": "ALL_FIELDS"},
        )
        return parse_collections(html, library=library)

    async def aclose(self) -> None:
        if self._context is not None:
            await self._context.close()
        if self._browser is not None:
            await self._browser.close()
        if self._playwright is not None:
            await self._playwright.stop()
        self._page = None
        self._context = None
        self._browser = None
        self._playwright = None
