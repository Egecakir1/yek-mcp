import asyncio
import ssl

import httpx
import pytest
from types import SimpleNamespace

from yek_mcp.client import AuthError, RateLimitError
import yek_mcp.adapters.httpx_adapter as httpx_adapter_module
from yek_mcp.adapters.httpx_adapter import _create_ssl_context
from yek_mcp.adapters.httpx_adapter import HttpxAdapter


class _NoWait:
    async def wait(self) -> None:
        return None


def test_create_ssl_context_uses_verified_system_store() -> None:
    context = _create_ssl_context()

    assert isinstance(context, ssl.SSLContext)
    assert context.verify_mode == ssl.CERT_REQUIRED
    assert context.check_hostname is True


def _adapter_with_transport(handler, *, retries: int = 0) -> HttpxAdapter:
    adapter = object.__new__(HttpxAdapter)
    adapter._client = httpx.AsyncClient(
        base_url="https://portal.yek.gov.tr",
        transport=httpx.MockTransport(handler),
        follow_redirects=False,
    )
    adapter._rl = _NoWait()
    adapter._max_retries = retries
    adapter._backoff_base = 0
    return adapter


@pytest.mark.parametrize(
    "headers",
    [
        {"location": "/main/login"},
        {"refresh": "0;url=https://portal.yek.gov.tr/main/login?return_url=x"},
    ],
)
def test_get_rejects_login_redirect_headers(headers: dict[str, str]) -> None:
    adapter = _adapter_with_transport(
        lambda request: httpx.Response(200, headers=headers, request=request)
    )

    async def run() -> None:
        try:
            with pytest.raises(AuthError, match="oturum"):
                await adapter._get("/works/search/full")
        finally:
            await adapter.aclose()

    asyncio.run(run())


def test_get_retries_429_then_succeeds() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        status = 429 if calls == 1 else 200
        return httpx.Response(status, text="ok", request=request)

    adapter = _adapter_with_transport(handler, retries=1)

    async def run() -> None:
        try:
            assert await adapter._get("/works/search/full") == "ok"
        finally:
            await adapter.aclose()

    asyncio.run(run())
    assert calls == 2


def test_get_raises_rate_limit_after_retries_exhausted() -> None:
    adapter = _adapter_with_transport(
        lambda request: httpx.Response(429, request=request), retries=1
    )

    async def run() -> None:
        try:
            with pytest.raises(RateLimitError):
                await adapter._get("/works/search/full")
        finally:
            await adapter.aclose()

    asyncio.run(run())


def test_search_sends_selected_field_as_linked_field() -> None:
    seen_params: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen_params.update(dict(request.url.params))
        return httpx.Response(200, text="<html></html>", request=request)

    adapter = _adapter_with_transport(handler)

    async def run() -> None:
        try:
            await adapter.search("Fuzuli", field="author")
        finally:
            await adapter.aclose()

    asyncio.run(run())
    assert seen_params["search_form_type"] == "ALL_FIELDS"
    assert seen_params["linked_field"] == "author"


def test_constructor_reports_missing_credentials(monkeypatch, tmp_path) -> None:
    fake_settings = SimpleNamespace(
        session_cookie=None,
        storage_state=str(tmp_path / "missing-storage-state.json"),
        rate_limit_rps=1.0,
        max_retries=2,
        backoff_base_seconds=0.5,
        base_url="https://portal.yek.gov.tr",
    )
    monkeypatch.setattr(httpx_adapter_module, "settings", fake_settings)

    with pytest.raises(AuthError, match="python -m yek_mcp.login"):
        HttpxAdapter()
