from fastapi import FastAPI
from app.database import get_connection

app = FastAPI()


def row_to_dict(row):
    """Convert a database row into a dictionary."""
    return {
        "id": row[0],
        "transaction_date": str(row[1]),
        "description": row[2],
        "amount": float(row[3]),
        "source": row[4],
        "source_file": row[5],
    }


@app.get("/status")
def status():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM transactions")
    count = cur.fetchone()[0]
    cur.close()
    conn.close()
    return {"status": "ok", "transactions_count": count}


@app.get("/transactions/all")
def get_all_transactions():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, transaction_date, description, amount, source, source_file
        FROM transactions
        ORDER BY transaction_date DESC
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()

    results = []
    for row in rows:
        results.append(row_to_dict(row))
    return results


@app.get("/transactions")
def get_transactions(
    limit: int = 20,
    offset: int = 0,
    start_date: str = None,
    end_date: str = None,
    source: str = None,
):
    conn = get_connection()
    cur = conn.cursor()

    # Build the query based on the filters provided
    query = "SELECT id, transaction_date, description, amount, source, source_file FROM transactions"
    filters = []
    params = []

    if start_date:
        filters.append("transaction_date >= %s")
        params.append(start_date)

    if end_date:
        filters.append("transaction_date <= %s")
        params.append(end_date)

    if source:
        filters.append("source = %s")
        params.append(source)

    if filters:
        query += " WHERE " + " AND ".join(filters)

    query += " ORDER BY transaction_date DESC"
    query += " LIMIT %s OFFSET %s"
    params.extend([limit, offset])

    cur.execute(query, params)
    rows = cur.fetchall()
    cur.close()
    conn.close()

    results = []
    for row in rows:
        results.append(row_to_dict(row))
    return results