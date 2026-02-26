import psycopg2
import pdfplumber
import re
import os
from multiprocessing import Pool, cpu_count


# -------------------------------------------------
# EXTRACT ACCOUNT INFO FROM SINGLE PDF
# -------------------------------------------------
def extract_account_info(pdf_path):
    try:
        with pdfplumber.open(pdf_path) as pdf:
            text = pdf.pages[0].extract_text()

        if not text:
            print("No text in:", pdf_path)
            return None

        # ---------- REGEX ----------
        customer_id = re.search(r'Customer ID\s*:\s*(\S+)', text)
        account_number = re.search(r'Account Number\s*:\s*(\d+)', text)
        account_type = re.search(r'Account Type\s*:\s*(.*?)\s*(IFSC Code|Branch)', text)
        branch = re.search(r'Branch\s*:\s*(.*?)\s*(Customer ID|Statement Period)', text)
        ifsc = re.search(r'IFSC Code\s*:\s*(\S+)', text)

        # ---------- VALIDATION ----------
        if not customer_id:
            print("Missing customer_id →", os.path.basename(pdf_path))
            return None

        account_type_val = account_type.group(1).strip() if account_type else None
        branch_val = branch.group(1).strip() if branch else None
        category = account_type_val.split()[0] if account_type_val else None

        return (
            customer_id.group(1),
            account_number.group(1) if account_number else None,
            account_type_val,
            branch_val,
            ifsc.group(1) if ifsc else None,
            category,
            None
        )

    except Exception as e:
        print("Error processing:", os.path.basename(pdf_path), "|", e)
        return None


# -------------------------------------------------
# MAIN PROGRAM (WINDOWS SAFE)
# -------------------------------------------------
if __name__ == "__main__":

    print("Starting batch processing...")

    # ---------------- DATABASE ----------------
    conn = psycopg2.connect(
        host="localhost",
        database="Dharshini",
        user="postgres",
        password="scuro",
        port="5432"
    )
    cursor = conn.cursor()
    print("Database connected")

    # ---------------- PDF FILES ----------------
    PDF_FOLDER = r"E:\python project\Final_project\customer_statement"

    pdf_files = [
        os.path.join(PDF_FOLDER, f)
        for f in os.listdir(PDF_FOLDER)
        if f.endswith(".pdf")
    ]

    print("Total PDFs:", len(pdf_files))
    print("CPU cores:", cpu_count())

    # ---------------- PARALLEL EXTRACTION ----------------
    results = []
    with Pool(cpu_count()) as pool:
        for i, result in enumerate(pool.imap_unordered(extract_account_info, pdf_files), 1):
            if result is not None and result[0] is not None:
                results.append(result)

            if i % 20 == 0:
                print("Processed", i, "PDFs")

    print("\nValid records:", len(results))

    # ---------------- BULK INSERT ----------------
    insert_query = """
    INSERT INTO customers (
        customer_id,
        account_number,
        account_type,
        branch_name,
        ifsc_code,
        customer_category,
        account_open_date
    )
    VALUES (%s,%s,%s,%s,%s,%s,%s)
    ON CONFLICT (customer_id) DO NOTHING;
    """

    cursor.executemany(insert_query, results)
    conn.commit()

    cursor.close()
    conn.close()

    print("\nALL CUSTOMERS INSERTED SUCCESSFULLY")