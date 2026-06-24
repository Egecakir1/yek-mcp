"""FastMCP server — stdio/lokal. Tool isimleri YÖKTez MCP'sini aynalar."""
from __future__ import annotations

from fastmcp import FastMCP

from .client import YekClient
from .config import settings

mcp = FastMCP("yek-mcp")

_client: YekClient | None = None


def _get_client() -> YekClient:
    global _client
    if _client is None:
        if settings.adapter == "playwright":
            from .adapters.playwright_adapter import PlaywrightAdapter

            _client = PlaywrightAdapter()
        else:
            from .adapters.httpx_adapter import HttpxAdapter

            _client = HttpxAdapter()
    return _client


@mcp.tool()
async def search_yek_works(
    query: str,
    field: str = "ALL_FIELDS",
    library: str | None = None,
    collection: str | None = None,
    page: int = 1,
) -> dict:
    """Yazma Eserler katalogunda anahtar kelime / alan bazlı arama yapar."""
    res = await _get_client().search(
        query, field=field, library=library, collection=collection, page=page
    )
    return res.model_dump()


@mcp.tool()
async def get_yek_work_details(work_id: str) -> dict:
    """Tek bir eserin tam katalog kaydını döndürür."""
    return (await _get_client().get_detail(work_id)).model_dump()


@mcp.tool()
async def list_yek_libraries() -> list[dict]:
    """Portalın yayımladığı kütüphane facet'lerini listeler."""
    return [x.model_dump() for x in await _get_client().list_libraries()]


@mcp.tool()
async def list_yek_collections(library: str | None = None) -> list[dict]:
    """Portalın yayımladığı koleksiyon facet'lerini listeler."""
    return [x.model_dump() for x in await _get_client().list_collections(library=library)]


def main() -> None:
    mcp.run()  # stdio transport (default)


if __name__ == "__main__":
    main()
