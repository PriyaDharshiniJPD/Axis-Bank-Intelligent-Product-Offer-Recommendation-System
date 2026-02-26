import streamlit as st
import psycopg2
import pandas as pd

# ---------------- DATABASE CONNECTION ----------------
def get_connection():
    return psycopg2.connect(
        host="localhost",
        database="Dharshini",
        user="postgres",
        password="scuro",
        port="5432"
    )

st.set_page_config(page_title="Bank Recommendation System", layout="wide")

st.title("🏦 Axis Bank Intelligent Product Recommendation System")

# ---------------- CUSTOMER INPUT ----------------
customer_id = st.text_input("Enter Customer ID")

if st.button("Get Recommendations"):

    conn = get_connection()

    # ---------------- CUSTOMER DETAILS ----------------
    customer_query = """
    SELECT * FROM customers WHERE customer_id = %s;
    """
    customer_df = pd.read_sql(customer_query, conn, params=(customer_id,))

    if customer_df.empty:
        st.error("Customer not found ❌")
    else:
        st.success("Customer Found ✅")

        st.subheader("Customer Details")
        st.dataframe(customer_df)

        # ---------------- FEATURE DATA ----------------
        feature_query = """
        SELECT cluster_id,
               risk_score,
               avg_monthly_balance,
               monthly_spend,
               debit_credit_ratio
        FROM feature_store
        WHERE customer_id = %s;
        """

        feature_df = pd.read_sql(feature_query, conn, params=(customer_id,))

        if not feature_df.empty:

            

            cluster_id = feature_df["cluster_id"].values[0]

            st.subheader("Behavior Features")
            st.dataframe(feature_df)

            # Optional: Cluster Meaning
            st.subheader("Cluster Interpretation")

            if cluster_id == 0:
                st.info("🟢 High Spending Cluster")
            elif cluster_id == 1:
                st.info("🟡 Moderate Activity Cluster")
            elif cluster_id == 2:
                st.info("🔴 High EMI / Risk Cluster")

        # ---------------- RECOMMENDATIONS ----------------
        recommendation_query = """
        SELECT p.product_name,
               r.recommendation_score,
               r.recommendation_rank,
               r.recommendation_reason
        FROM recommendations r
        JOIN product_catalog p
        ON r.product_id = p.product_id
        WHERE r.customer_id = %s
        ORDER BY r.recommendation_rank;
        """

        rec_df = pd.read_sql(recommendation_query, conn, params=(customer_id,))

        st.subheader("Recommended Products")

        if rec_df.empty:
            st.warning("No recommendations available.")
        else:
            st.dataframe(rec_df)

    conn.close()