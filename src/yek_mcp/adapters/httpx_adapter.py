"""HttpxAdapter — DEFAULT. Authenticated GET -> HTML parse.

Mimari (bkz. ARCHITECTURE.md): portalın arama/detay sayfaları server-side
render edilmiş HTML döndürür; bu adapter oturum cookie'siyle authenticated
GET yapar ve sonucu paylaşılan parser'larla (parsing.py) ayrıştırır.
"""
from __future__ import annotations

import asyncio
import ssl

import httpx
import truststore

from ..client import AuthError, RateLimitError, YekClient
from ..config import settings
from ..models import Collection, Library, SearchResult, WorkDetail
from ..session import load_storage_state, session_cookie_from_state

_REALISTIC_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.7",
}


def _create_ssl_context() -> ssl.SSLContext:
    """Use the OS trust store while keeping certificate verification enabled."""
    return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)


def _search_params(query: str, field: str, *, offset: int = 0) -> dict[str, str | int]:
    params: dict[str, str | int] = {
        "key": query,
        "search_key_type": 3,
        "search_form_type": "ALL_FIELDS",
    }
    if field and field != "ALL_FIELDS":
        params["linked_field"] = field
    if offset:
        params["dkym_status"] = 1
    return params


class _RateLimiter:
    def __init__(self, rps: float) -> None:
        self._min_interval = 1.0 / rps if rps > 0 else 0.0
        self._last = 0.0
        self._lock = asyncio.Lock()

    async def wait(self) -> None:
        async with self._lock:
            now = asyncio.get_event_loop().time()
            delay = self._min_interval - (now - self._last)
            if delay > 0:
                await asyncio.sleep(delay)
            self._last = asyncio.get_event_loop().time()


class HttpxAdapter(YekClient):
    def __init__(self) -> None:
        cookie = settings.session_cookie
        if not cookie:
            state = load_storage_state(settings.storage_state)
            if state:
                cookie = session_cookie_from_state(state)
        if not cookie:
            raise AuthError(
                "Oturum yok. Önce `python -m yek_mcp.login` ile manuel login ol "
                "(storage_state.json üretilir) veya YEK_SESSION_COOKIE ayarla."
            )
        self._rl = _RateLimiter(settings.rate_limit_rps)
        self._max_retries = max(0, settings.max_retries)
        self._backoff_base = max(0.0, settings.backoff_base_seconds)
        self._client = httpx.AsyncClient(
            base_url=settings.base_url,
            headers=_REALISTIC_HEADERS,
            cookies={"portal_sessions_ci3": cookie},
            follow_redirects=False,
            timeout=30.0,
            verify=_create_ssl_context(),
        )

    async def _get(self, url: str, params: dict | None = None) -> str:
        for attempt in range(self._max_retries + 1):
            await self._rl.wait()
            try:
                r = await self._client.get(url, params=params)
            except httpx.TransportError:
                if attempt >= self._max_retries:
                    raise
                await asyncio.sleep(self._backoff_base * (2**attempt))
                continue

            redirect_hint = " ".join(
                (r.headers.get("location", ""), r.headers.get("refresh", ""))
            ).lower()
            if "login" in redirect_hint:
                raise AuthError("Login'e yönlendirildi — oturum süresi dolmuş.")
            if r.status_code == 401:
                raise AuthError("401 — oturum geçersiz.")
            if r.status_code == 403:
                raise AuthError("403 — erişim reddedildi.")
            if r.status_code == 429 or 500 <= r.status_code < 600:
                if attempt < self._max_retries:
                    await asyncio.sleep(self._backoff_base * (2**attempt))
                    continue
                if r.status_code == 429:
                    raise RateLimitError("429 — hız sınırı; yeniden denemeler tükendi.")
            r.raise_for_status()
            return r.text

        raise RuntimeError("Ulaşılamayan retry durumu.")

    def _offset(self, page: int) -> int:
        return max(0, (page - 1) * settings.page_size)

    async def search(
        self,
        query: str,
        *,
        field: str = "ALL_FIELDS",
        library: str | None = None,
        collection: str | None = None,
        page: int = 1,
    ) -> SearchResult:
        offset = self._offset(page)
        path = "/works/search/full" + (f"/{offset}" if offset else "")
        params = _search_params(query, field, offset=offset)
        # library/collection are server-side session filters, not GET parameters.
        html = await self._get(path, params)
        from ..parsing import parse_search

        return parse_search(html, query=query, page=page, page_size=settings.page_size)

    async def get_detail(self, work_id: str) -> WorkDetail:
        html = await self._get(f"/works/detail/{work_id}")
        from ..parsing import parse_detail

        return parse_detail(html, work_id=work_id)

    async def list_libraries(self) -> list[Library]:
        from ..parsing import parse_libraries

        html = await self._get("/works/search/full", {"key": "", "search_form_type": "ALL_FIELDS"})
        return parse_libraries(html)

    async def list_collections(self, library: str | None = None) -> list[Collection]:
        from ..parsing import parse_collections

        html = await self._get("/works/search/full", {"key": "", "search_form_type": "ALL_FIELDS"})
        return parse_collections(html, library=library)

    async def aclose(self) -> None:
        await self._client.aclose()
