# koton-mcp 🇹🇷

[![mohammad-abbasi-sh/koton-mcp MCP server](https://glama.ai/mcp/servers/mohammad-abbasi-sh/koton-mcp/badges/score.svg)](https://glama.ai/mcp/servers/mohammad-abbasi-sh/koton-mcp)

mcp-name: io.github.mohammad-abbasi-sh/koton-mcp

سرور MCP غیررسمی و **فقط‌خواندنی** برای **Koton** (koton.com) — خرده‌فروش بزرگ مد ترکیه (تأسیس ۱۹۸۸، بیش از ۵۰۰ فروشگاه، بیش از ۲۰٬۰۰۰ کالا در سال؛ ۲٫۹۴ میلیون بازدید در ماه، رتبهٔ ۴۰۰ ترکیه): جست‌وجوی کالا، جزئیات کامل کالا، فهرست دسته‌ها، فهرست کامل دسته‌بندی، آمار قیمت و مکان‌یاب فروشگاه.

> بخشی از «کارخانهٔ MCP ترکیه» (خط لوله به سبک سپهر). وابسته به Koton نیست.

## برای ایجنت‌های هوش مصنوعی

به پیکربندی کلاینت MCP خود اضافه کنید (stdio):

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

یا به‌صورت محلی اجرا کنید: `python -m koton_mcp.server` (نیازمند `mcp<2` و `curl-cffi`).

## ابزارها

| ابزار | توضیح |
|------|-------|
| `koton_search_products` | جست‌وجوی کالا با کلیدواژهٔ ترکی — ‏`query` مثلاً `elbise` (۳٬۳۱۵ نتیجه)، ‏`sort`: default / price / -price / newcomers |
| `koton_get_product` | جزئیات کامل یک کالا — ‏`product`: آدرس koton.com یا مسیر آن |
| `koton_category_products` | کالاهای یک دسته — ‏`category`: مثلاً `kadin-elbise` (۲٬۳۵۹ کالا) |
| `koton_list_categories` | فهرست کامل دسته‌بندی (۳۱۱ دسته) با نام‌های ترکی و گروه‌ها |
| `koton_price_stats` | آمار قیمت برای یک جست‌وجو یا دسته (کمترین/میانه/میانگین/بیشترین، به لیر) |
| `koton_list_stores` | فروشگاه‌های Koton (۳۹۳ فروشگاه)، با فیلتر اختیاری ‏`city` (مثلاً `İstanbul`) |
| `koton_health` | بررسی اینکه آیا Koton در حال حاضر در دسترس است |

خروجی نمونه (`koton_get_product` / Askılı Elbise):

```json
{"name": "Askılı Elbise", "price_try": 1499.99, "currency": "TRY",
 "availability": "InStock", "in_stock": true, "brand": "Koton",
 "color": "Pembe", "sku": "8682660244578", "base_code": "1YAK84737FK",
 "stock": 1, "sizes": [{"size": "XS", "sku": "8682660244592"},
 {"size": "S", "sku": "8682660244578"}, {"size": "M", "sku": "8682660244561"}]}
```

نکته‌ها:
- داده‌ها از صفحه‌های سرور-رندرشدهٔ خود فروشگاه می‌آیند (Akinon Omnishop، بدون کلید و بدون ورود): صفحه‌های فهرست برای هر کالا یک بلوک JSON پنهان دارند (نام، قیمت روز به لیر، موجودی، رنگ، سایز، دسته‌بندی، کد پایه) و صفحه‌های جزئیات، JSON-LD از نوع Product به‌همراه فهرست سایزها با SKU مخصوص هر سایز دارند.
- دو محدودیت صادقانه، هر دو در ۲۰۲۶-۱۲-۰۳ به‌صورت زنده تأیید شده‌اند: سایت نظر مشتری ندارد (ابزار امتیازدهی وجود ندارد) و سابقهٔ تخفیف برای هر کالا وجود ندارد — قیمت نمایش‌داده‌شده قیمت روز قفسه است. فهرست‌ها در هر صفحه ۲۴ کالا نشان می‌دهند.
- فروشگاه پشت Akamai است: curl ساده خطای HTTP 403 می‌گیرد، پس انتقال با جعل TLS کروم همراه با چرخش اثر انگشت و تلاش مجدد انجام می‌شود. درخواست‌ها با فاصلهٔ حدود ۱٫۵ ثانیه فرستاده می‌شوند.
- قیمت‌ها قیمت روز قفسه به لیر هستند و با کمپین‌ها تغییر می‌کنند — پیش از خرید، از سایت رسمی تأیید کنید.

## توسعه

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2" "curl-cffi>=0.7,<1.0" pytest
.venv/bin/python -m pytest tests/test_parse.py -q   # آفلاین، با فیکسچرهای ضبط‌شده
.venv/bin/python -m pytest tests/test_live.py -q    # زنده، در برابر koton.com
.venv/bin/python tests/smoke_live.py                # تست دود روزانه
```

## مجوز

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — برای استفادهٔ شخصی و غیرتجاری رایگان است؛ استفادهٔ تجاری نیازمند مجوز جداگانه است.

Built by [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh) — [Almanibama](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)
