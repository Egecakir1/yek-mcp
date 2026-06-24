"""Pydantic modelleri — YÖKTez MCP'nin dönüş şeklini aynalar.

Alanlar canlı arama kartı ve detay HTML'inden çıkarılmıştır.
"""
from __future__ import annotations

from pydantic import BaseModel, Field


class WorkSummary(BaseModel):
    """Arama sonuç listesindeki tek eser (özet kart)."""

    work_id: str = Field(description="Detay endpoint id'si (/works/detail/{id})")
    title: str | None = None
    author: str | None = Field(default=None, description="Müellif adı")
    language: str | None = Field(default=None, description="Dil")
    subject: str | None = Field(default=None, description="Tasnif no./Konu")
    physical: str | None = Field(default=None, description="Fiziksel özellikler")
    library: str | None = Field(default=None, description="Kütüphane adı")
    collection: str | None = Field(default=None, description="Koleksiyon")
    collection_no: str | None = Field(default=None, description="Koleksiyon no.")
    biblio_no: str | None = Field(default=None, description="Bibliyografik kayıt no.")
    material_type: str | None = Field(default=None, description="Materyal türü")
    publication: str | None = Field(default=None, description="Basım Yeri / Tarihi")
    has_image: bool = Field(default=False, description="Dijital görüntü mevcut mu")


class SearchResult(BaseModel):
    """Sayfalanmış arama sonucu."""

    query: str
    total: int = Field(description="Toplam eşleşen kayıt sayısı")
    page: int
    page_size: int
    results: list[WorkSummary]


class WorkDetail(BaseModel):
    """Tek eser tam katalog kaydı (/works/detail/{id})."""

    work_id: str
    title: str | None = None
    author: str | None = None
    fields: dict[str, str] = Field(
        default_factory=dict,
        description="Detay sayfasındaki tüm etiket->değer çiftleri",
    )


class Library(BaseModel):
    id: str
    name: str
    count: int = 0


class Collection(BaseModel):
    id: str
    name: str
    count: int = 0
    library_id: str | None = None
