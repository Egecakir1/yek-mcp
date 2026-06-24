# YEK MCP — Mimari ve Tasarım Kararları

Bu belge, projenin neden bu şekilde kurgulandığını özetler. Amaç; düşük hacimli,
kullanıcının kendi yetkili oturumuyla çalışan, dört aracı stdio üzerinden güvenilir
biçimde sunan bir MCP server'dır.

## Sunulan araçlar
- `search_yek_works(query, field?, library?, collection?, page?)`
- `get_yek_work_details(work_id)`
- `list_yek_libraries()`
- `list_yek_collections(library?)`

## Neden HTML parse?
Portalın arama ve detay sayfaları, ayrı bir JSON API yerine sunucu tarafında render
edilmiş HTML döndürür. Bu yüzden istemci, sayfaları çeker ve hafif bir HTML parser
(`selectolax`) ile sonuçları yapılandırılmış **Pydantic** modellerine dönüştürür.
Parser fonksiyonları (`parsing.py`) her iki adapter tarafından da paylaşılır.

## Neden httpx (varsayılan) + Playwright (yalnız login)?
- **`HttpxAdapter` (varsayılan):** Kullanıcının oturumuyla yapılan basit, hızlı ve
  hafif HTTP istekleri. Her sorguda tam tarayıcı çalıştırmaya gerek yoktur.
- **`PlaywrightAdapter`:** İki amaçla vardır — (1) otomatikleştirilemeyen **bir kerelik
  manuel login** (kullanıcı tarayıcıda giriş yapar), (2) gerektiğinde `YEK_ADAPTER=playwright`
  ile tam-render fallback. Aynı parser ve modelleri kullanır.
- **Hibrit akış:** Kullanıcı bir kez tarayıcıda login olur → oturum bilgisi yerelde
  `storage_state.json`'a kaydedilir → sonraki tüm aramalar httpx ile bu oturum üzerinden
  yapılır. Oturum geçersiz olduğunda araç net bir hata döndürür ve kullanıcıdan yeniden
  login istenir.

## Kimlik doğrulama
Kimlik doğrulama, kullanıcının kendi tarayıcı oturumundan alınan bir **oturum cookie'si**
ile yapılır. Bu cookie yalnızca yerelde (`storage_state.json`, `0600` izin) tutulur;
**hiçbir log'a, test fixture'ına veya araç çıktısına yazılmaz** ve depoya commit edilmez
(`.gitignore`). Login adımı interaktif olabileceği (ör. kurumsal/federasyon girişi)
varsayımıyla otomatikleştirilmez.

## Hata ve hız politikası
- Oturum süresi dolması / yetkisiz erişim durumları açık bir `AuthError` üretir
  (boş sonuç gibi gizlenmez).
- Geçici ağ hataları ve hız-limiti yanıtları sınırlı sayıda, exponential backoff ile
  yeniden denenir. Varsayılan hız en çok ~1 istek/saniyedir.
- TLS doğrulaması kapatılmaz; Windows sertifika zinciri farkları için işletim sistemi
  sertifika deposu (`truststore`) kullanılır.

## Kapsam sınırları
- `search_yek_works` `library`/`collection` ölçütlerini kabul eder ama bunları doğrudan
  sunucu tarafı filtreye çevirmez; sonuçların kütüphane/koleksiyon bilgisine göre
  değerlendirilmesinde kullanılır. `list_yek_libraries` / `list_yek_collections` mevcut
  kütüphane ve koleksiyonları listeler.
- Kütüphane/koleksiyon sayıları portalın güncel içeriğine bağlıdır; sabit bir liste
  garanti edilmez.
- **Görsel/varak indirme yoktur** (kota ve kullanım şartları hassasiyeti).

## Parser doğrulaması
`parse_search` / `parse_detail` / `parse_libraries` / `parse_collections`, depodaki
sanitize edilmiş HTML fixture'larına (`tests/fixtures/`) karşı otomatik testlerle
doğrulanır: toplam sayım, kayıt id'si, başlık, yazar, alanlar ve facet sayıları.
