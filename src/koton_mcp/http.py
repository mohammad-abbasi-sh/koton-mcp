"""HTTP layer for koton_mcp — Koton (www.koton.com), Türkiye's big fashion
retailer (founded 1988, 500+ stores, 20,000+ SKUs a year; SEMrush Oct 2026:
2.94M visits/mo, TR #400, 96% Turkey traffic).

The storefront is an Akinon Omnishop app. All catalogue data is
server-rendered HTML — no login, no API key (verified live 2026-12-03):

- Search:    GET /list/?search_text=<q>&sorter=<s>&page=<n>
              (24 products/page; total in .js-result-count "3.315 Ürün";
              sorter: default | price | -price | newcomers)
- Category:   GET /<slug>/ — same listing markup (e.g. /kadin-elbise/,
              2,359 products). Slugs come from the official categories
              sitemap (311 URLs).
- Detail:     GET /<slug>-<id>-<color>/ — schema.org Product JSON-LD
              (name, colour, price, availability, images, sku) + the
              insider-analytics-data JSON block (taxonomy, prices,
              stock, colour, size) + the analytics-data productViewed
              payload (base_code) + the size select (per-size SKUs).
- Categories: GET /sitemap.xml (index) -> sitemap-categories-1.xml.gz
              on S3 (auto-decompressed by curl-cffi).
- Stores:     GET /address/stores/ — 393 server-rendered store entries
              (name, address, city, phone, Google Maps link with coords).

Transport: www.koton.com answers plain curl with HTTP 403 (Akamai) but
answers curl-cffi chrome131 impersonation with HTTP 200 — intermittently:
403 / connection-RST clusters happen, so every fetch rotates fingerprints
and retries. Requests are kept gentle (one at a time, ~1.5s apart) and
read-only.
"""
from __future__ import annotations

import re
import time
from urllib.parse import quote, urlencode

from curl_cffi import requests as _r

SITE_BASE = "https://www.koton.com"
SITEMAP_INDEX = SITE_BASE + "/sitemap.xml"
STORES_URL = SITE_BASE + "/address/stores/"
TIMEOUT = 60.0
MIN_INTERVAL = 1.5  # seconds between requests — be polite (Akamai is twitchy)
MAX_ATTEMPTS = 4  # fingerprint rotation + retry on 403/429/RST

_HEADERS = {
    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/json;q=0.8,*/*;q=0.7",
    "Referer": "https://www.koton.com/",
}
_PROFILES = ("chrome131", "chrome120", "safari17_0", "edge101")
_profile_idx = 0  # sticky: profile that last succeeded
_last_fetch = 0.0


class KotonError(RuntimeError):
    pass


def _request(url: str, timeout: float = TIMEOUT):
    """GET with fingerprint rotation.

    Starts at the sticky profile, retries with the next profile on
    HTTP 403/429 or a transport error, then returns the last response
    (so the caller raises the specific 403/429 error) or raises a
    network error if every attempt failed at the transport.
    """
    global _profile_idx, _last_fetch
    last_exc: Exception | None = None
    last_resp = None
    for attempt in range(MAX_ATTEMPTS):
        wait = MIN_INTERVAL - (time.monotonic() - _last_fetch)
        if wait > 0:
            time.sleep(wait)
        profile = _PROFILES[(_profile_idx + attempt) % len(_PROFILES)]
        try:
            resp = _r.get(url, impersonate=profile, timeout=timeout, headers=_HEADERS)
            _last_fetch = time.monotonic()
        except Exception as e:  # transport error (RST, timeout, DNS)
            last_exc = e
            continue
        if resp.status_code in (403, 429):
            last_resp = resp
            continue
        _profile_idx = (_profile_idx + attempt) % len(_PROFILES)
        return resp
    if last_resp is not None:
        return last_resp
    raise KotonError(f"network error fetching {url}: {last_exc}")


def _get_text(url: str) -> str:
    resp = _request(url)
    if resp.status_code == 404:
        raise KotonError(f"not found (HTTP 404): {url}")
    if resp.status_code in (403, 429):
        raise KotonError(
            f"blocked by the site (HTTP {resp.status_code}) — Akamai bot wall; "
            "try again later"
        )
    if resp.status_code != 200:
        raise KotonError(f"unexpected HTTP {resp.status_code} for {url}")
    return resp.text


def fetch_search(query: str, page: int = 1, sorter: str = "default") -> str:
    """One search-results page (24 products)."""
    params = {"search_text": query}
    if sorter and sorter != "default":
        params["sorter"] = sorter
    if page and page > 1:
        params["page"] = str(page)
    return _get_text(f"{SITE_BASE}/list/?{urlencode(params)}")


def fetch_category(category: str, page: int = 1, sorter: str = "default") -> str:
    """One category-listing page (24 products). Category is a slug such as
    'kadin-elbise', a path such as '/kadin-elbise/', or a full URL."""
    path = _category_path(category)
    params: dict[str, str] = {}
    if sorter and sorter != "default":
        params["sorter"] = sorter
    if page and page > 1:
        params["page"] = str(page)
    url = SITE_BASE + path
    if params:
        url += "?" + urlencode(params)
    return _get_text(url)


def _category_path(category: str) -> str:
    value = (category or "").strip()
    if not value:
        raise ValueError("category must not be empty")
    if value.startswith("http"):
        value = re.sub(r"^https?://www\.koton\.com", "", value)
    value = value.strip("/")
    if not value or "/" in value or "?" in value or " " in value:
        raise ValueError(f"not a Koton category slug: {category!r}")
    return f"/{value}/"


def fetch_product(product: str) -> str:
    """One product-detail page. Product is a full URL, a path such as
    '/askili-elbise-fusya-1371989-3/', or a /product/<pk>/ URL."""
    value = (product or "").strip()
    if not value:
        raise ValueError("product must not be empty")
    if value.startswith("http"):
        if "koton.com" not in value:
            raise ValueError("not a koton.com URL")
        url = value
    elif value.startswith("/"):
        url = SITE_BASE + value
    elif value.startswith("product/"):
        url = SITE_BASE + "/" + value
    else:
        raise ValueError(
            "product must be a koton.com URL or path "
            "(find one with koton_search_products first)"
        )
    return _get_text(url)


def fetch_categories_sitemap() -> str:
    """The official categories sitemap XML (311 category URLs)."""
    index = _get_text(SITEMAP_INDEX)
    m = re.search(r"<loc>([^<]*sitemap-categories[^<]*)</loc>", index)
    if not m:
        raise KotonError("categories sitemap not listed in sitemap.xml")
    return _get_text(m.group(1))


def fetch_stores() -> str:
    """The stores page (393 server-rendered store entries)."""
    return _get_text(STORES_URL)


def fetch_home() -> str:
    return _get_text(SITE_BASE + "/")


def health_check() -> dict:
    """One polite probe: homepage + a search page. No product detail."""
    try:
        home = _request(SITE_BASE + "/")
        if home.status_code != 200:
            return {
                "status": "blocked" if home.status_code in (403, 429) else "error",
                "http_status": home.status_code,
                "url": SITE_BASE + "/",
            }
        search = _request(SITE_BASE + "/list/?" + urlencode({"search_text": "elbise"}))
        if search.status_code != 200:
            return {
                "status": "blocked" if search.status_code in (403, 429) else "error",
                "http_status": search.status_code,
                "url": SITE_BASE + "/list/?search_text=elbise",
            }
        return {"status": "ok", "http_status": 200, "url": SITE_BASE + "/"}
    except KotonError as e:
        return {"status": "error", "http_status": None, "url": SITE_BASE + "/", "error": str(e)}
