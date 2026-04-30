import streamlit as st
import psycopg2
import pandas as pd
import plotly.graph_objects as go


# =====================================
# STREAMLIT PAGE CONFIG
# =====================================
st.set_page_config(page_title="AI Banking Customer Intelligence", layout="wide")

# =====================================
# GREY BACKGROUND STYLE
# =====================================
st.markdown("""
<style>


.stTextInput>div>div>input {
    background-color: black;
    border-radius: 8px;
}

.stButton>button {
    background-color: #0a66c2;
    color: white;
    border-radius: 8px;
    padding: 10px 25px;
    font-size: 16px;
    font-weight: 600;
}

[data-testid="stDataFrame"] {
    background-color: white;
    border-radius: 12px;
    padding: 10px;
}
</style>
""", unsafe_allow_html=True)


# =====================================
# DATABASE CONNECTION
# =====================================
def get_connection():
    return psycopg2.connect(
        host="localhost",
        database="Dharshini",
        user="postgres",
        password="scuro",
        port="5432"
    )


# =====================================
# CUSTOMER PROFILE
# =====================================
def get_customer(customer_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT customer_id, account_number, account_type,
               branch_name, ifsc_code, customer_category, account_open_date
        FROM customers
        WHERE customer_id = %s
    """, (customer_id,))
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    return row


# =====================================
# ACCOUNT SUMMARY
# =====================================
def get_accounts(customer_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT account_number, opening_balance, closing_balance,
               total_credits, total_debits, statement_start_date, statement_end_date
        FROM accounts
        WHERE customer_id = %s
    """, (customer_id,))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows


# =====================================
# FEATURES
# =====================================
def get_features(customer_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT cluster_id, avg_monthly_balance, monthly_spend,
               debit_credit_ratio, emi_spend_ratio, cash_withdrawal_ratio,
               spending_category_distribution, risk_score, feature_snapshot_date
        FROM feature_store
        WHERE customer_id = %s
        ORDER BY feature_snapshot_date DESC
        LIMIT 1
    """, (customer_id,))
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    return row


# =====================================
# RECOMMENDATIONS
# =====================================
def get_recommendations(customer_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT r.recommendation_rank, p.product_name, p.product_type,
               r.recommendation_score, r.recommendation_reason, r.recommendation_date
        FROM recommendations r
        JOIN product_catalog p ON r.product_id = p.product_id
        WHERE r.customer_id = %s
        ORDER BY r.recommendation_rank
    """, (customer_id,))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows


# =====================================
# TRANSACTIONS
# =====================================
def get_transactions(customer_id):
    conn = get_connection()
    query = """
        SELECT transaction_date, transaction_type, amount
        FROM transactions
        WHERE account_id IN (
            SELECT account_id FROM accounts WHERE customer_id = %s
        )
        ORDER BY transaction_date
    """
    df = pd.read_sql(query, conn, params=(customer_id,))
    conn.close()
    return df


# =====================================
# UI
# =====================================
st.title("Axis Bank Customer Intelligence & Recommendation System")
st.markdown("---")

customer_id = st.text_input("Enter Customer ID")

if st.button("Analyze Customer"):

    if not customer_id:
        st.warning("Enter customer id")
        st.stop()

    customer = get_customer(customer_id)
    accounts = get_accounts(customer_id)
    features = get_features(customer_id)
    recs = get_recommendations(customer_id)
    transactions = get_transactions(customer_id)

    if not customer:
        st.error("Customer not found ❌")
        st.stop()

    st.success("Customer Found ✅")

    # ================= PROFILE =================
    st.subheader("Customer Banking Profile")
    st.dataframe(pd.DataFrame([customer], columns=[
        "Customer ID","Account Number","Account Type",
        "Branch Name","IFSC Code","Customer Category","Account Open Date"
    ]), use_container_width=True)

    st.markdown("---")

    # ================= ACCOUNT =================
    st.subheader("Account Statement Summary")
    if accounts:
        st.dataframe(pd.DataFrame(accounts, columns=[
            "Account Number","Opening Balance","Closing Balance",
            "Total Credits","Total Debits","Statement Start","Statement End"
        ]), use_container_width=True)
    else:
        st.info("No accounts found")

    st.markdown("---")

    # ================= FEATURES =================
    st.subheader("Financial Behaviour Intelligence")
    if features:

        cluster, avg_balance, monthly_spend, dcr, emi_ratio, cash_ratio, dist, risk, snapshot = features

        st.dataframe(pd.DataFrame([[avg_balance, monthly_spend, dcr, emi_ratio, cash_ratio, risk, snapshot]],
        columns=[
            "Avg Monthly Balance","Monthly Spend","Debit/Credit Ratio",
            "EMI Spend Ratio","Cash Withdrawal Ratio","Risk Score","Snapshot Date"
        ]), use_container_width=True)

        st.markdown("### Spending Category Distribution")
        st.info(dist)

        # ===== CLUSTER DISPLAY (FIXED) =====
        st.subheader("Customer Behaviour Cluster")

        if cluster == 0:
            st.success("High Spending Premium Customer")
        elif cluster == 1:
            st.info("Moderate Activity Customer")
        elif cluster == 2:
            st.error("High EMI / Financial Stress Customer")
        else:
            st.warning("Cluster not defined")

    else:
        st.info("No feature data")

    st.markdown("---")

    # ================= TRANSACTION ANALYTICS =================
    if not transactions.empty:

        transactions["transaction_date"] = pd.to_datetime(transactions["transaction_date"])
        transactions["month"] = transactions["transaction_date"].dt.to_period("M").astype(str)

        st.subheader("Monthly Transaction Trend")
        monthly = transactions.groupby("month")["amount"].sum()
        fig = go.Figure(go.Scatter(x=monthly.index, y=monthly.values, mode="lines+markers"))
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Debit vs Credit Comparison")
        comp = transactions.groupby("transaction_type")["amount"].sum()
        fig = go.Figure([go.Bar(x=comp.index, y=comp.values)])
        st.plotly_chart(fig, use_container_width=True)

    else:
        st.info("No transaction data")

    st.markdown("---")

    # ================= RECOMMENDATIONS =================
    st.subheader("Personalized Product Recommendations")
    if recs:
        st.dataframe(pd.DataFrame(recs, columns=[
            "Rank","Product","Type","Score","Reason","Date"
        ]), use_container_width=True)
    else:
        st.info("No recommendations available")