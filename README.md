# Expenses Reader

A service for the [Expense Tracker](https://github.com/AlexCRosa/expense-tracker) project. It reads bank transaction files (CSV) from multiple banks, normalizes the data into a common format, and stores it in a PostgreSQL database. The data is exposed through an API for other services to consume.

## What it does

- Reads CSV exports from Bank of America (checking and credit card) and Capital One (credit card)
- Detects the bank format automatically based on the file headers
- Stores transactions in a PostgreSQL database
- Handles duplicate transactions with a review process
- Exposes the data through a REST API

## Project structure

```
expenses-reader/
├── app/
│   ├── __init__.py
│   ├── api.py            # FastAPI endpoints
│   ├── database.py       # PostgreSQL connection and queries
│   └── parser.py         # CSV parsing for each bank format
├── data/
│   ├── checking/         # Drop BoFA checking CSVs here
│   ├── credit_card/      # Drop BoFA and Capital One credit card CSVs here
│   └── review/           # Duplicate transactions for review
├── main.py               # Entry point for importing transactions
├── requirements.txt
├── .env
└── .gitignore
```

## Setup

### Requirements

- Python 3.12+
- PostgreSQL 16

### Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Database

Create the database in PostgreSQL:

```sql
CREATE DATABASE expenses_reader;
```

Create a `.env` file in the project root:

```
DATABASE_URL=postgresql://postgres:your_password@localhost:5432/expenses_reader
```

## Usage

### Importing transactions

Drop your CSV files into the appropriate folders under `data/`, then run:

```bash
python3 main.py
```

The parser detects the bank format automatically. You can re-run it safely — existing transactions are skipped.

### Handling duplicates

Some transactions may appear identical (same date, description, and amount). These are saved to `data/review/duplicates.csv` for manual review. Open the file, mark `yes` in the `keep` column for real transactions, and run `python3 main.py` again. Approved duplicates are inserted and the review file is removed.

### Running the API

```bash
fastapi dev app/api.py --port 8005
```

### API endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/status` | Health check with transaction count |
| GET | `/transactions/all` | Retrieve all transactions |
| GET | `/transactions` | List transactions with optional filters |

### Query parameters for `/transactions`

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `limit` | int | 20 | Number of transactions to return |
| `offset` | int | 0 | Number of transactions to skip (for pagination) |
| `start_date` | string | — | Filter from this date (YYYY-MM-DD) |
| `end_date` | string | — | Filter to this date (YYYY-MM-DD) |
| `source` | string | — | Filter by `checking` or `credit_card` |

### Examples

```bash
# Get all transactions
curl http://localhost:8005/transactions/all

# Get 50 transactions starting from the 10th
curl "http://localhost:8005/transactions?limit=50&offset=10"

# Get checking transactions from January 2025
curl "http://localhost:8005/transactions?source=checking&start_date=2025-01-01&end_date=2025-01-31"
```

## Supported banks

| Bank | Account type | Format detected by |
|------|-------------|-------------------|
| Bank of America | Checking | `Date,Description,Amount` header |
| Bank of America | Credit card | `Posted Date,Payee,Amount` header |
| Capital One | Credit card | `Transaction Date,Debit,Credit` header |

## Tech stack

- Python
- FastAPI
- PostgreSQL
- psycopg2
- pandas