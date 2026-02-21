import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    return psycopg2.connect(os.getenv("DATABASE_URL"))


def create_table():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id SERIAL PRIMARY KEY,
            transaction_date DATE NOT NULL,
            description TEXT NOT NULL,
            amount NUMERIC(12, 2) NOT NULL,
            source VARCHAR(20) NOT NULL,
            source_file VARCHAR(255),
            seq INTEGER NOT NULL DEFAULT 1,
            UNIQUE(transaction_date, description, amount, source, seq)
        )
    """)
    conn.commit()
    cur.close()
    conn.close()
    print("[INFO] Table 'transactions' is ready")


def insert_transactions(df):
    conn = get_connection()
    cur = conn.cursor()

    inserted = 0
    skipped = 0

    for _, row in df.iterrows():
        try:
            cur.execute(
                """
                INSERT INTO transactions (transaction_date, description, amount, source, source_file)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (row["transaction_date"], row["description"], row["amount"], row["source"], row["source_file"])
            )
            inserted += 1
        except psycopg2.errors.UniqueViolation:
            conn.rollback()
            skipped += 1
        else:
            conn.commit()

    cur.close()
    conn.close()
    print(f"> Inserted: {inserted}, Skipped (already in DB): {skipped}")


def insert_reviewed_duplicates(review_file):
    import pandas as pd

    df = pd.read_csv(review_file, dtype=str)
    approved = df[df["keep"].str.lower() == "yes"]

    if approved.empty:
        print("[INFO] No approved duplicates to insert")
        return

    conn = get_connection()
    cur = conn.cursor()
    inserted = 0

    for _, row in approved.iterrows():
        # find the next seq number for this transaction
        cur.execute(
            """
            SELECT COALESCE(MAX(seq), 0) + 1
            FROM transactions
            WHERE transaction_date = %s AND description = %s AND amount = %s AND source = %s
            """,
            (row["transaction_date"], row["description"], row["amount"], row["source"])
        )
        next_seq = cur.fetchone()[0]

        cur.execute(
            """
            INSERT INTO transactions (transaction_date, description, amount, source, source_file, seq)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (row["transaction_date"], row["description"], row["amount"], row["source"], row["source_file"], next_seq)
        )
        inserted += 1

    conn.commit()
    cur.close()
    conn.close()
    print(f"[INFO] Inserted {inserted} approved duplicate(s)")