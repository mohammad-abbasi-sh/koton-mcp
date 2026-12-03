# koton-mcp 🇹🇷

[![mohammad-abbasi-sh/koton-mcp MCP server](https://glama.ai/mcp/servers/mohammad-abbasi-sh/koton-mcp/badges/score.svg)](https://glama.ai/mcp/servers/mohammad-abbasi-sh/koton-mcp)

mcp-name: io.github.mohammad-abbasi-sh/koton-mcp

**Koton** (koton.com) için resmi olmayan **salt okunur** MCP sunucusu — Türkiye'nin büyük moda perakendecisi (1988'de kuruldu, 500+ mağaza, yılda 20.000+ ürün; ayda 2,94M ziyaret, TR #400): ürün arama, ürün detayı, kategori listeleri, kategori dizini, fiyat istatistikleri ve mağaza bulucu.

> "Turkey MCP factory" (Sepehr tarzı pipeline) parçasıdır. Koton ile bağlantısı yoktur.

## Yapay zekâ ajanları için

MCP istemci yapılandırmanıza ekleyin (stdio):

```json
{
  "mcpServers": {
    "koton": {
      "command": "uvx",
      "args": ["koton-mcp==0.1.0"]
    }
  }
}
```

Veya yerel çalıştırın: `python -m koton_mcp.server` (`mcp<2`, `curl-cffi` gerekir).

## Araçlar

| Araç | Açıklama |
|------|----------|
| `koton_search_products` | Türkçe anahtar kelimeyle ürün arama — `query` örn. `elbise` (3.315 sonuç), `sort`: default / price / -price / newcomers |
| `koton_get_product` | Bir ürünün tüm detayı — `product`: koton.com URL'si veya yolu |
| `koton_category_products` | Bir kategorinin ürünleri — `category`: örn. `kadin-elbise` (2.359 ürün) |
| `koton_list_categories` | Tüm kategori dizini (311 kategori), Türkçe adlar ve gruplarla |
| `koton_price_stats` | Bir arama veya kategori için fiyat istatistikleri (min/medyan/ortalama/maks, TL) |
| `koton_list_stores` | Koton mağazaları (393), isteğe bağlı `city` filtresi (örn. `İstanbul`) |
| `koton_health` | Koton'a şu an ulaşılıp ulaşılamadığını kontrol eder |

Örnek çıktı (`koton_get_product` / Askılı Elbise):

```json
{"name": "Askılı Elbise", "price_try": 1499.99, "currency": "TRY",
 "availability": "InStock", "in_stock": true, "brand": "Koton",
 "color": "Pembe", "sku": "8682660244578", "base_code": "1YAK84737FK",
 "stock": 1, "sizes": [{"size": "XS", "sku": "8682660244592"},
 {"size": "S", "sku": "8682660244578"}, {"size": "M", "sku": "8682660244561"}]}
```

Notlar:
- Veriler mağazanın kendi sunucu taraflı sayfalarından gelir (Akinon Omnishop, anahtar yok, giriş yok): listeleme sayfaları ürün başına gizli bir JSON bloğu taşır (ad, güncel TL fiyat, stok, renk, beden, taksonomi, baz kod) ve detay sayfaları schema.org Product JSON-LD ile beden başına SKU içeren beden listesi taşır.
- İki dürüst sınır, ikisi de 2026-12-03'te canlı doğrulandı: sitede müşteri yorumu yok (puanlama aracı yok) ve ürün başına indirim geçmişi yok — gösterilen fiyat güncel raf fiyatıdır. Listeler sayfa başına 24 ürün gösterir.
- Mağaza Akamai arkasında: düz curl HTTP 403 alır, bu yüzden aktarım parmak izi rotasyonu + yeniden denemeli Chrome TLS taklidi kullanır. İstekler ~1,5 sn arayla yapılır.
- Fiyatlar canlı TL raf fiyatlarıdır ve kampanyalarla değişir — satın almadan önce resmi siteden doğrulayın.

## Geliştirme

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2" "curl-cffi>=0.7,<1.0" pytest
.venv/bin/python -m pytest tests/test_parse.py -q   # çevrimdışı, kayıtlı fixture'lar
.venv/bin/python -m pytest tests/test_live.py -q    # canlı, koton.com'a karşı
.venv/bin/python tests/smoke_live.py                # günlük duman testi
```

## Lisans

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — kişisel ve ticari olmayan kullanım için ücretsiz; ticari kullanım ayrı bir lisans gerektirir.

Built by [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh) — [Almanibama](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)
