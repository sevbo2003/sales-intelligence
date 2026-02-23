# Sales Intelligence API

## Arxitektura

- **Django + DRF** – API
- **PostgreSQL** – Asosiy ma'lumotlar bazasi, indexlar, materialized viewlar
- **Redis** – `/metrics`, `/top-products`, `/region-performance` uchun cache
- **Celery** – Orqa fonda ETL, materialized view yangilash
- **Polars** – Tez ETL (lazy mode)
- **COPY** – Katta datasetlar uchun bulk insert (ORM emas)

## Arxitektura strategiyalari

### Katta datasetni tez ishlash strategiyasi

100k+ qator bilan ishlash uchun qo'llaniladigan yondashuvlar:

1. **Indexes** – `order_date`, `region`, `product_id` va `(region, order_date)` bo'yicha B-tree indexlar. O(log n) qidiruv va tez filter.
2. **Materialized views** – `core_sale` ustida og'ir agregatsiyalarni oldindan hisoblab, natijani saqlaydi. Har safar to'liq scan o'rniga bir necha qator o'qiladi.
3. **Raw SQL** – Django ORM o'rniga og'ir aggregationlar uchun to'g'ridan-to'g'ri SQL. Kamroq overhead.
4. **PostgreSQL COPY** – Import paytida `bulk_create` o'rniga COPY. 100k qator uchun sekundlar, ORM bilan daqiqalar.
5. **Polars** – ETL uchun Pandas o'rniga Polars (lazy mode). Yirik fayllarni tezroq qayta ishlash.

### Caching qayerda ishlatiladi

| Endpoint | Cache | Shart |
|----------|-------|-------|
| `GET /api/metrics` | ✅ Redis | Filter yo'q (start_date, end_date, region) |
| `GET /api/top-products` | ✅ Redis | Filter yo'q va limit=10 |
| `GET /api/region-performance` | ✅ Redis | Sana filteri yo'q |
| `GET /api/sales-trend` | ❌ | Har doim dinamik |
| `GET /api/forecast` | ❌ | Har doim dinamik |

- **TTL**: 5 daqiqa (300 sekund)
- **Backend**: Redis (`django-redis`)
- Filter bo'lsa cache ishlatilmaydi – har bir kombinatsiya alohida, cache effekti past bo'ladi

### Async vs Sync qachon ishlatiladi

| Vazifa | Usul | Sabab |
|-------|------|-------|
| API so'rovlar | **Sync** | HTTP request-response. Tez (millisekundlar). |
| `import_sales` (CLI) | **Sync** | Bitta command, bajarilgach tugaydi. |
| Katta import (100k+) | **Async (Celery)** | `import_sales_async.delay()`. Web worker bloklanmasin, timeout yo'q. |
| Materialized view refresh | **Async (Celery Beat)** | Har soat avtomatik. Asosiy appdan ajratilgan. |
| ETL, CSV qayta ishlash | **Sync yoki Async** | Kichik fayl → sync. Katta fayl → Celery task. |

**Async qachon:** Uzoq davom etadigan ishlar (import, refresh, reportlar). Web request timeoutdan oldin tugashi kerak.

### Batch processing

1. **Product upsert** – `bulk_create`. Dimension jadval kichik, ORM batch qiladi.
2. **Sale insert** – PostgreSQL **COPY**. Barcha qatorlar bir marta yoziladi, ORM emas.
3. **Polars** – Faylni lazy o'qiydi, tozalash va hisoblash bir passda, keyin `collect()`.
4. **Celery Beat** – `refresh_materialized_views` har soat batch sifatida barcha materialized viewlarni yangilaydi.

Import pipeline: `load_and_clean_csv()` → `dataframe_to_copy_buffer()` → `cursor.copy()` – barcha qatorlar bir batchda.

## Ma'lumotlar bazasi sxemasi

![DB Schema](media/dbscheme.png)

**Jadvallar:** `core_product` (mahsulotlar) → `core_sale` (savdolar, product_id orqali bog'langan)


| Endpoint | Cached | Description |
|----------|--------|-------------|
| `GET /api/metrics` | Yes (no filters) | Total orders, revenue, profit |
| `GET /api/top-products` | Yes (no filters) | Top products by revenue |
| `GET /api/sales-trend` | No | Monthly revenue trend |
| `GET /api/region-performance` | Yes (no date filter) | Revenue by region |
| `GET /api/forecast` | No | Revenue forecast (linear regression) |

Query params: `start_date`, `end_date`, `region`, `limit`, `months`

---

📊 **Biznes insightlari:** [docs/BUSINESS_INSIGHTS.md](docs/BUSINESS_INSIGHTS.md) – SQL so'rovlar + DB natijalari. Yangilash: `python manage.py export_business_insights`
