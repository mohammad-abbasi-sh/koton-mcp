"""Live tests for koton_mcp — hit the real site (read-only, polite).

Run with:  python -m pytest tests/test_live.py -v
Skipped automatically when the site is unreachable (bot wall / network).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from koton_mcp import http as H  # noqa: E402
from koton_mcp import parse as P  # noqa: E402

_PROBED: bool | None = None


def _live_or_skip():
    global _PROBED
    if _PROBED is None:
        try:
            H.fetch_search("elbise")
            _PROBED = True
        except H.KotonError as e:
            _PROBED = False
            pytest.skip(f"koton unreachable: {e}")
    elif not _PROBED:
        pytest.skip("koton unreachable (probed once)")


def test_live_search_elbise():
    _live_or_skip()
    res = P.parse_listing_html(H.fetch_search("elbise"), limit=10)
    assert res["total"] and res["total"] > 1000  # 3,315 on 2026-12-03
    assert res["count"] == 10
    assert all(p["price_try"] and p["price_try"] > 0 for p in res["products"])
    assert all(p["url"].startswith("https://www.koton.com/") for p in res["products"])


def test_live_search_nomatch():
    _live_or_skip()
    res = P.parse_listing_html(H.fetch_search("zzzzqqqx"), limit=10)
    assert res["total"] == 0
    assert res["products"] == []


def test_live_search_sort_price():
    _live_or_skip()
    res = P.parse_listing_html(H.fetch_search("elbise", sorter="price"), limit=10)
    prices = [p["price_try"] for p in res["products"]]
    assert prices == sorted(prices)
    assert prices[0] <= 400  # cheapest elbise ~300 TL on 2026-12-03


def test_live_search_page2_differs():
    _live_or_skip()
    p1 = P.parse_listing_html(H.fetch_search("elbise", page=1), limit=10)
    p2 = P.parse_listing_html(H.fetch_search("elbise", page=2), limit=10)
    urls1 = {p["url"] for p in p1["products"]}
    urls2 = {p["url"] for p in p2["products"]}
    assert not urls1 & urls2


def test_live_category_products():
    _live_or_skip()
    res = P.parse_listing_html(H.fetch_category("kadin-elbise"), limit=10)
    assert res["total"] and res["total"] > 1000  # 2,359 on 2026-12-03
    assert res["count"] == 10


def test_live_product_detail():
    _live_or_skip()
    search = P.parse_listing_html(H.fetch_search("elbise"), limit=3)
    url = search["products"][0]["url"]
    d = P.parse_product_detail(H.fetch_product(url))
    assert d["name"]
    assert d["price_try"] and d["price_try"] > 0
    assert d["url"] == url
    assert d["sizes"]
    assert d["breadcrumb"]


def test_live_product_detail_by_path():
    _live_or_skip()
    d = P.parse_product_detail(H.fetch_product("/askili-elbise-fusya-1371989-3/"))
    assert d["name"] == "Askılı Elbise"
    assert d["price_try"] == 1499.99
    assert d["base_code"] == "1YAK84737FK"


def test_live_categories():
    _live_or_skip()
    res = P.parse_categories_sitemap(H.fetch_categories_sitemap())
    assert res["total"] == 311
    slugs = {c["slug"] for c in res["categories"]}
    assert "kadin-elbise" in slugs
    assert "erkek-gomlek" in slugs


def test_live_stores_istanbul():
    _live_or_skip()
    res = P.parse_stores(H.fetch_stores(), city="İstanbul", limit=3)
    assert res["total"] == 393  # on 2026-12-03
    assert res["filtered"] > 10
    assert res["count"] == 3
    # city text is uppercase ("ATAŞEHİR - İSTANBUL - Türkiye") — fold it.
    assert all(
        "istanbul" in P.tr_fold(s["city"]) or "istanbul" in P.tr_fold(s["name"])
        for s in res["stores"]
    )


def test_live_health():
    _live_or_skip()
    h = H.health_check()
    assert h["status"] == "ok", h
