import psycopg2
from datetime import date

# ---------------- DATABASE CONNECTION ----------------
conn = psycopg2.connect(
    host="localhost",
    database="Dharshini",
    user="postgres",
    password="scuro",
    port="5432"
)

cursor = conn.cursor()

# Clear old recommendations
cursor.execute("DELETE FROM recommendations;")
conn.commit()

# ---------------- FETCH CLUSTER DATA ----------------
cursor.execute("""
SELECT customer_id, cluster_id
FROM feature_store;
""")

customers = cursor.fetchall()

for row in customers:

    customer_id = row[0]
    cluster_id = row[1]

    recommendations = []

    # ---------------- CLUSTER BASED LOGIC ----------------

    if cluster_id == 0:
        recommendations.append(("Credit Card - Premium", 0.9, "High spending cluster"))
        recommendations.append(("Personal Loan", 0.8, "Active transaction behavior"))

    elif cluster_id == 1:
        recommendations.append(("Fixed Deposit", 0.9, "Savings oriented cluster"))
        recommendations.append(("Home Loan", 0.7, "Low risk profile"))

    elif cluster_id == 2:
        recommendations.append(("EMI Conversion Plan", 0.9, "High EMI usage cluster"))
        recommendations.append(("Gold Loan", 0.75, "Cash withdrawal heavy cluster"))

    # Insert recommendations
    for rank, rec in enumerate(recommendations, start=1):

        product_name, score, reason = rec

        cursor.execute("""
            SELECT product_id FROM product_catalog
            WHERE product_name = %s;
        """, (product_name,))

        product = cursor.fetchone()

        if product:
            product_id = product[0]

            cursor.execute("""
                INSERT INTO recommendations (
                    customer_id,
                    product_id,
                    recommendation_score,
                    recommendation_rank,
                    recommendation_date,
                    recommendation_reason
                )
                VALUES (%s,%s,%s,%s,%s,%s);
            """, (
                customer_id,
                product_id,
                score,
                rank,
                date.today(),
                reason
            ))

conn.commit()
cursor.close()
conn.close()

print("CLUSTER-BASED RECOMMENDATIONS GENERATED ✅")