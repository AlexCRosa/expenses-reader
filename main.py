from pathlib import Path
import pandas as pd
from app.parser import parse_all
from app.database import create_table, insert_transactions, insert_reviewed_duplicates


def main():
    data_dir = Path("data")
    review_file = data_dir / "review" / "duplicates.csv"

    if not data_dir.exists():
        print("[ERROR] data/ directory not found")
        return

    create_table()

    # process reviewed duplicates first
    if review_file.exists():
        insert_reviewed_duplicates(review_file)
        review_file.unlink()
        print(f"[INFO] Removed {review_file}")

    print("\n=============== Starting CSV parse ===============\n")
    df = parse_all(data_dir)

    if df.empty:
        print("[INFO] No transactions to display")
        return

    print("=============== Summary ===============")
    print(f"> Total parsed: {len(df)} transactions")
    print(f"> Date range: {df['transaction_date'].min()} to {df['transaction_date'].max()}")

    # separate duplicates from unique rows
    dupe_cols = ["transaction_date", "description", "amount", "source"]
    extras = df[df.duplicated(subset=dupe_cols, keep="first")]
    unique = df.drop_duplicates(subset=dupe_cols, keep="first")

    insert_transactions(unique)

    if not extras.empty:
        review_dir = data_dir / "review"
        review_dir.mkdir(exist_ok=True)
        extras = extras.copy()
        extras["keep"] = ""
        extras.to_csv(review_file, index=False)
        print(f"\n[INFO] {len(extras)} duplicate(s) need review: {review_file}\n")


if __name__ == "__main__":
    main()