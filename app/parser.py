import pandas as pd
from pathlib import Path


def parse_checking(filepath: Path) -> pd.DataFrame:
    with open(filepath, "r") as f:
        lines = f.readlines()

    header_idx = None
    for i, line in enumerate(lines):
        if line.strip().startswith("Date,Description,Amount"):
            header_idx = i
            break

    if header_idx is None:
        print(f"[WARN] No transaction header found in {filepath.name}, skipping")
        return pd.DataFrame()

    df = pd.read_csv(
        filepath,
        skiprows=header_idx,
        dtype=str,
        engine="python",
        on_bad_lines="skip",
        quotechar='"',
    )

    df.columns = [c.strip() for c in df.columns]
    df = df.dropna(subset=["Date", "Description", "Amount"])
    df = df[~df["Description"].str.contains("Beginning balance", case=False, na=False)]
    df["Amount"] = df["Amount"].str.replace(",", "").astype(float)
    df = df.rename(columns={"Date": "transaction_date", "Description": "description", "Amount": "amount"})
    df = df[["transaction_date", "description", "amount"]]
    df["source"] = "checking"
    df["source_file"] = filepath.name

    return df


def parse_credit_card(filepath: Path) -> pd.DataFrame:
    df = pd.read_csv(
        filepath,
        dtype=str,
        engine="python",
        on_bad_lines="skip",
        quotechar='"',
    )

    df.columns = [c.strip() for c in df.columns]
    df = df.dropna(subset=["Posted Date", "Payee", "Amount"])
    df["Amount"] = df["Amount"].str.replace(",", "").astype(float) * -1
    df = df.rename(columns={"Posted Date": "transaction_date", "Payee": "description", "Amount": "amount"})
    df = df[["transaction_date", "description", "amount"]]
    df["source"] = "credit_card"
    df["source_file"] = filepath.name

    return df


def parse_all(data_dir: Path) -> pd.DataFrame:
    frames = []

    checking_dir = data_dir / "checking"
    credit_card_dir = data_dir / "credit_card"

    if checking_dir.exists():
        for f in sorted(checking_dir.glob("*.csv")):
            print(f"[INFO] Parsing checking file: {f.name}", end=' ')
            df = parse_checking(f)
            if not df.empty:
                frames.append(df)
                print(f"> Found {len(df)} transactions\n")

    if credit_card_dir.exists():
        for f in sorted(credit_card_dir.glob("*.csv")):
            print(f"[INFO] Parsing credit card file: {f.name}", end=' ')
            df = parse_credit_card(f)
            if not df.empty:
                frames.append(df)
                print(f"> Found {len(df)} transactions\n")

    if not frames:
        print("[WARN] No transactions found in any file")
        return pd.DataFrame()

    result = pd.concat(frames, ignore_index=True)
    result["transaction_date"] = pd.to_datetime(result["transaction_date"]).dt.date
    result["amount"] = result["amount"].astype(float)
    result = result.sort_values("transaction_date", ascending=False).reset_index(drop=True)

    return result