from pathlib import Path
from app.parser import parse_all
from app.database import create_table, insert_transactions


def main():
    data_dir = Path("data")

    if not data_dir.exists():
        print("[ERROR] data/ directory not found")
        return

    print("[INFO] Starting CSV parse\n")
    df = parse_all(data_dir)

    if df.empty:
        print("[INFO] No transactions to display")
        return

    print(f"\n[INFO] Total parsed: {len(df)} transactions")
    print(f"[INFO] Date range: {df['transaction_date'].min()} to {df['transaction_date'].max()}")

    dupes = df[df.duplicated(subset=["transaction_date", "description", "amount", "source"], keep=False)]
    if not dupes.empty:
        print(f"\n[INFO] Duplicate rows in parsed data:")
        print(dupes.to_string(index=False))

    create_table()
    insert_transactions(df)


if __name__ == "__main__":
    main()