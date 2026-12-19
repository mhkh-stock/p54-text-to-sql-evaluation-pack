"""Deterministic SAMPLE data generator for P54 (seed 54).

Karwan General Trading Wholesale is a fictional business. Every row is
synthetic, generated here with traps planted on purpose so that each
candidate-SQL defect in src/questions.py is scored against known ground
truth: cancelled/refunded/pending statuses, NULL guest customers and
NULL discounts, duplicate customer/product names, case/whitespace text
variants, boundary timestamps, and multi-payment orders (join fanout).

No LLM was run anywhere in this pack: the candidate "AI-drafted" SQL in
src/questions.py is hand-written to represent typical AI drafting errors.
"""
import csv
import random
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
SEED = 54

CITIES = ["Lahore", "Karachi", "Faisalabad", "Multan", "Rawalpindi",
          "Peshawar", "Quetta", "Gujranwala"]
REGIONS = {"Lahore": "Punjab", "Karachi": "Sindh", "Faisalabad": "Punjab",
           "Multan": "Punjab", "Rawalpindi": "Punjab", "Peshawar": "KPK",
           "Quetta": "Balochistan", "Gujranwala": "Punjab"}
SEGMENTS = ["Retail", "Wholesale", "Online Reseller"]
CHANNELS = ["Online", "Branch", "Phone", "Distributor"]
CATEGORIES = ["Groceries", "Beverages", "Household", "Personal Care",
              "Stationery", "Electronics"]
METHODS = ["Cash", "Bank Transfer", "Card", "Mobile Wallet"]
FIRST = ["Ahmed", "Fatima", "Bilal", "Ayesha", "Usman", "Zainab", "Hassan",
         "Maryam", "Ali", "Hira", "Omar", "Noor", "Hamza", "Iqra", "Shahid",
         "Rabia", "Tariq", "Sana", "Imran", "Mahnoor"]
LAST = ["Khan", "Malik", "Ahmed", "Raza", "Shah", "Butt", "Chaudhry",
        "Iqbal", "Aslam", "Nawaz", "Akhtar", "Saleem", "Farooq", "Hanif"]
PRODUCT_WORDS = {
    "Groceries": ["Basmati Rice 5kg", "Cooking Oil 3L", "Sugar 10kg",
                  "Wheat Flour 20kg", "Lentils 2kg", "Tea 950g"],
    "Beverages": ["Cola 1.5L x6", "Mineral Water 19L", "Juice 1L x12",
                  "Energy Drink x24", "Milk 1L x12"],
    "Household": ["Detergent 3kg", "Dish Soap x12", "Floor Cleaner 1L",
                  "Tissue Box x10", "Bleach 2L"],
    "Personal Care": ["Shampoo 400ml", "Soap Bar x6", "Toothpaste x12",
                      "Hand Wash 500ml"],
    "Stationery": ["A4 Paper Ream", "Ballpoint Pen x50", "Notebook x12",
                   "Stapler Pins x20"],
    "Electronics": ["LED Bulb x10", "Extension Lead 3m", "USB Cable x20",
                    "Ceiling Fan", "Electric Kettle"],
}


def variant(rng, text):
    """Plant case/whitespace variants the way real exports do."""
    r = rng.random()
    if r < 0.62:
        return text
    if r < 0.74:
        return text.upper()
    if r < 0.86:
        return text.lower()
    if r < 0.94:
        return " " + text + " "
    return text.title() if text.isupper() else text.capitalize()


def generate():
    rng = random.Random(SEED)
    RAW.mkdir(parents=True, exist_ok=True)

    # ---- customers: 240, of which the last 15 never order ----------
    customers = []
    for cid in range(1, 241):
        name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
        city = rng.choice(CITIES)
        signup = date(2024, 1, 1) + timedelta(days=rng.randrange(0, 900))
        customers.append({
            "customer_id": cid, "customer_name": name,
            "segment": variant(rng, rng.choice(SEGMENTS)),
            "city": variant(rng, city),
            "region": None if rng.random() < 0.12 else REGIONS[city],
            "email": None if rng.random() < 0.18 else f"customer{cid}@example.pk",
            "signup_date": signup.isoformat(),
        })
    # Duplicate-name trap: 6 pairs share one name, different people.
    for i in range(6):
        customers[10 + i]["customer_name"] = customers[i]["customer_name"]
    # Boundary signups: exactly on 2026-01-01 and 2026-03-31.
    for i in range(4):
        customers[30 + i]["signup_date"] = "2026-01-01"
    for i in range(3):
        customers[40 + i]["signup_date"] = "2026-03-31"

    # ---- products: 87, duplicate names, some NULL costs ------------
    products = []
    pid = 0
    for cat, names in PRODUCT_WORDS.items():
        for name in names:
            for pack in range(3):
                pid += 1
                price = rng.randrange(120, 9500, 10)
                products.append({
                    "product_id": pid, "sku": f"SKU-{pid:04d}",
                    "product_name": name if pack == 0 else name + f" (Pack {pack+1})",
                    "category": variant(rng, cat),
                    "unit_price_pkr": price,
                    "unit_cost_pkr": None if rng.random() < 0.15
                                     else int(price * rng.uniform(0.62, 0.85)),
                    "is_active": 0 if rng.random() < 0.06 else 1,
                })
    # Exact duplicate product names under different SKUs (grain trap).
    for i in range(8):
        products[20 + i]["product_name"] = products[i]["product_name"]

    # ---- orders + items + payments ---------------------------------
    orders, items, payments = [], [], []
    oid = iid = payid = 0
    start = datetime(2025, 7, 1)
    orderable = list(range(1, 226))          # 226..240 never order
    # A few products are never sold on a completed order.
    unsold = {85, 86, 87}
    sellable = [p for p in products if p["product_id"] not in unsold]

    def add_order(customer_id, when, status, channel, discount, n_lines):
        nonlocal oid, iid, payid
        oid += 1
        orders.append({
            "order_id": oid, "customer_id": customer_id,
            "ordered_at": when.strftime("%Y-%m-%d %H:%M:%S"),
            "status": status, "channel": variant(rng, channel),
            "discount_pct": discount,
        })
        total = 0
        for _ in range(n_lines):
            p = rng.choice(sellable)
            qty = rng.randint(1, 40)
            iid += 1
            items.append({
                "order_item_id": iid, "order_id": oid,
                "product_id": p["product_id"], "quantity": qty,
                "unit_price_pkr": p["unit_price_pkr"],
            })
            total += qty * p["unit_price_pkr"]
        net = round(total * (1 - (discount or 0) / 100))
        if status == "completed":
            # Installments: 1-3 paid rows (the fanout trap), sometimes
            # an extra failed attempt first.
            if rng.random() < 0.10:
                payid += 1
                payments.append({"payment_id": payid, "order_id": oid,
                                 "paid_at": when.strftime("%Y-%m-%d %H:%M:%S"),
                                 "amount_pkr": net,
                                 "method": variant(rng, rng.choice(METHODS)),
                                 "payment_status": "failed"})
            parts = rng.choices([1, 2, 3], weights=[0.55, 0.30, 0.15])[0]
            remaining = net
            for k in range(parts):
                amt = remaining if k == parts - 1 else remaining // (parts - k)
                remaining -= amt
                payid += 1
                payments.append({
                    "payment_id": payid, "order_id": oid,
                    "paid_at": (when + timedelta(days=k * 7)).strftime("%Y-%m-%d %H:%M:%S"),
                    "amount_pkr": amt,
                    "method": variant(rng, rng.choice(METHODS)),
                    "payment_status": "paid"})
        elif status == "refunded":
            payid += 1
            payments.append({"payment_id": payid, "order_id": oid,
                             "paid_at": (when + timedelta(days=5)).strftime("%Y-%m-%d %H:%M:%S"),
                             "amount_pkr": -net,
                             "method": variant(rng, rng.choice(METHODS)),
                             "payment_status": "refunded"})
        elif status == "pending":
            payid += 1
            payments.append({"payment_id": payid, "order_id": oid,
                             "paid_at": None, "amount_pkr": net,
                             "method": variant(rng, rng.choice(METHODS)),
                             "payment_status": "pending"})
        return oid

    for _ in range(2800):
        day = start + timedelta(days=rng.randrange(0, 365),
                                hours=rng.randrange(0, 24),
                                minutes=rng.randrange(0, 60),
                                seconds=rng.randrange(0, 60))
        status = rng.choices(
            ["completed", "cancelled", "refunded", "pending"],
            weights=[0.78, 0.09, 0.05, 0.08])[0]
        customer = None if rng.random() < 0.03 else rng.choice(orderable)
        discount = None if rng.random() < 0.45 else rng.choice(
            [2, 5, 5, 8, 10, 10, 12, 15])
        add_order(customer, day, status, rng.choice(CHANNELS),
                  discount, rng.choices([1, 2, 3, 4, 5],
                                        weights=[0.25, 0.35, 0.22, 0.12, 0.06])[0])

    # Planted boundary orders (date-boundary traps).
    for when in [datetime(2025, 12, 31, 23, 59, 0), datetime(2025, 12, 31, 10, 15, 0),
                 datetime(2026, 1, 1, 0, 0, 0), datetime(2026, 3, 31, 23, 45, 0),
                 datetime(2026, 6, 30, 23, 59, 0), datetime(2026, 6, 30, 9, 30, 0),
                 datetime(2026, 7, 1, 0, 0, 0)]:
        add_order(rng.choice(orderable), when, "completed", "Online", 5, 3)

    tables = {"customers": customers, "products": products, "orders": orders,
              "order_items": items, "payments": payments}
    for name, rows in tables.items():
        path = RAW / f"{name}_SAMPLE.csv"
        with open(path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            for row in rows:
                writer.writerow({k: ("" if v is None else v)
                                 for k, v in row.items()})
    return {name: len(rows) for name, rows in tables.items()}


if __name__ == "__main__":
    print(generate())
