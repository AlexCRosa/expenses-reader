import os
import pandas as pd
import psycopg2
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    """Connect to the Postgres database using the URL from .env file."""
    return psycopg2.connect(os.getenv("DATABASE_URL"))


def create_table():
    """Create a database table called 'transactions' if it doesn't exist yet."""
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
    """Insert transactions into the database"""
    conn = get_connection()
    cur = conn.cursor()

    inserted = 0

    for _, row in df.iterrows():
        try:
            cur.execute(
                """
                INSERT INTO transactions (transaction_date, description, amount, source, source_file)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (row["transaction_date"], row["description"], row["amount"], row["source"], row["source_file"])
            )
            conn.commit()
            inserted += 1
        except psycopg2.errors.UniqueViolation:
            conn.rollback()

    cur.close()
    conn.close()
    return inserted


def insert_reviewed_duplicates(review_file):
    """Read the /review/duplicates.csv file and insert any rows marked as 'yes'."""
    df = pd.read_csv(review_file, dtype=str)

    # Only keep rows marked "yes"
    approved = df[df["keep"].str.lower() == "yes"]
    if approved.empty:
        duplicates_inserted = 0
        print("[INFO] No approved duplicates to insert")
        return duplicates_inserted

    conn = get_connection()
    cur = conn.cursor()
    duplicates_inserted = 0

    for _, row in approved.iterrows():
        # Figure out what sequence number to use for this duplicate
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
        duplicates_inserted += 1

    conn.commit()
    cur.close()
    conn.close()
    print(f"[INFO] Inserted {duplicates_inserted} approved duplicate(s)")
    return duplicates_inserted


def duplicate_exists_in_db(row):
    """Check if a duplicate (seq > 1) already exists in the database for this transaction."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT COUNT(*) FROM transactions
        WHERE transaction_date = %s AND description = %s AND amount = %s AND source = %s AND seq > 1
        """,
        (row["transaction_date"], row["description"], row["amount"], row["source"])
    )
    count = cur.fetchone()[0]
    cur.close()
    conn.close()
    return count > 0
