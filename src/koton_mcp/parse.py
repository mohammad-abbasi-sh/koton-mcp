"""Parsers for koton_mcp — stdlib only (re, json, html, statistics).

Data sources (all server-rendered, verified live 2026-12-03):
- Listing pages (/list/?search_text=... and /<slug>/): one hidden
  js-insider-product JSON block + one js-ga4-product-item JSON block per
  product card (24/page, same order), plus a .js-result-count total
  ("3.315 Ürün" — Turkish thousands separator).
- Detail pages: schema.org Product JSON-LD + the same two JSON blocks +
  the size select (name="size_code", per-size data-sku) + BreadcrumbList.
- Categories sitemap: 311 <loc> URLs.
- Stores page: 393 server-rendered js-stores entries.
"""
from __future__ import annotations

import html as _html
import json
import re
import statistics
from urllib.parse import unquote

SITE_BASE = "https://www.koton.com"

_TR_MAP = str.maketrans({
    "İ": "i", "I": "ı", "Ş": "ş", "Ğ": "ğ", "Ü": "ü", "Ö": "ö", "Ç": "ç",
})

# ASCII slug word -> Turkish display word (from the 311-sitemap vocabulary).
_WORDS = {
    "abiye": "Abiye", "aksesuar": "Aksesuar", "aksesuarlari": "Aksesuarları",
    "alt": "Alt", "alti": "Altı", "atki": "Atkı", "atlet": "Atlet",
    "ayakkabi": "Ayakkabı", "battaniyesi": "Battaniyesi", "bebek": "Bebek",
    "bere": "Bere", "bermuda": "Bermuda", "beyaz": "Beyaz", "bikini": "Bikini",
    "blazer": "Blazer", "bluz": "Bluz", "body": "Body", "bodysuit": "Bodysuit",
    "bolero": "Bolero", "bot": "Bot", "boxer": "Boxer", "canta": "Çanta",
    "ceket": "Ceket", "cocuk": "Çocuk", "corap": "Çorap", "cuzdan": "Cüzdan",
    "deniz": "Deniz", "deri": "Deri", "dezenfektan": "Dezenfektan",
    "dis": "Dış", "elbise": "Elbise", "eldiven": "Eldiven", "erkek": "Erkek",
    "esofman": "Eşofman", "etek": "Etek", "evcil": "Evcil", "gecelik": "Gecelik",
    "giyim": "Giyim", "gomlek": "Gömlek", "gozlugu": "Gözlüğü",
    "gunes": "Güneş", "hayvan": "Hayvan", "hirka": "Hırka", "ic": "İç",
    "jean": "Jean", "kaban": "Kaban", "kadin": "Kadın", "kazak": "Kazak",
    "kemer": "Kemer", "kimono": "Kimono", "kirtasiye": "Kırtasiye",
    "kiyafetleri": "Kıyafetleri", "kiz": "Kız", "kolonya": "Kolonya",
    "kostum": "Kostüm", "kot": "Kot", "kozmetik": "Kozmetik",
    "kravat": "Kravat", "kulot": "Külot", "kupe": "Küpe", "maske": "Maske",
    "mayo": "Mayo", "mendil": "Mendil", "mont": "Mont", "oje": "Oje",
    "panco": "Panço", "pantolon": "Pantolon", "papyon": "Papyon",
    "parfum": "Parfüm", "parka": "Parka", "pijama": "Pijama", "plaj": "Plaj",
    "polo": "Polo", "saat": "Saat", "sabahlik": "Sabahlık", "sac": "Saç",
    "sal": "Şal", "sandalet": "Sandalet", "sapka": "Şapka", "set": "Set",
    "sort": "Şort", "sortu": "Şortu", "spor": "Spor", "sporcu": "Sporcu",
    "spreyi": "Spreyi", "sutyen": "Sütyen", "sutyeni": "Sütyeni",
    "suveter": "Süveter", "sweatshirt": "Sweatshirt", "taki": "Takı",
    "takim": "Takım", "takimi": "Takımı", "tayt": "Tayt", "terlik": "Terlik",
    "tisort": "Tişört", "trenckot": "Trençkot", "tulum": "Tulum",
    "tunik": "Tunik", "ust": "Üst", "ve": "ve", "vucut": "Vücut",
    "yagmurluk": "Yağmurluk", "yelek": "Yelek", "yuzuk": "Yüzük",
}


def tr_fold(s: str) -> str:
    """Turkish-insensitive fold for matching (İ/I -> i/ı, Ş -> ş, ...)."""
    return (s or "").translate(_TR_MAP).lower()


def _clean(s: str | None) -> str:
    if not s:
        return ""
    return re.sub(r"\s+", " ", _html.unescape(s)).strip()


def _to_float(value) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _json_blocks(html: str, marker: str) -> list[dict]:
    """Hidden JSON blocks: <div class="<marker>" ...>{...}</div> (flat JSON)."""
    out = []
    for m in re.finditer(
        r'<div class="' + re.escape(marker) + r'"[^>]*>\s*(\{.*?\})\s*</div>',
        html, re.S,
    ):
        try:
            out.append(json.loads(m.group(1)))
        except json.JSONDecodeError:
            continue
    return out


def _total_from_listing(html: str) -> int | None:
    m = re.search(r'js-result-count[^>]*>\s*([\d.,]+)\s*Ürün', html)
    if not m:
        return None
    try:
        return int(m.group(1).replace(".", "").replace(",", ""))
    except ValueError:
        return None


def _listing_product(insider: dict, ga4: dict | None) -> dict:
    ga4 = ga4 or {}
    price = _to_float(insider.get("unit_sale_price"))
    original = _to_float(insider.get("unit_price"))
    categories = [c for c in (insider.get("taxonomy") or []) if c]
    if not categories:
        categories = [
            ga4.get(f"item_category{i}")
            for i in ("", "2", "3", "4", "5")
        ]
        categories = [c for c in categories if c]
    return {
        "name": _clean(insider.get("name")),
        "url": insider.get("url") or "",
        "price_try": price,
        "original_price_try": original if original != price else None,
        "base_code": ga4.get("base_code") or "",
        "sku": str(insider.get("id") or ga4.get("item_id") or ""),
        "stock": insider.get("stock"),
        "color": _clean(insider.get("color")),
        "size": _clean(insider.get("size")),
        "categories": categories,
        "season": ga4.get("item_season") or "",
        "image_url": insider.get("product_image_url") or "",
    }


def parse_listing_html(html: str, limit: int = 10) -> dict:
    """Parse one listing page (search or category): 24 products/page."""
    insiders = _json_blocks(html, "js-insider-product")
    ga4s = _json_blocks(html, "js-ga4-product-item")
    products = []
    seen: set[str] = set()
    for i, insider in enumerate(insiders):
        if not insider.get("name") or not insider.get("url"):
            continue
        url = insider["url"]
        if url in seen:
            continue
        seen.add(url)
        ga4 = ga4s[i] if i < len(ga4s) else None
        products.append(_listing_product(insider, ga4))
        if len(products) >= limit:
            break
    return {
        "total": _total_from_listing(html),
        "count": len(products),
        "products": products,
    }


def _ld_json(html: str, want_type: str) -> dict | None:
    for m in re.finditer(
        r'<script type="application/ld\+json">(.*?)</script>', html, re.S
    ):
        try:
            data = json.loads(m.group(1).strip())
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict) and data.get("@type") == want_type:
            return data
    return None


def _balanced_json(html: str, start_marker: str) -> dict | None:
    """Extract a possibly-nested JSON object starting at `start_marker`
    by brace matching (used for the detail page's analytics-data block)."""
    i = html.find(start_marker)
    if i < 0:
        return None
    j = html.find("{", i)
    if j < 0:
        return None
    depth = 0
    in_str = False
    esc = False
    for k in range(j, len(html)):
        ch = html[k]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
        elif ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(html[j:k + 1])
                except json.JSONDecodeError:
                    return None
    return None


def parse_product_detail(html: str) -> dict:
    """Parse one product-detail page.

    Detail pages carry different hidden blocks than listings: the
    insider-analytics-data JSON (taxonomy, prices, stock, colour,
    size) and the analytics-data productViewed payload (base_code in
    dimension10), plus schema.org Product JSON-LD and the size select.
    """
    ld = _ld_json(html, "Product") or {}
    insiders = _json_blocks(html, "insider-analytics-data")
    if not insiders:
        insiders = _json_blocks(html, "js-insider-product")
    insider = insiders[0] if insiders else {}
    ga4s = _json_blocks(html, "js-ga4-product-item")
    ga4 = ga4s[0] if ga4s else {}
    viewed = _balanced_json(html, '"type": "productViewed"') or {}
    # _balanced_json starts at the first "{" after the marker, i.e. the
    # payload object itself — accept both shapes.
    payload_products = viewed.get("products") or (viewed.get("payload") or {}).get("products") or []
    viewed_product = payload_products[0] if payload_products else {}
    offers = ld.get("offers") or {}
    price = _to_float(offers.get("price"))
    if price is None:
        price = _to_float(insider.get("unit_sale_price"))
    original = _to_float(insider.get("unit_price"))
    availability = (offers.get("availability") or "").rsplit("/", 1)[-1]
    # Sizes: the size select (name="size_code") carries per-size data-sku.
    sizes = []
    m = re.search(
        r'<pz-select[^>]*name="size_code"[^>]*>(.*?)</pz-select>', html, re.S
    )
    if m:
        for om in re.finditer(
            r'<option value="([^"]*)"(?:\s+data-sku="([^"]*)")?[^>]*>\s*([^<]+?)\s*</option>',
            m.group(1),
        ):
            value, sku, label = om.group(1), om.group(2) or "", _clean(om.group(3))
            if not value or label in ("Beden Seçiniz",):
                continue
            sizes.append({"size": label, "sku": sku})
    breadcrumb = _ld_json(html, "BreadcrumbList") or {}
    crumbs = [
        _clean(el.get("name"))
        for el in (breadcrumb.get("itemListElement") or [])
        if isinstance(el, dict) and el.get("name")
    ]
    meta = re.search(r'name="description" content="([^"]+)"', html)
    categories = [c for c in (insider.get("taxonomy") or []) if c]
    if not categories:
        categories = [
            ga4.get(f"item_category{i}") for i in ("", "2", "3", "4", "5")
        ]
        categories = [c for c in categories if c]
    if not categories and viewed_product.get("category"):
        categories = [_clean(viewed_product["category"])]
    return {
        "name": _clean(ld.get("name")) or _clean(insider.get("name")),
        "url": ld.get("url") or insider.get("url") or "",
        "price_try": price,
        "original_price_try": original if original != price else None,
        "currency": offers.get("priceCurrency") or insider.get("currency") or "TRY",
        "availability": availability or None,
        "in_stock": availability.lower() == "instock" if availability else None,
        "brand": _clean(ld.get("brand")) or _clean(insider.get("brand")),
        "color": _clean(ld.get("color")) or _clean(insider.get("color")),
        "sku": str(ld.get("sku") or insider.get("id") or ""),
        "base_code": ga4.get("base_code") or viewed_product.get("dimension10") or "",
        "stock": insider.get("stock"),
        "categories": categories,
        "season": ga4.get("item_season") or "",
        "sizes": sizes,
        "description": _clean(meta.group(1)) if meta else _clean(ld.get("description")),
        "images": ld.get("image") or (
            [insider["product_image_url"]] if insider.get("product_image_url") else []
        ),
        "breadcrumb": crumbs,
    }


def slug_name(slug: str) -> str:
    """ASCII category slug -> Turkish display name (kadin-elbise -> Kadın Elbise)."""
    slug = re.sub(r"-\d+$", "", slug.strip("/").split("/")[-1])
    return " ".join(_WORDS.get(w, w.capitalize()) for w in slug.split("-") if w)


def _slug_group(slug: str) -> str:
    s = slug.strip("/")
    if s.startswith("kiz-bebek"):
        return "Kız Bebek"
    if s.startswith("erkek-bebek"):
        return "Erkek Bebek"
    if s.startswith("kiz-cocuk"):
        return "Kız Çocuk"
    if s.startswith("erkek-cocuk"):
        return "Erkek Çocuk"
    if s.startswith("kadin"):
        return "Kadın"
    if s.startswith("erkek"):
        return "Erkek"
    if s.startswith("bebek"):
        return "Bebek"
    if s.startswith("cocuk"):
        return "Çocuk"
    return "Diğer"


def parse_categories_sitemap(xml: str) -> dict:
    """Parse the official categories sitemap (311 URLs)."""
    urls = re.findall(r"<loc>([^<]+)</loc>", xml)
    categories = []
    seen: set[str] = set()
    for url in urls:
        url = url.strip()
        if not url.startswith(SITE_BASE + "/"):
            continue
        slug = url[len(SITE_BASE):].strip("/")
        if not slug or slug in seen or "/" in slug:
            continue
        seen.add(slug)
        categories.append({
            "slug": slug,
            "name": slug_name(slug),
            "group": _slug_group(slug),
            "url": url,
        })
    return {"total": len(categories), "count": len(categories), "categories": categories}


def parse_stores(html: str, city: str | None = None, limit: int = 20) -> dict:
    """Parse the stores page (393 server-rendered entries)."""
    entries = list(re.finditer(
        r'title="([^"]+)" id="\d+" class="js-stores stores__info" data-city="(\d+)"',
        html,
    ))
    stores = []
    for idx, m in enumerate(entries):
        chunk = html[m.start(): entries[idx + 1].start() if idx + 1 < len(entries) else len(html)]
        name = _clean(m.group(1))
        address = _clean(
            (re.search(r'class="stores__address">\s*(.*?)\s*</div>', chunk, re.S) or [None, ""])[1]
        )
        city_raw = _clean(
            (re.search(r'class="stores__city">\s*(.*?)\s*</div>', chunk, re.S) or [None, ""])[1]
        )
        phone = (re.search(r'data-clipboard-text="([^"]+)"', chunk) or [None, ""])[1]
        maps = re.search(
            r'href="(https://www\.google\.com/maps/search/\?api=1&query=([\d.,-]+))"', chunk
        )
        lat = lng = None
        if maps:
            parts = maps.group(2).split(",")
            if len(parts) == 2:
                lat, lng = _to_float(parts[0]), _to_float(parts[1])
        city_text = city_raw.replace(" -", " - ").strip()
        stores.append({
            "name": name,
            "address": address,
            "city": city_text,
            "phone": phone or "",
            "maps_url": maps.group(1) if maps else "",
            "latitude": lat,
            "longitude": lng,
        })
    total = len(stores)
    if city:
        needle = tr_fold(city)
        stores = [
            s for s in stores
            if needle in tr_fold(s["city"]) or needle in tr_fold(s["name"])
        ]
    return {"total": total, "filtered": len(stores), "count": min(len(stores), limit),
            "stores": stores[:limit]}


def price_stats(prices: list[float]) -> dict:
    """min / median / mean / max over a list of TRY prices."""
    vals = [p for p in prices if p]
    if not vals:
        return {"count": 0, "min_try": None, "median_try": None,
                "mean_try": None, "max_try": None}
    return {
        "count": len(vals),
        "min_try": min(vals),
        "median_try": round(statistics.median(vals), 2),
        "mean_try": round(statistics.mean(vals), 2),
        "max_try": max(vals),
    }
