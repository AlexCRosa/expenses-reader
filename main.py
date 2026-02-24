from pathlib import Path
import pandas as pd
from app.parser import parse_all
from app.database import (
    create_table, 
    insert_transactions, 
    insert_reviewed_duplicates, 
    duplicate_exists_in_db
)

DATA_DIR = Path("data")
REVIEW_FILE = DATA_DIR / "review" / "duplicates.csv"


def handle_reviewed_duplicates():
    """If there's a reviewed duplicates file, process and delete it."""
    if not REVIEW_FILE.exists():
        return 

    reviewed_duplicates_count = insert_reviewed_duplicates(REVIEW_FILE)

    REVIEW_FILE.unlink()
    print(f"[INFO] Removed {REVIEW_FILE}")

    return reviewed_duplicates_count


def find_duplicates(df):
    """Split the dataframe into unique rows and duplicate rows."""
    cols = ["transaction_date", "description", "amount", "source"]
    unique = df.drop_duplicates(subset=cols, keep="first")
    duplicates = df[df.duplicated(subset=cols, keep="first")]
    return unique, duplicates


def save_duplicates_for_review(duplicates):
    """Save duplicate transactions to a CSV so the user can review them."""
    if duplicates.empty:
        return 0

    new_duplicates = []
    for _, row in duplicates.iterrows():
        if not duplicate_exists_in_db(row):
            new_duplicates.append(row)

    if not new_duplicates:
        return 0

    review_dir = DATA_DIR / "review"
    review_dir.mkdir(exist_ok=True)

    if REVIEW_FILE.exists():
        return len(new_duplicates)

    review_df = pd.DataFrame(new_duplicates)
    review_df["keep"] = ""
    review_df.to_csv(REVIEW_FILE, index=False)
    return len(new_duplicates)


def main():
    if not DATA_DIR.exists():
        print("[ERROR] data/ directory not found")
        return

    create_table()
    reviewed_duplicates = handle_reviewed_duplicates()
    if reviewed_duplicates is None:
        reviewed_duplicates = 0

    print("\n=============== Starting CSV Parsing ===============")
    df = parse_all(DATA_DIR)

    print("\n===================== SUMMARY =====================")

    if df.empty:
        print("[INFO] No transactions to display")
        return

    print(f"[INFO] Total parsed: {len(df)} transactions")
    print(f"[INFO] Date range: {df['transaction_date'].min()} to {df['transaction_date'].max()}")

    unique, duplicates = find_duplicates(df)
    inserted = insert_transactions(unique)
    pending = save_duplicates_for_review(duplicates)
    total_skipped = len(df) - inserted - pending

    print(f"[INFO] Inserted: {inserted + reviewed_duplicates}, Skipped (already in DB): {total_skipped}")
    if pending:
        print(f"\n[ALERT] {pending} duplicate(s) need review: {REVIEW_FILE}\n")


if __name__ == "__main__":
    main()