import psycopg2
import pdfplumber
import re
import os
from multiprocessing import Pool, cpu_count
from datetime import datetime


# -------------------------------------------------
# EXTRACT ACCOUNT SUMMARY FROM SINGLE PDF
# -------------------------------------------------
def extract_account_summary(pdf_path):
    try:
        with pdfplumber.open(pdf_path) as pdf:
            text = pdf.pages[0].extract_text()

        if not text:
            return None

        # ---------------- REGEX ----------------
        customer_id = re.search(r'Customer ID\s*:\s*(\S+)', text)
        account_number = re.search(r'Account Number\s*:\s*(\d+)', text)

        opening_balance = re.search(r'Opening Balance.*?([\d,]+\.\d{2})', text)
        closing_balance = re.search(r'Closing Balance.*?([\d,]+\.\d{2})', text)
        total_credits = re.search(r'Total Credits.*?([\d,]+\.\d{2})', text)
        total_debits = re.search(r'Total Debits.*?([\d,]+\.\d{2})', text)

        statement_period = re.search(
            r'Statement Period\s*:\s*(\d{2}-\w{3}-\d{4})\s*to\s*(\d{2}-\w{3}-\d{4})',
            text
        )

        if not customer_id or not account_number:
            print("Missing critical info:", os.path.basename(pdf_path))
            return None

        # ---------------- CLEAN VALUES ----------------
        def clean_amount(value):
            return float(value.replace(",", "")) if value else 0.0

        return (
            customer_id.group(1),
            account_number.group(1),
            clean_amount(opening_balance.group(1)) if opening_balance else 0,
            clean_amount(closing_balance.group(1)) if closing_balance else 0,
            clean_amount(total_credits.group(1)) if total_credits else 0,
            clean_amount(total_debits.group(1)) if total_debits else 0,
            datetime.strptime(statement_period.group(1), "%d-%b-%Y") if statement_period else None,
            datetime.strptime(statement_period.group(2), "%d-%b-%Y") if statement_period else None
        )

    except Exception as e:
        print("Error:", os.path.basename(pdf_path), e)
        return None


# -------------------------------------------------
# MAIN PROGRAM
# -------------------------------------------------
if __name__ == "__main__":

    print("Starting Account Summary Extraction...")

    conn = psycopg2.connect(
        host="localhost",
        database="Dharshini",
        user="postgres",
        password="scuro",
        port="5432"
    )
    cursor = conn.cursor()
    print("Database connected")

    PDF_FOLDER = r"E:\python project\Final_project\customer_statement"

    pdf_files = [
        os.path.join(PDF_FOLDER, f)
        for f in os.listdir(PDF_FOLDER)
        if f.endswith(".pdf")
    ]

    print("Total PDFs:", len(pdf_files))
    print("CPU cores:", cpu_count())

    results = []

    with Pool(cpu_count()) as pool:
        for i, result in enumerate(pool.imap_unordered(extract_account_summary, pdf_files), 1):
            if result:
                results.append(result)

            if i % 5 == 0:
                print("Processed", i, "PDFs")

    print("Valid records:", len(results))

    # -------------------------------------------------
    # INSERT INTO ACCOUNTS TABLE
    # -------------------------------------------------

    insert_query = """
    INSERT INTO accounts (
        customer_id,
        account_number,
        opening_balance,
        closing_balance,
        total_credits,
        total_debits,
        statement_start_date,
        statement_end_date
    )
    VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
    ON CONFLICT DO NOTHING;
    """

    cursor.executemany(insert_query, results)
    conn.commit()

    cursor.close()
    conn.close()

    print("\nALL ACCOUNTS INSERTED SUCCESSFULLY ✅")