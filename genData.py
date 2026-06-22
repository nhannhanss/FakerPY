"""
Project 03 - Python in Data
Generate synthetic E-commerce OLTP data using Faker and load into MySQL.

"""

import random
from datetime import timedelta
import os
from dotenv import load_dotenv
import mysql.connector
from faker import Faker

load_dotenv()  
# ─────────────────────────────────────────────
# 0. CONFIG — chỉnh thông tin kết nối ở đây
# ─────────────────────────────────────────────
DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "port": int(os.getenv("DB_PORT")),
    "database": os.getenv("DB_NAME"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
}

fake = Faker()
random.seed(42)
Faker.seed(42)

# ─────────────────────────────────────────────
# 1. CREATE TABLES  (MySQL syntax)
# ─────────────────────────────────────────────
DDL_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS brand (
        brand_id   INT AUTO_INCREMENT PRIMARY KEY,
        brand_name VARCHAR(100) NOT NULL,
        country    VARCHAR(50),
        created_at DATETIME
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS category (
        category_id        INT AUTO_INCREMENT PRIMARY KEY,
        category_name      VARCHAR(100) NOT NULL,
        parent_category_id INT DEFAULT NULL,
        level              SMALLINT,
        created_at         DATETIME,
        FOREIGN KEY (parent_category_id) REFERENCES category(category_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS seller (
        seller_id   INT AUTO_INCREMENT PRIMARY KEY,
        seller_name VARCHAR(150) NOT NULL,
        join_date   DATE,
        seller_type VARCHAR(50),
        rating      DECIMAL(2,1),
        country     VARCHAR(50)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS product (
        product_id     INT AUTO_INCREMENT PRIMARY KEY,
        product_name   VARCHAR(200) NOT NULL,
        category_id    INT,
        brand_id       INT,
        seller_id      INT,
        price          DECIMAL(12,2),
        discount_price DECIMAL(12,2),
        stock_qty      INT,
        rating         FLOAT,
        created_at     DATETIME,
        is_active      TINYINT(1),
        FOREIGN KEY (category_id) REFERENCES category(category_id),
        FOREIGN KEY (brand_id)    REFERENCES brand(brand_id),
        FOREIGN KEY (seller_id)   REFERENCES seller(seller_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS promotion (
        promotion_id   INT AUTO_INCREMENT PRIMARY KEY,
        promotion_name VARCHAR(100),
        promotion_type VARCHAR(50),
        discount_type  VARCHAR(20),
        discount_value DECIMAL(10,2),
        start_date     DATE,
        end_date       DATE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS promotion_product (
        promo_product_id INT AUTO_INCREMENT PRIMARY KEY,
        promotion_id     INT,
        product_id       INT,
        created_at       DATETIME,
        FOREIGN KEY (promotion_id) REFERENCES promotion(promotion_id),
        FOREIGN KEY (product_id)   REFERENCES product(product_id)
    )
    """,
]

# ─────────────────────────────────────────────
# 2. DATA GENERATION
# ─────────────────────────────────────────────

def generate_brands(n=20):
    rows = []
    for _ in range(n):
        rows.append((
            fake.company(),
            fake.country(),
            fake.date_time_this_decade(),
        ))
    return rows


def generate_categories():
    """
    10 categories với hierarchy cha-con.
    5 main (level=1, parent=NULL) + 5 sub (level=2)
    """
    MAIN_CATEGORIES = [
        "Electronics", "Fashion", "Home & Living", "Sports", "Beauty"
    ]
    SUB_CATEGORIES = {
        "Electronics":   "Mobile Phones",
        "Fashion":       "Men's Clothing",
        "Home & Living": "Kitchen",
        "Sports":        "Outdoor Gear",
        "Beauty":        "Skincare",
    }
    rows = []
    for name in MAIN_CATEGORIES:
        rows.append((name, None, 1, fake.date_time_this_year()))
    for parent_name, sub_name in SUB_CATEGORIES.items():
        rows.append((sub_name, parent_name, 2, fake.date_time_this_year()))
    return rows


def generate_sellers(n=25):
    SELLER_TYPES = ["Official", "Marketplace"]
    rows = []
    for _ in range(n):
        rows.append((
            fake.company(),
            fake.date_between(start_date="-5y", end_date="today"),
            random.choice(SELLER_TYPES),
            round(random.uniform(3, 5), 1),
            "Vietnam",
        ))
    return rows


def generate_products(n=2000, brand_ids=None, category_ids=None, seller_ids=None):
    rows = []
    for _ in range(n):
        price = round(random.uniform(100_000, 50_000_000), 2)
        discount_price = round(price * random.uniform(0.7, 1.0), 2)
        created_at = fake.date_time_between(start_date="-3y", end_date="now")
        rows.append((
            fake.catch_phrase(),
            random.choice(category_ids),
            random.choice(brand_ids),
            random.choice(seller_ids),
            price,
            discount_price,
            random.randint(0, 500),
            round(random.uniform(3, 5), 1),
            created_at,
            random.choice([1, 0]),   # TINYINT(1) thay cho BOOLEAN
        ))
    return rows


def generate_promotions(n=10):
    PROMO_TYPES    = ["product", "category", "seller", "flash_sale", "bundle"]
    DISCOUNT_TYPES = ["percentage", "fixed_amount"]
    PROMO_NAMES    = [
        "9.9 Mega Sale", "11.11 Super Sale", "Year-End Clearance",
        "Flash Friday", "Summer Deals", "Tet Holiday Sale",
        "Back to School", "Double Day", "VIP Member Week", "Brand Festival",
    ]
    rows = []
    for i in range(n):
        start  = fake.date_between(start_date="-2y", end_date="today")
        end    = start + timedelta(days=random.randint(30, 50))
        d_type = random.choice(DISCOUNT_TYPES)
        d_val  = round(random.uniform(5, 30), 2) if d_type == "percentage" \
                 else round(random.uniform(10_000, 200_000), 2)
        rows.append((
            PROMO_NAMES[i],
            random.choice(PROMO_TYPES),
            d_type,
            d_val,
            start,
            end,
        ))
    return rows


def generate_promotion_products(n=100, promo_ids=None, product_ids=None):
    pairs = set()
    rows  = []
    while len(rows) < n:
        pid  = random.choice(promo_ids)
        prod = random.choice(product_ids)
        if (pid, prod) not in pairs:
            pairs.add((pid, prod))
            rows.append((pid, prod, fake.date_time_this_year()))
    return rows


# ─────────────────────────────────────────────
# 3. MAIN
# ─────────────────────────────────────────────

def main():
    conn = mysql.connector.connect(**DB_CONFIG)
    cur  = conn.cursor()

    # Tắt FK check tạm thời khi drop/recreate (an toàn hơn)
    cur.execute("SET FOREIGN_KEY_CHECKS = 0")

    print("▶ Creating tables...")
    for stmt in DDL_STATEMENTS:
        cur.execute(stmt)
    conn.commit()

    cur.execute("SET FOREIGN_KEY_CHECKS = 1")

    # ── brand ──────────────────────────────────
    print("▶ Inserting brand (20 rows)...")
    brands = generate_brands(20)
    cur.executemany(
        "INSERT INTO brand (brand_name, country, created_at) VALUES (%s, %s, %s)",
        brands,
    )
    conn.commit()

    cur.execute("SELECT brand_id FROM brand")
    brand_ids = [r[0] for r in cur.fetchall()]

    # ── category ───────────────────────────────
    print("▶ Inserting category (10 rows)...")
    cat_rows = generate_categories()

    # Insert level-1 trước
    level1 = [r for r in cat_rows if r[2] == 1]
    cur.executemany(
        "INSERT INTO category (category_name, parent_category_id, level, created_at) "
        "VALUES (%s, %s, %s, %s)",
        level1,
    )
    conn.commit()

    # Map tên → id cho level-1
    cur.execute("SELECT category_id, category_name FROM category WHERE level = 1")
    name_to_id = {name: cid for cid, name in cur.fetchall()}

    # Insert level-2 với parent_id đã resolve
    level2 = [
        (r[0], name_to_id[r[1]], r[2], r[3])
        for r in cat_rows if r[2] == 2
    ]
    cur.executemany(
        "INSERT INTO category (category_name, parent_category_id, level, created_at) "
        "VALUES (%s, %s, %s, %s)",
        level2,
    )
    conn.commit()

    cur.execute("SELECT category_id FROM category")
    category_ids = [r[0] for r in cur.fetchall()]

    # ── seller ─────────────────────────────────
    print("▶ Inserting seller (25 rows)...")
    sellers = generate_sellers(25)
    cur.executemany(
        "INSERT INTO seller (seller_name, join_date, seller_type, rating, country) "
        "VALUES (%s, %s, %s, %s, %s)",
        sellers,
    )
    conn.commit()

    cur.execute("SELECT seller_id FROM seller")
    seller_ids = [r[0] for r in cur.fetchall()]

    # ── product ────────────────────────────────
    print("▶ Inserting product (2000 rows)...")
    products = generate_products(2000, brand_ids, category_ids, seller_ids)
    cur.executemany(
        "INSERT INTO product "
        "(product_name, category_id, brand_id, seller_id, price, discount_price, "
        " stock_qty, rating, created_at, is_active) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
        products,
    )
    conn.commit()

    cur.execute("SELECT product_id FROM product")
    product_ids = [r[0] for r in cur.fetchall()]

    # ── promotion ──────────────────────────────
    print("▶ Inserting promotion (10 rows)...")
    promotions = generate_promotions(10)
    cur.executemany(
        "INSERT INTO promotion "
        "(promotion_name, promotion_type, discount_type, discount_value, start_date, end_date) "
        "VALUES (%s, %s, %s, %s, %s, %s)",
        promotions,
    )
    conn.commit()

    cur.execute("SELECT promotion_id FROM promotion")
    promo_ids = [r[0] for r in cur.fetchall()]

    # ── promotion_product ──────────────────────
    print("▶ Inserting promotion_product (100 rows)...")
    pp_rows = generate_promotion_products(100, promo_ids, product_ids)
    cur.executemany(
        "INSERT INTO promotion_product (promotion_id, product_id, created_at) "
        "VALUES (%s, %s, %s)",
        pp_rows,
    )
    conn.commit()

    # ── Summary ────────────────────────────────
    print("\n✅ Done! Row counts:")
    for table in ["brand", "category", "seller", "product", "promotion", "promotion_product"]:
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        print(f"   {table:<20} {cur.fetchone()[0]:>6} rows")

    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
