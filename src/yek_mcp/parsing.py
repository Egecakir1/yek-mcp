"""HTML -> model parse fonksiyonları (gerçek YEK HTML'inden çıkarıldı).

CSS seçicilerle eşlenen HTML yapısı:
- Arama sonucu: div.biblio_result_row
    .summary_title[data-biblionumber]  -> work_id + başlık
    .summary_data_row (label/value)    -> alanlar
    a[title="Detay"][href=.../detail/{id}]
    a[title="Görüntü"] (show_digital_resource) -> görsel var mı
- Toplam: .result-info-breadcrumb li.active içinde iki bold span
    [0] = korpus toplamı, [1] = bu sorgunun sonuç sayısı
- Detay: .main-header-data h3 (başlık + yazar span)
         .detail-content içinde row>strong (label) + .col-md-7 (value)
- Facet: .scrolled_item_library_branch / .scrolled_item_collection
         span.facet-item[onclick="setFiltering('Ad','alan')"]
"""
from __future__ import annotations

import re

from selectolax.parser import HTMLParser

from .models import Collection, Library, SearchResult, WorkDetail, WorkSummary

# Sonuç kartı Türkçe etiketi -> WorkSummary alanı
_SUMMARY_LABEL_MAP = {
    "Müellif adı": "author",
    "Dil": "language",
    "Tasnif no./Konu": "subject",
    "Fiziksel özellikler": "physical",
    "Kütüphane adı": "library",
    "Koleksiyon": "collection",
    "Koleksiyon no.": "collection_no",
    "Bibliyografik kayıt no.": "biblio_no",
    "Materyal türü": "material_type",
    "Basım Yeri / Tarihi": "publication",
}

_setfilter_re = re.compile(r"setFiltering\('(.*?)',\s*'(.*?)'\)")


def _clean(text: str | None) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()


def _strip_value(text: str) -> str:
    # Değer hücreleri " : value" formatında geliyor
    return _clean(text).lstrip(":").strip()


def parse_total(tree: HTMLParser) -> int:
    node = tree.css_first(".result-info-breadcrumb li.active")
    if not node:
        return 0
    bolds = node.css("span.bold_text")
    # [0]=korpus, [1]=sonuç sayısı; tek span varsa onu al
    target = bolds[1] if len(bolds) > 1 else (bolds[0] if bolds else None)
    if not target:
        return 0
    digits = re.sub(r"[^\d]", "", target.text())
    return int(digits) if digits else 0


def parse_search(html: str, *, query: str, page: int, page_size: int) -> SearchResult:
    tree = HTMLParser(html)
    total = parse_total(tree)
    results: list[WorkSummary] = []

    for row in tree.css("div.biblio_result_row"):
        title_node = row.css_first(".summary_title")
        if not title_node:
            continue
        work_id = title_node.attributes.get("data-biblionumber") or ""
        # Başlık: summary_title içindeki son (direction:ltr) div; numarayı temizle
        title = _clean(title_node.text())
        title = re.sub(r"^\d+\.\s*", "", title)

        data: dict[str, str] = {}
        for drow in row.css(".summary_data_row"):
            label_node = drow.css_first(".marc-content-results-label")
            if not label_node:
                continue
            label = _clean(label_node.text())
            value_node = label_node.next  # kardeş col-md-9
            # Daha güvenli: drow içindeki .col-md-9
            val_node = drow.css_first(".col-md-9")
            value = _strip_value(val_node.text()) if val_node else ""
            field = _SUMMARY_LABEL_MAP.get(label)
            if field:
                data[field] = value

        has_image = row.css_first("a[title='Görüntü']") is not None

        results.append(
            WorkSummary(
                work_id=work_id,
                title=title or None,
                has_image=has_image,
                **data,
            )
        )

    return SearchResult(
        query=query, total=total, page=page, page_size=page_size, results=results
    )


def parse_detail(html: str, *, work_id: str) -> WorkDetail:
    tree = HTMLParser(html)

    title = None
    author = None
    h3 = tree.css_first(".main-header-data h3")
    if h3:
        # h3: "Başlık <br> <span>Yazar</span>"
        span = h3.css_first("span")
        if span:
            author = _clean(span.text())
        # Başlık = h3 toplam metni - yazar
        full = _clean(h3.text())
        if author and full.endswith(author):
            full = full[: -len(author)].strip()
        title = full or None

    fields: dict[str, str] = {}
    content = tree.css_first(".detail-content")
    if content:
        for row in content.css("div.row"):
            label_node = row.css_first("strong")
            value_node = row.css_first(".col-md-7")
            if label_node and value_node:
                label = _clean(label_node.text())
                value = _clean(value_node.text())
                if label and value:
                    fields[label] = value

    return WorkDetail(work_id=work_id, title=title, author=author, fields=fields)


def _parse_facet(tree: HTMLParser, container_class: str) -> list[tuple[str, int]]:
    """Verilen facet kutusundaki (değer, sayı) çiftlerini döndürür."""
    box = tree.css_first(f".{container_class}")
    out: list[tuple[str, int]] = []
    if not box:
        return out
    for item in box.css("span.facet-item"):
        value = item.attributes.get("data-value")
        if not value:
            onclick = item.attributes.get("onclick", "")
            m = _setfilter_re.search(onclick)
            value = m.group(1) if m else None
        if not value:
            continue
        count_node = item.parent.css_first(".facet-filter-count") if item.parent else None
        count = 0
        if count_node:
            digits = re.sub(r"[^\d]", "", count_node.text())
            count = int(digits) if digits else 0
        out.append((_clean(value), count))
    return out


def parse_libraries(html: str) -> list[Library]:
    tree = HTMLParser(html)
    return [
        Library(id=name, name=name, count=count)
        for name, count in _parse_facet(tree, "scrolled_item_library_branch")
    ]


def parse_collections(html: str, *, library: str | None = None) -> list[Collection]:
    tree = HTMLParser(html)
    return [
        Collection(id=name, name=name, count=count)
        for name, count in _parse_facet(tree, "scrolled_item_collection")
    ]
