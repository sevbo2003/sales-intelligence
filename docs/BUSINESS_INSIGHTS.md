# Biznes insightlari

Savdolar haqida foydali savollarga javoblar. Hammasi `core_sale` jadvalidagi ma'lumotlar asosida.

*Natijalarni yangilash: `python manage.py export_business_insights`*

---

## 1. Qaysi kategoriya eng foydali?

Bu so'rov kategoriyalarni foyda (profit) bo'yicha tartiblaydi. Eng yuqorida eng ko'p pul keltirayotgan kategoriya turadi.

```sql
SELECT
    category,
    SUM(profit)::float AS total_profit,
    SUM(revenue)::float AS total_revenue,
    COUNT(DISTINCT order_id) AS orders
FROM core_sale
GROUP BY category
ORDER BY total_profit DESC
LIMIT 10;
```

**Natija:**

| category | total_profit | total_revenue | orders |
| --- | --- | --- | --- |
| Accessories | 0.00 | 786,958.69 | 11983 |
| Electronics | 0.00 | 51,711,459.95 | 35963 |
| Fashion | 0.00 | 1,570,428.99 | 23961 |
| Furniture | 0.00 | 9,202,284.41 | 24074 |
| Stationery | 0.00 | 67,688.11 | 24019 |

**Nima uchun kerak?** Qaysi kategoriyaga ko'proq investitsiya qilish, omborda qaysi mahsulotlarni ko'p saqlash va marketing byudjetini qayerga yo'naltirish – buni ko'rsatadi.

---

## 2. Qaysi region zarar keltiryapti?

Bu yerda faqat zarar ko'rsatayotgan regionlar chiqadi – ya'ni profit salbiy bo'lganlar.

```sql
SELECT
    region,
    SUM(profit)::float AS total_profit,
    SUM(revenue)::float AS total_revenue,
    SUM(quantity) AS quantity_sold
FROM core_sale
GROUP BY region
HAVING SUM(profit) < 0
ORDER BY total_profit ASC;
```

**Natija:**

*hech qaysi region zarar ko‘rsatmayapti.*

**Nima uchun kerak?** Qayerda muammo borligini bilish uchun. Narxni oshirish, logistikani o'zgartirish yoki u yerdan chiqish haqida qaror qabul qilishda yordam beradi.

---

## 3. Qaysi kunlarda savdo yuqori?

Haftaning qaysi kunlari savdo va daromad ko'proq – buni ko'rsatadi.

```sql
SELECT
    EXTRACT(ISODOW FROM order_date)::int AS day_of_week,
    TRIM(TO_CHAR(order_date, 'Day')) AS day_name,
    SUM(revenue)::float AS revenue,
    COUNT(DISTINCT order_id) AS orders
FROM core_sale
GROUP BY EXTRACT(ISODOW FROM order_date), TO_CHAR(order_date, 'Day')
ORDER BY revenue DESC;
```

**Natija:**

| day_of_week | day_name | revenue | orders |
| --- | --- | --- | --- |
| 6 | Saturday | 9,240,685.94 | 17177 |
| 4 | Thursday | 9,214,225.06 | 17295 |
| 7 | Sunday | 9,110,296.49 | 17266 |
| 2 | Tuesday | 9,071,188.51 | 17116 |
| 3 | Wednesday | 8,975,182.41 | 17374 |
| 1 | Monday | 8,973,981.30 | 17003 |
| 5 | Friday | 8,753,260.44 | 16769 |

**Nima uchun kerak?** Reklamalar va kampaniyalarni qaysi kunlarda ishga tushirish yaxshiroq – buni aniqlash uchun. Eng ishonchli kunlarda ko'proq budget ajratish mumkin.

---

## 4. Qaysi mahsulotlarni reklama qilish kerak?

**A) Foyda yuqori, lekin savdo past** – bunday mahsulotlarni reklama qilsang, savdoni oshirish osonroq.

```sql
SELECT
    product_id,
    category,
    SUM(quantity)::int AS total_quantity,
    SUM(profit)::float AS total_profit,
    ROUND((SUM(profit) / NULLIF(SUM(quantity), 0))::numeric, 2)::float AS profit_per_unit
FROM core_sale
GROUP BY product_id, category
ORDER BY profit_per_unit DESC NULLS LAST, total_quantity ASC
LIMIT 15;
```

**Natija:**

| product_id | category | total_quantity | total_profit | profit_per_unit |
| --- | --- | --- | --- | --- |
| P003 | Electronics | 35325 | 0.00 | 0.00 |
| P010 | Fashion | 35706 | 0.00 | 0.00 |
| P004 | Furniture | 35855 | 0.00 | 0.00 |
| P006 | Stationery | 35873 | 0.00 | 0.00 |
| P001 | Electronics | 36008 | 0.00 | 0.00 |
| P007 | Stationery | 36039 | 0.00 | 0.00 |
| P002 | Electronics | 36059 | 0.00 | 0.00 |
| P009 | Fashion | 36087 | 0.00 | 0.00 |
| P008 | Accessories | 36202 | 0.00 | 0.00 |
| P005 | Furniture | 36459 | 0.00 | 0.00 |

**B) Eng ko'p sotiladigan mahsulotlar** – bestsellerlar, reklama bilan yanada oshirish mumkin. API: `GET /api/top-products`

```sql
SELECT
    product_id,
    category,
    SUM(revenue) AS total_revenue,
    SUM(profit) AS total_profit,
    SUM(quantity) AS total_quantity
FROM core_sale
GROUP BY product_id, category
ORDER BY total_revenue DESC
LIMIT 10;
```

**Qisqacha:** A – yuqori margin, past savdo (reklama uchun yaxshi). B – bestsellerlar.

---

## So'rovlarni qanday ishlatish?

- **Natijalarni yangilash:** `python manage.py export_business_insights`
- **Docker:** `docker compose exec app python manage.py export_business_insights`
- **API:** `GET /api/business-insights` – barcha insightlarni bir so'rovda
