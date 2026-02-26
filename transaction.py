import psycopg2
import pdfplumber
import re
import os
from datetime import datetime


# ---------------- DATABASE CONNECTION ----------------
conn = psycopg2.connect(
    host="localhost",
    database="Dharshini",
    user="postgres",
    password="scuro",
    port="5432"
)

cursor = conn.cursor()


# ---------------- CATEGORY FUNCTION ----------------
def categorize_transaction(description):
    description = description.lower()

    if "zomato" in description or "swiggy" in description:
        return "Food"
    elif "ola" in description or "rapido" in description:
        return "Transport"
    elif "rent" in description:
        return "Rent"
    elif "atm" in description:
        return "Cash Withdrawal"
    elif "flipkart" in description or "myntra" in description:
        return "Shopping"
    elif "emi" in description:
        return "EMI"
    else:
        return "Others"


# ---------------- GET ACCOUNT ID ----------------
def get_account_id(account_number):
    cursor.execute(
        "SELECT account_id FROM accounts WHERE account_number = %s",
        (account_number,)
    )
    result = cursor.fetchone()
    return result[0] if result else None


# ---------------- PDF FOLDER ----------------
PDF_FOLDER = r"E:\python project\Final_project\customer_statement"

pdf_files = [
    os.path.join(PDF_FOLDER, f)
    for f in os.listdir(PDF_FOLDER)
    if f.endswith(".pdf")
]

print("Total PDFs:", len(pdf_files))


# ---------------- PROCESS EACH PDF ----------------
for pdf_path in pdf_files:

    print("Processing:", os.path.basename(pdf_path))

    with pdfplumber.open(pdf_path) as pdf:

        first_page_text = pdf.pages[0].extract_text()

        account_match = re.search(r'Account Number\s*:\s*(\d+)', first_page_text)

        if not account_match:
            print("Account number not found")
            continue

        account_number = account_match.group(1)
        account_id = get_account_id(account_number)

        if not account_id:
            print("Account ID not found in DB")
            continue

        # Extract tables
        for page in pdf.pages:
            tables = page.extract_tables()

            for table in tables:
                for row in table[1:]:  # skip header
                    try:
                        date = row[0]
                        description = row[1]
                        debit = row[4]
                        credit = row[5]  
                        balance = row[6]

                        if not date or not description:
                            continue

                        debit = float(debit.replace(",", "")) if debit else 0
                        credit = float(credit.replace(",", "")) if credit else 0
                        balance = float(balance.replace(",", "")) if balance else 0

                        transaction_type = "Debit" if debit > 0 else "Credit"
                        amount = debit if debit > 0 else credit

                        category = categorize_transaction(description)

                        cursor.execute("""
                            INSERT INTO transactions (
                                account_id,
                                transaction_date,
                                transaction_description,
                                transaction_type,
                                amount,
                                balance_after_transaction,
                                transaction_category
                            )
                            VALUES (%s,%s,%s,%s,%s,%s,%s)
                        """, (
                            account_id,
                            datetime.strptime(date, "%d-%m-%Y"),
                            description.strip(),
                            transaction_type,
                            amount,
                            balance,
                            category
                        ))

                    except:
                        continue

conn.commit()
cursor.close()
conn.close()

print("ALL TRANSACTIONS INSERTED SUCCESSFULLY ✅")