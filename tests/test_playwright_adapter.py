import asyncio
from pathlib import Path

from yek_mcp.adapters.playwright_adapter import PlaywrightAdapter


FIXTURES = Path(__file__).parent / "fixtures"


class _FakePage:
    def __init__(self, html: str) -> None:
        self.html = html
        self.urls: list[str] = []
        self.url = "https://portal.yek.gov.tr/works/search/full"

    async def goto(self, url: str, *, wait_until: str) -> None:
        self.urls.append(url)
        self.url = url

    async def content(self) -> str:
        return self.html


class _NoWait:
    async def wait(self) -> None:
        return None


def _adapter_with_page(page: _FakePage) -> PlaywrightAdapter:
    adapter = object.__new__(PlaywrightAdapter)
    adapter._storage_state = "storage_state.json"
    adapter._playwright = None
    adapter._browser = None
    adapter._context = None
    adapter._page = page
    adapter._rl = _NoWait()
    return adapter


def test_search_uses_pagination_url_and_shared_parser() -> None:
    html = (FIXTURES / "search_snippet.html").read_text(encoding="utf-8")
    page = _FakePage(html)
    adapter = _adapter_with_page(page)

    result = asyncio.run(adapter.search("Fuzuli", page=2))

    assert result.total == 950
    assert result.results[0].work_id == "532507"
    assert "/works/search/full/10?" in page.urls[0]
    assert "key=Fuzuli" in page.urls[0]
    assert "dkym_status=1" in page.urls[0]


def test_detail_and_facets_use_shared_parsers() -> None:
    detail_html = (FIXTURES / "detail_snippet.html").read_text(encoding="utf-8")
    search_html = (FIXTURES / "search_snippet.html").read_text(encoding="utf-8")
    page = _FakePage(detail_html)
    adapter = _adapter_with_page(page)

    detail = asyncio.run(adapter.get_detail("532507"))
    page.html = search_html
    libraries = asyncio.run(adapter.list_libraries())
    collections = asyncio.run(adapter.list_collections())

    assert detail.title == "Külliyat-ı Divan-ı Fuzuli"
    assert libraries[0].name == "Süleymaniye Kütüphanesi"
    assert collections[0].name == "Milli Kütüphane Yazmalar"


def test_search_sends_selected_field_as_linked_field() -> None:
    page = _FakePage("<html></html>")
    adapter = _adapter_with_page(page)

    asyncio.run(adapter.search("Fuzuli", field="author"))

    assert "search_form_type=ALL_FIELDS" in page.urls[0]
    assert "linked_field=author" in page.urls[0]
