import pandas as pd
from pathlib import Path


def detect_format(filepath: Path) -> str:
    with open(filepath, "r") as f:
        lines = [f.readline().strip() for _ in range(10)]

    for line in lines:
        if line.startswith("Date,Description,Amount"):
            return "bofa_checking"

    header = lines[0]
    if "Posted Date" in header and "Payee" in header:
        return "bofa_credit_card"
    elif "Transaction Date" in header and "Debit" in header:
        return "capital_one"

    return "unknown"


def parse_bofa_checking(filepath: Path) -> pd.DataFrame:
    with open(filepath, "r") as f:
        lines = f.readlines()

    header_idx = None
    for i, line in enumerate(lines):
        if line.strip().startswith("Date,Description,Amount"):
            header_idx = i
            break

    if header_idx is None:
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


def parse_bofa_credit_card(filepath: Path) -> pd.DataFrame:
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


def parse_capital_one(filepath: Path) -> pd.DataFrame:
    df = pd.read_csv(
        filepath,
        dtype=str,
        engine="python",
        on_bad_lines="skip",
        quotechar='"',
    )

    df.columns = [c.strip() for c in df.columns]
    df = df.dropna(subset=["Transaction Date", "Description"])

    # Capital One splits amounts into Debit and Credit columns
    df["Debit"] = df["Debit"].fillna("0").str.replace(",", "").astype(float)
    df["Credit"] = df["Credit"].fillna("0").str.replace(",", "").astype(float)
    df["amount"] = df["Credit"] - df["Debit"]

    df = df.rename(columns={"Transaction Date": "transaction_date", "Description": "description"})
    df = df[["transaction_date", "description", "amount"]]
    df["source"] = "credit_card"
    df["source_file"] = filepath.name

    return df


PARSERS = {
    "bofa_checking": parse_bofa_checking,
    "bofa_credit_card": parse_bofa_credit_card,
    "capital_one": parse_capital_one,
}


def parse_all(data_dir: Path) -> pd.DataFrame:
    frames = []

    for folder in ["checking", "credit_card"]:
        folder_path = data_dir / folder
        if not folder_path.exists():
            continue

        for f in sorted(folder_path.glob("*.csv")):
            fmt = detect_format(f)

            if fmt == "unknown":
                print(f"[WARN] Unknown format: {f.name}, skipping")
                continue

            parser = PARSERS[fmt]
            print(f"[INFO] Parsing file: '{f.name}' (format: {fmt}).", end=" ")
            df = parser(f)

            if not df.empty:
                frames.append(df)
                print(f"Found {len(df)} transactions")

    if not frames:
        print("[WARN] No transactions found in any file")
        return pd.DataFrame()

    result = pd.concat(frames, ignore_index=True)
    result["transaction_date"] = pd.to_datetime(result["transaction_date"], format="mixed").dt.date
    result["amount"] = result["amount"].astype(float)
    result = result.sort_values("transaction_date", ascending=False).reset_index(drop=True)

    return result