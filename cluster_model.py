import psycopg2
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

# ---------------- DATABASE CONNECTION ----------------
conn = psycopg2.connect(
    host="localhost",
    database="Dharshini",
    user="postgres",
    password="scuro",
    port="5432"
)

# ---------------- LOAD FEATURE DATA ----------------
query = """
SELECT feature_id,
       avg_monthly_balance,
       monthly_spend,
       debit_credit_ratio,
       emi_spend_ratio,
       cash_withdrawal_ratio
FROM feature_store;
"""

df = pd.read_sql(query, conn)

if df.empty:
    print("No data found in feature_store ❌")
    conn.close()
    exit()

print("Feature data loaded ✅")

# ---------------- SELECT FEATURES ----------------
X = df[[
    "avg_monthly_balance",
    "monthly_spend",
    "debit_credit_ratio",
    "emi_spend_ratio",
    "cash_withdrawal_ratio"
]]

# ---------------- SCALE DATA ----------------
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

print("Data scaled ✅")

# ---------------- APPLY K-MEANS ----------------
kmeans = KMeans(n_clusters=3, random_state=42)
df["cluster_id"] = kmeans.fit_predict(X_scaled)

print("Clustering completed ✅")

# ---------------- UPDATE DATABASE ----------------
cursor = conn.cursor()

for index, row in df.iterrows():
    cursor.execute("""
        UPDATE feature_store
        SET cluster_id = %s
        WHERE feature_id = %s;
    """, (int(row["cluster_id"]), int(row["feature_id"])))

conn.commit()
cursor.close()
conn.close()

print("Database updated with cluster_id ✅")