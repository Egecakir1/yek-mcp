from pathlib import Path

from yek_mcp.parsing import (
    parse_collections,
    parse_detail,
    parse_libraries,
    parse_search,
)


FIXTURES = Path(__file__).parent / "fixtures"


def test_parse_search_fixture() -> None:
    html = (FIXTURES / "search_snippet.html").read_text(encoding="utf-8")

    result = parse_search(html, query="Fuzuli", page=1, page_size=10)

    assert result.total == 950
    assert len(result.results) == 2
    assert result.results[0].work_id == "532507"
    assert result.results[0].title == "Külliyat-ı Divan-ı Fuzuli"
    assert result.results[0].author == "Mehmedb.Süleyman FUZULİ"
    assert result.results[0].biblio_no == "532507"
    assert result.results[0].has_image is False
    assert result.results[1].work_id == "367048"
    assert result.results[1].has_image is True


def test_parse_detail_fixture() -> None:
    html = (FIXTURES / "detail_snippet.html").read_text(encoding="utf-8")

    detail = parse_detail(html, work_id="532507")

    assert detail.work_id == "532507"
    assert detail.title == "Külliyat-ı Divan-ı Fuzuli"
    assert detail.author == "Mehmedb.Süleyman FUZULİ"
    assert detail.fields["Dil"] == "Türkçe"
    assert detail.fields["Bibliyografik kayıt no."] == "532507"
    assert detail.fields["Basım yeri"] == "Ahter Matbaası – İstanbul - 1308"


def test_parse_facets_from_search_fixture() -> None:
    html = (FIXTURES / "search_snippet.html").read_text(encoding="utf-8")

    libraries = parse_libraries(html)
    collections = parse_collections(html)

    assert [(x.name, x.count) for x in libraries] == [
        ("Süleymaniye Kütüphanesi", 327),
        ("Milli Kütüphane", 240),
    ]
    assert [(x.name, x.count) for x in collections] == [
        ("Milli Kütüphane Yazmalar", 184),
        ("Ali Emiri Manzum", 47),
    ]
