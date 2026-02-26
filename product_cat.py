import psycopg2

# ---------------- DATABASE CONNECTION ----------------
conn = psycopg2.connect(
    host="localhost",
    database="Dharshini",
    user="postgres",
    password="scuro",
    port="5432"
)

cursor = conn.cursor()

# ---------------- CREATE TABLE (SAFE) ----------------
cursor.execute("""
CREATE TABLE IF NOT EXISTS product_catalog (
    product_id SERIAL PRIMARY KEY,
    product_name VARCHAR(100),
    product_type VARCHAR(50),
    eligibility_criteria TEXT,
    risk_level VARCHAR(20)
);
""")

# ---------------- INSERT PRODUCTS ----------------
products = [
    ("Personal Loan", "Loan",
     "High monthly credit income and stable salary", "Medium"),

    ("Home Loan", "Loan",
     "High credit score and long-term income stability", "Low"),

    ("Credit Card - Premium", "Credit Card",
     "High monthly spend and good repayment history", "Medium"),

    ("Gold Loan", "Loan",
     "Short-term credit need and collateral available", "Low"),

    ("Fixed Deposit", "Investment",
     "High savings balance and low spending behavior", "Low"),

    ("Travel Credit Card", "Credit Card",
     "High travel and transport spending", "Medium"),

    ("EMI Conversion Plan", "Credit Service",
     "High EMI spending ratio", "High"),

    ("Business Loan", "Loan",
     "High transaction volume and business credits", "High")
]

insert_query = """
INSERT INTO product_catalog
(product_name, product_type, eligibility_criteria, risk_level)
VALUES (%s,%s,%s,%s)
ON CONFLICT DO NOTHING;
"""

cursor.executemany(insert_query, products)

conn.commit()
cursor.close()
conn.close()

print("PRODUCT CATALOG INSERTED SUCCESSFULLY ✅")