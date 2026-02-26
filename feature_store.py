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


# ---------------- GET ALL CUSTOMERS ----------------

cursor.execute("DELETE FROM feature_store;")
conn.commit()

cursor.execute("SELECT customer_id FROM customers")
customers = cursor.fetchall()




for customer in customers:

    customer_id = customer[0]

    # Get account_ids for that customer
    cursor.execute("""
        SELECT account_id FROM accounts
        WHERE customer_id = %s
    """, (customer_id,))

    accounts = cursor.fetchall()

    total_balance = 0
    total_debit = 0
    total_credit = 0
    emi_spend = 0
    cash_spend = 0
    category_count = {}

    for acc in accounts:
        account_id = acc[0]

        cursor.execute("""
            SELECT transaction_type, amount, balance_after_transaction, transaction_category
            FROM transactions
            WHERE account_id = %s
        """, (account_id,))

        transactions = cursor.fetchall()

        for t in transactions:

            t_type, amount, balance, category = t

            total_balance += float(balance)

            if t_type == "Debit":
                total_debit += float(amount)

                if category == "EMI":
                    emi_spend += float(amount)

                if category == "Cash Withdrawal":
                    cash_spend += float(amount)

            elif t_type == "Credit":
                total_credit += float(amount)

            # Category distribution
            if category not in category_count:
                category_count[category] = 0

            category_count[category] += 1


    # -------- Feature Calculations --------

    total_transactions = sum(category_count.values())

    avg_monthly_balance = total_balance / total_transactions if total_transactions else 0

    monthly_spend = total_debit

    debit_credit_ratio = (total_debit / total_credit) if total_credit else 0

    emi_spend_ratio = (emi_spend / total_debit) if total_debit else 0

    cash_withdrawal_ratio = (cash_spend / total_debit) if total_debit else 0

    spending_distribution = str(category_count)

    # Simple Risk Score Logic
    risk_score = 0

    if debit_credit_ratio > 1.5:
        risk_score += 2

    if emi_spend_ratio > 0.4:
        risk_score += 2

    if cash_withdrawal_ratio > 0.5:
        risk_score += 1


    # -------- Insert Into Feature Store --------

    cursor.execute("""
        INSERT INTO feature_store (
            customer_id,
            avg_monthly_balance,
            monthly_spend,
            debit_credit_ratio,
            emi_spend_ratio,
            cash_withdrawal_ratio,
            spending_category_distribution,
            risk_score,
            feature_snapshot_date
        )
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, (
        customer_id,
        avg_monthly_balance,
        monthly_spend,
        debit_credit_ratio,
        emi_spend_ratio,
        cash_withdrawal_ratio,
        spending_distribution,
        risk_score,
        date.today()
    ))


conn.commit()
cursor.close()
conn.close()

print("FEATURE STORE GENERATED SUCCESSFULLY ✅")