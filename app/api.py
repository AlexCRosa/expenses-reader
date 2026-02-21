from fastapi import FastAPI
from app.database import get_connection


app = FastAPI()


@app.get("/health")
def health():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM transactions")
    count = cur.fetchone()[0]
    cur.close()
    conn.close()
    return {"status": "ok", "transactions_count": count}


@app.get("/transactions")
def get_transactions():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, transaction_date, description, amount, source, source_file
        FROM transactions
        ORDER BY transaction_date DESC
        LIMIT 20
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()

    return [
        {
            "id": row[0],
            "transaction_date": str(row[1]),
            "description": row[2],
            "amount": float(row[3]),
            "source": row[4],
            "source_file": row[5],
        }
        for row in rows
    ]