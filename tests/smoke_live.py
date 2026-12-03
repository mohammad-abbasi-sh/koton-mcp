"""Daily smoke probe (CI): search + one product + categories + stores + health.

Run with:  python tests/smoke_live.py
Exit 0 = site reachable, exit 1 = blocked/error (visible in CI).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from koton_mcp.server import (  # noqa: E402
    koton_category_products,
    koton_get_product,
    koton_health,
    koton_list_categories,
    koton_list_stores,
    koton_price_stats,
    koton_search_products,
)


def main() -> int:
    try:
        res = json.loads(koton_search_products("elbise", limit=5))
        assert "error" not in res, res.get("error")
        assert res["total"] > 1000
        assert res["count"] == 5
        pr = json.loads(koton_get_product(res["products"][0]["url"]))
        assert "error" not in pr, pr.get("error")
        assert pr["price_try"] > 0
        assert pr["brand"] == "Koton"
        assert pr["sizes"]
        cats = json.loads(koton_list_categories())
        assert "error" not in cats, cats.get("error")
        assert cats["total"] == 311
        cat = json.loads(koton_category_products("kadin-elbise", limit=3))
        assert "error" not in cat, cat.get("error")
        assert cat["count"] == 3
        assert cat["total"] > 1000
        stats = json.loads(koton_price_stats(query="elbise", limit=10))
        assert "error" not in stats, stats.get("error")
        assert stats["count"] == 10
        assert stats["min_try"] > 0
        stores = json.loads(koton_list_stores(city="İstanbul", limit=3))
        assert "error" not in stores, stores.get("error")
        assert stores["count"] == 3
        assert stores["filtered"] > 10
        health = json.loads(koton_health())
        assert health["status"] == "ok", health
        print(
            f"SMOKE OK: search elbise total={res['total']} | "
            f"product {pr['name'][:40]} {pr['price_try']} TL | "
            f"categories={cats['total']} | İstanbul stores={stores['filtered']} | "
            f"health ok"
        )
        return 0
    except Exception as e:  # noqa: BLE001 — smoke must report, not crash silently
        print(f"SMOKE FAIL: {type(e).__name__}: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
