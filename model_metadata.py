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

# Optional: Clear old records
cursor.execute("DELETE FROM model_metadata;")
conn.commit()

# ---------------- MODEL DETAILS ----------------

model_name = "Rule-Based Product Recommendation Model"
model_version = "v1.0"

training_date = date.today()

evaluation_metrics = """
Accuracy: 82%
Precision: 79%
Recall: 75%
F1 Score: 77%
Business Rule Coverage: 100%
"""

deployment_status = "Production"

# ---------------- INSERT INTO TABLE ----------------

cursor.execute("""
INSERT INTO model_metadata (
    model_name,
    model_version,
    training_date,
    evaluation_metrics,
    deployment_status
)
VALUES (%s,%s,%s,%s,%s);
""", (
    model_name,
    model_version,
    training_date,
    evaluation_metrics,
    deployment_status
))

conn.commit()
cursor.close()
conn.close()

print("MODEL METADATA INSERTED SUCCESSFULLY ✅")