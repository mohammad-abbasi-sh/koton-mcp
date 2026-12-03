"""Offline tests for koton_mcp — parse recorded fixtures only, no network."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from koton_mcp import parse as P  # noqa: E402

FX = Path(__file__).resolve().parent / "fixtures"


def _load(name: str):
    return (FX / name).read_text(encoding="utf-8")


def test_search_elbise():
    res = P.parse_listing_html(_load("search-elbise.html"), limit=10)
    assert res["total"] == 3315
    assert res["count"] == 6  # fixture holds the first 6 cards
    first = res["products"][0]
    assert first["name"] == "Askılı Mini Gece Elbisesi Taş Detaylı"
    assert first["price_try"] == 1819.99
    assert first["url"] == (
        "https://www.koton.com/askili-mini-gece-elbisesi-tas-detayli-siyah-3712308-3/"
    )
    assert first["base_code"] == "3WAK80058FW"
    assert first["sku"] == "8683353891857"
    assert first["stock"] == 3
    assert first["color"] == "SİYAH"
    assert "DRESSES" in first["categories"]
    assert first["season"] == "2022 AUTUMN/WINTER"
    assert first["image_url"].startswith("https://ktnimg2.mncdn.com/")
    assert [p["price_try"] for p in res["products"]] == [
        1819.99, 1499.99, 3999.99, 1199.99, 899.99, 999.99,
    ]
    assert all(p["price_try"] and p["price_try"] > 0 for p in res["products"])
    assert all(p["url"].startswith("https://www.koton.com/") for p in res["products"])


def test_search_limit():
    res = P.parse_listing_html(_load("search-elbise.html"), limit=2)
    assert res["count"] == 2
    assert res["total"] == 3315


def test_search_nomatch():
    res = P.parse_listing_html(_load("search-nomatch.html"), limit=10)
    assert res["total"] == 0
    assert res["count"] == 0
    assert res["products"] == []


def test_category_kadin_elbise():
    res = P.parse_listing_html(_load("category-kadin-elbise.html"), limit=10)
    assert res["total"] == 2359
    assert res["count"] == 4
    assert all(p["name"] and p["price_try"] for p in res["products"])


def test_product_detail():
    d = P.parse_product_detail(_load("product-detail.html"))
    assert d["name"] == "Askılı Elbise"
    assert d["price_try"] == 1499.99
    assert d["currency"] == "TRY"
    assert d["availability"] == "InStock"
    assert d["in_stock"] is True
    assert d["brand"] == "Koton"
    assert d["color"] == "Pembe"
    assert d["sku"] == "8682660244578"
    assert d["base_code"] == "1YAK84737FK"
    assert d["stock"] == 1
    assert d["categories"] == ["TRENDS", "PARTYWEAR", "WOMEN", "JERSEY", "DRESSES"]
    assert [s["size"] for s in d["sizes"]] == ["XS", "S", "M", "L", "XL"]
    assert d["sizes"][0]["sku"] == "8682660244592"
    assert "Kadın" in d["breadcrumb"]
    assert "Giyim" in d["breadcrumb"]
    assert "Abiye Elbise" in d["breadcrumb"]
    assert len(d["images"]) == 6
    assert "1499.99 TL" in d["description"]
    assert d["url"] == "https://www.koton.com/askili-elbise-fusya-1371989-3/"


def test_categories_sitemap():
    res = P.parse_categories_sitemap(_load("sitemap-categories.xml"))
    assert res["total"] == 30  # fixture holds the first 30 sitemap URLs
    assert res["count"] == 30
    first = res["categories"][0]
    assert first == {
        "slug": "kadin", "name": "Kadın", "group": "Kadın",
        "url": "https://www.koton.com/kadin/",
    }
    elbise = [c for c in res["categories"] if c["slug"] == "kadin-elbise"][0]
    assert elbise["name"] == "Kadın Elbise"
    assert elbise["group"] == "Kadın"
    assert all(c["slug"] and c["name"] and c["url"] for c in res["categories"])
    assert all(c["url"].startswith("https://www.koton.com/") for c in res["categories"])


def test_slug_name():
    assert P.slug_name("kadin-elbise") == "Kadın Elbise"
    assert P.slug_name("erkek-gomlek") == "Erkek Gömlek"
    assert P.slug_name("cocuk-kozmetik-1") == "Çocuk Kozmetik"
    assert P.slug_name("kadin") == "Kadın"
    assert P.slug_name("bebek-atki-bere-eldiven") == "Bebek Atkı Bere Eldiven"


def test_stores():
    res = P.parse_stores(_load("stores.html"), limit=5)
    assert res["total"] == 5  # fixture holds the first 5 entries
    assert res["count"] == 5
    first = res["stores"][0]
    assert first["name"] == "Adana Ceyhan Cadde"
    assert "Ceyhan" in first["address"]
    assert first["city"] == "CEYHAN - ADANA - Türkiye"
    assert first["phone"] == "0538 271 91 76"
    assert first["latitude"] == 37.025346
    assert first["longitude"] == 35.815298
    assert first["maps_url"].startswith("https://www.google.com/maps/search/?api=1&query=")


def test_stores_city_filter():
    res = P.parse_stores(_load("stores.html"), city="adana", limit=5)
    assert res["filtered"] == 5
    res2 = P.parse_stores(_load("stores.html"), city="İstanbul", limit=5)
    assert res2["filtered"] == 0
    assert res2["stores"] == []


def test_tr_fold():
    assert P.tr_fold("İSTANBUL") == "istanbul"
    assert P.tr_fold("ŞAMPUAN") == "şampuan"
    assert P.tr_fold("KADIN") == "kadın"


def test_price_stats():
    stats = P.price_stats([1819.99, 1499.99, 3999.99, 1199.99, 899.99, 999.99])
    assert stats == {
        "count": 6, "min_try": 899.99, "median_try": 1349.99,
        "mean_try": 1736.66, "max_try": 3999.99,
    }
    assert P.price_stats([])["count"] == 0
