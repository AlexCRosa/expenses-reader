import pandas as pd
from pathlib import Path


def detect_format(filepath):
    """Read the first few lines of a CSV to figure out which bank it came from."""
    with open(filepath, "r") as f:
        for i, line in enumerate(f):
            stripped = line.strip()

            # BoFA checking has a summary block, so the header could be a few lines down
            if stripped.startswith("Date,Description,Amount"):
                return "bofa_checking", i

            # For credit cards, the header is always the first line
            if i == 0:
                if "Posted Date" in stripped and "Payee" in stripped:
                    return "bofa_credit_card", 0
                elif "Transaction Date" in stripped and "Debit" in stripped:
                    return "capital_one_credit_card", 0

            if i >= 10:
                break

    return "unknown", None


def read_csv(filepath, skiprows=None):
    """Read a CSV file handling messy quoting and bad lines."""
    df = pd.read_csv(
        filepath,
        skiprows=skiprows,
        dtype=str,
        engine="python",
        on_bad_lines="skip",
        quotechar='"',
    )
    df.columns = [c.strip() for c in df.columns]
    return df


def clean_amount(amount_series):
    """Remove commas and dollar signs from amount strings and convert to float."""
    return amount_series.str.replace(",", "").str.replace("$", "").astype(float)


def parse_bofa_checking(filepath, header_idx):
    df = read_csv(filepath, skiprows=header_idx)
    df = df.dropna(subset=["Date", "Description", "Amount"])
    df = df[~df["Description"].str.contains("Beginning balance", case=False, na=False)]
    df["amount"] = clean_amount(df["Amount"])

    df = df.rename(columns={"Date": "transaction_date", "Description": "description"})
    df = df[["transaction_date", "description", "amount"]]
    df["source"] = "checking"
    df["source_file"] = filepath.name
    return df


def parse_bofa_credit_card(filepath):
    df = read_csv(filepath)
    df = df.dropna(subset=["Posted Date", "Payee", "Amount"])
    df["amount"] = clean_amount(df["Amount"]) * -1

    df = df.rename(columns={"Posted Date": "transaction_date", "Payee": "description"})
    df = df[["transaction_date", "description", "amount"]]
    df["source"] = "credit_card"
    df["source_file"] = filepath.name
    return df


def parse_capital_one_credit_card(filepath):
    df = read_csv(filepath)
    df = df.dropna(subset=["Transaction Date", "Description"])

    # Capital One has separate Debit and Credit columns instead of one Amount
    debit = clean_amount(df["Debit"].fillna("0"))
    credit = clean_amount(df["Credit"].fillna("0"))
    df["amount"] = credit - debit # It is not the ideal here, but that's ok since the transactions are either debit or credit

    df = df.rename(columns={"Transaction Date": "transaction_date", "Description": "description"})
    df = df[["transaction_date", "description", "amount"]]
    df["source"] = "credit_card"
    df["source_file"] = filepath.name
    return df


def parse_all(data_dir):
    """Parse all CSV files from checking/ and credit_card/ folders."""
    frames = []

    for folder in ["checking", "credit_card"]:
        folder_path = Path(data_dir) / folder
        if not folder_path.exists():
            continue

        for file in sorted(folder_path.glob("*.csv")):
            file_format, header_idx = detect_format(file)

            if file_format == "unknown":
                print(f"[WARN] Unknown format: {file.name}, skipping")
                continue

            if file_format == "bofa_checking":
                df = parse_bofa_checking(file, header_idx)
            elif file_format == "bofa_credit_card":
                df = parse_bofa_credit_card(file)
            elif file_format == "capital_one_credit_card":
                df = parse_capital_one_credit_card(file)

            if not df.empty:
                frames.append(df)
                print(f"Found {len(df)} transactions on '{file.name}' file. (format: {file_format})")

    if not frames:
        print("[WARN] No transactions found")
        return pd.DataFrame()

    # Combine all dataframes and normalize dates
    result = pd.concat(frames, ignore_index=True)
    result["transaction_date"] = pd.to_datetime(result["transaction_date"], format="mixed").dt.date
    result["amount"] = result["amount"].astype(float)
    result = result.sort_values("transaction_date", ascending=False).reset_index(drop=True)
    return result