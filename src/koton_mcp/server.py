"""MCP server: unofficial read-only access to Koton (www.koton.com) —
Türkiye's big fashion retailer (founded 1988, 500+ stores, 20,000+ SKUs
a year): product search, full product detail, category listings, the
category directory, price statistics and the store locator."""
from __future__ import annotations

import json
import statistics
from datetime import datetime, timezone

from mcp.server.fastmcp import FastMCP

from . import http as _http
from . import parse as _P

mcp = FastMCP("koton-mcp")

INSTRUCTIONS = """\
Unofficial read-only MCP server for Koton (www.koton.com) — Türkiye's \
big fashion retailer (founded 1988, 500+ stores): product search \
(koton_search_products), full product detail (koton_get_product), one \
category's products (koton_category_products), the full category \
directory (koton_list_categories), price statistics over a search or \
a category (koton_price_stats) and the store locator \
(koton_list_stores). Data comes from the storefront's own \
server-rendered pages: listing pages carry a hidden JSON block per \
product (name, live TRY price, stock, colour, size, taxonomy, base \
code) and detail pages carry schema.org Product JSON-LD plus sizes \
with per-size SKUs. Honest limits, both verified live 2026-12-03: \
the site shows no customer reviews (no ratings tool) and no \
per-product discount history — the price shown is the current shelf \
price; listings show 24 products per page. No login, no API key. \
Read-only; requests are spaced ~1.5s apart and the storefront's \
Akamai wall is handled with fingerprint rotation + retries. \
Built by Mohammad Abbasi (mohammad-abbasi-sh) — \
https://almanibama.ir · https://mabbasi.ir — Turkey MCP factory.\
"""

_SOURCE = "www.koton.com"
_DISCLAIMER = (
    "Unofficial read-only Koton data from the store's public pages; "
    "verify prices and availability on the official site before buying "
    "— prices move with campaigns."
)
_SORTS = ("default", "price", "-price", "newcomers")


def _envelope() -> dict:
    return {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "source": _SOURCE,
        "disclaimer": _DISCLAIMER,
    }


def _ok(payload: dict) -> str:
    return json.dumps({**_envelope(), **payload}, ensure_ascii=False)


def _err(e: Exception) -> str:
    return _ok({"error": str(e)})


def _limit(limit: int) -> int:
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        limit = 10
    return max(1, min(limit, 50))


def _sort(sort: str) -> str:
    return sort if sort in _SORTS else "default"


def _collect_listing(fetch, limit: int, **kw) -> dict:
    """Fetch listing pages (24/page) until `limit` products or the end."""
    products: list[dict] = []
    total = None
    page = 1
    while len(products) < limit:
        res = _P.parse_listing_html(fetch(page=page, **kw), limit=limit - len(products))
        if total is None:
            total = res["total"]
        products.extend(res["products"])
        if len(res["products"]) < 24 or (total is not None and len(products) >= total):
            break
        page += 1
        if page > 3:  # never fetch more than 3 pages (72 products) per call
            break
    return {"total": total, "count": len(products), "products": products[:limit]}


@mcp.tool()
def koton_search_products(query: str, limit: int = 10, sort: str = "default") -> str:
    """Search Koton products by keyword (Turkish).

    query: e.g. "elbise" (dress), "kot pantolon", "gömlek". limit: how
    many matches to return (1-50, default 10). sort: "default"
    (recommended), "price" (cheapest first), "-price" (most expensive
    first) or "newcomers" (newest first). Returns each match's name,
    live TRY price, URL, base code, stock, colour, size, categories
    and season, plus the site's total match count (e.g. "elbise" =
    3,315). A nonsense query returns zero matches.
    """
    try:
        query = (query or "").strip()
        if not query:
            raise ValueError("query must not be empty")
        res = _collect_listing(
            lambda page: _http.fetch_search(query, page=page, sorter=_sort(sort)),
            _limit(limit),
        )
        return _ok({"query": query, "sort": _sort(sort), **res})
    except (ValueError, _http.KotonError) as e:
        return _err(e)


@mcp.tool()
def koton_get_product(product: str) -> str:
    """Full detail of one Koton product.

    product: a koton.com product URL or path, e.g.
    "https://www.koton.com/askili-elbise-fusya-1371989-3/" (find one
    with koton_search_products first). Returns name, live TRY price,
    availability, brand, colour, SKU, base code, stock, categories,
    season, sizes with per-size SKUs, description, images and the
    breadcrumb category path.
    """
    try:
        value = (product or "").strip()
        if not value:
            raise ValueError("product must not be empty")
        return _ok(_P.parse_product_detail(_http.fetch_product(value)))
    except (ValueError, _http.KotonError) as e:
        return _err(e)


@mcp.tool()
def koton_category_products(category: str, limit: int = 10, sort: str = "default") -> str:
    """Products of one Koton category.

    category: a category slug from koton_list_categories, e.g.
    "kadin-elbise" (women's dresses, 2,359 products) or "erkek-gomlek".
    limit: how many to return (1-50, default 10). sort: "default",
    "price", "-price" or "newcomers". Returns products with live TRY
    prices plus the category's total product count.
    """
    try:
        value = (category or "").strip()
        if not value:
            raise ValueError("category must not be empty")
        res = _collect_listing(
            lambda page: _http.fetch_category(value, page=page, sorter=_sort(sort)),
            _limit(limit),
        )
        return _ok({"category": value, "sort": _sort(sort), **res})
    except (ValueError, _http.KotonError) as e:
        return _err(e)


@mcp.tool()
def koton_list_categories() -> str:
    """The full Koton category directory (311 categories).

    Taken from the site's official categories sitemap. Each entry has
    a slug (use it with koton_category_products), a Turkish display
    name, a group (Kadın / Erkek / Çocuk / Bebek / Kız Çocuk /
    Erkek Çocuk / Kız Bebek / Erkek Bebek / Diğer) and its URL.
    """
    try:
        return _ok(_P.parse_categories_sitemap(_http.fetch_categories_sitemap()))
    except (ValueError, _http.KotonError) as e:
        return _err(e)


@mcp.tool()
def koton_price_stats(
    query: str | None = None,
    category: str | None = None,
    limit: int = 50,
    sort: str = "default",
) -> str:
    """Price statistics over a Koton search or category.

    Pass exactly one of query (e.g. "elbise") or category (a slug such
    as "kadin-elbise"). limit: how many products to analyse (1-50,
    default 50 — at most 3 listing pages are fetched). Returns count,
    min / median / mean / max TRY prices, the cheapest and most
    expensive product names, and the site's total match count.
    """
    try:
        if bool(query) == bool(category):
            raise ValueError("pass exactly one of query or category")
        if query:
            res = _collect_listing(
                lambda page: _http.fetch_search(query.strip(), page=page, sorter=_sort(sort)),
                _limit(limit),
            )
            label = {"query": query.strip()}
        else:
            res = _collect_listing(
                lambda page: _http.fetch_category(category.strip(), page=page, sorter=_sort(sort)),
                _limit(limit),
            )
            label = {"category": category.strip()}
        products = res["products"]
        prices = [p["price_try"] for p in products if p.get("price_try")]
        out: dict = {**label, "total": res["total"], "analysed": len(products)}
        out.update(_P.price_stats(prices))
        if prices:
            out["cheapest"] = min(products, key=lambda p: p["price_try"] or 1e18)["name"]
            out["most_expensive"] = max(products, key=lambda p: p["price_try"] or 0)["name"]
        return _ok(out)
    except (ValueError, _http.KotonError) as e:
        return _err(e)


@mcp.tool()
def koton_list_stores(city: str | None = None, limit: int = 20) -> str:
    """Koton stores (393 across Türkiye and abroad).

    city: optional filter, e.g. "İstanbul", "Adana" or "Ankara"
    (Turkish-insensitive; matches the store's city/province text).
    limit: how many to return (1-50, default 20). Returns each
    store's name, address, city, phone, Google Maps link and
    coordinates, plus the total store count.
    """
    try:
        res = _P.parse_stores(_http.fetch_stores(), city=city, limit=_limit(limit))
        return _ok({"city": city, **res})
    except (ValueError, _http.KotonError) as e:
        return _err(e)


@mcp.tool()
def koton_health() -> str:
    """Check whether Koton is reachable right now.

    Returns status ok (HTTP 200), blocked (HTTP 403/429 — Akamai bot
    wall or rate limit) or error, plus the HTTP status and the probed
    URL. One polite probe of the homepage plus a search page; it
    fetches no product detail.
    """
    return _ok(_http.health_check())


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    import sys

    sys.exit(main())
