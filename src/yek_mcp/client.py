"""YekClient interface — tek soyutlama, iki implementasyon (httpx / playwright)."""
from __future__ import annotations

from abc import ABC, abstractmethod

from .models import Collection, Library, SearchResult, WorkDetail


class AuthError(RuntimeError):
    """401 / login'e redirect — oturum geçersiz, yeniden login gerekiyor."""


class RateLimitError(RuntimeError):
    """429 — sunucu hız sınırı."""


class YekClient(ABC):
    """portal.yek.gov.tr katalog erişimi için ortak interface."""

    @abstractmethod
    async def search(
        self,
        query: str,
        *,
        field: str = "ALL_FIELDS",
        library: str | None = None,
        collection: str | None = None,
        page: int = 1,
    ) -> SearchResult: ...

    @abstractmethod
    async def get_detail(self, work_id: str) -> WorkDetail: ...

    @abstractmethod
    async def list_libraries(self) -> list[Library]: ...

    @abstractmethod
    async def list_collections(self, library: str | None = None) -> list[Collection]: ...

    async def aclose(self) -> None:  # noqa: D102
        pass
