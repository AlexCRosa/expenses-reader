from pathlib import Path
from app.parser import parse_all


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

    print(f"\n{'='*60}")
    print(f"Total transactions: {len(df)}")
    print(f"Date range: {df['transaction_date'].min()} to {df['transaction_date'].max()}")
    print(f"Checking:    {len(df[df['source'] == 'checking'])}")
    print(f"Credit card: {len(df[df['source'] == 'credit_card'])}")
    print(f"{'='*60}")

    print("\n-- Transactions per month --")
    df["month"] = df["transaction_date"].apply(lambda d: d.strftime("%Y-%m"))
    monthly = df.groupby(["month", "source"]).size().unstack(fill_value=0)
    print(monthly.to_string())


if __name__ == "__main__":
    main()