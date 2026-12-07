"""Loads borrower financials and calculates credit ratios in code, so the AI never does the math."""
import io
from pathlib import Path

import numpy as np
import pandas as pd

REQUIRED_COLUMNS = [
    "year",
    "revenue",
    "ebitda",
    "net_income",
    "interest_expense",
    "principal_repayment",
    "total_debt",
    "current_assets",
    "current_liabilities",
    "total_equity",
]

RATIO_DEFINITIONS = {
    "dscr": "Debt service coverage: EBITDA / (interest expense + principal repayment)",
    "debt_to_ebitda": "Leverage: total debt / EBITDA",
    "current_ratio": "Liquidity: current assets / current liabilities",
    "debt_to_equity": "Total debt / total equity",
    "ebitda_margin": "EBITDA / revenue",
    "revenue_growth": "Change in revenue from the previous year",
}


def load_financials(filename: str, content: bytes) -> pd.DataFrame:
    """Read a CSV or Excel file with one row per year and the REQUIRED_COLUMNS."""
    if Path(filename).suffix.lower() == ".xlsx":
        df = pd.read_excel(io.BytesIO(content))
    else:
        df = pd.read_csv(io.BytesIO(content))
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"The financials file is missing these columns: {', '.join(missing)}.")
    return df[REQUIRED_COLUMNS].sort_values("year").reset_index(drop=True)


def compute_ratios(df: pd.DataFrame) -> pd.DataFrame:
    ratios = pd.DataFrame({"year": df["year"]})
    ratios["dscr"] = df["ebitda"] / (df["interest_expense"] + df["principal_repayment"])
    ratios["debt_to_ebitda"] = df["total_debt"] / df["ebitda"]
    ratios["current_ratio"] = df["current_assets"] / df["current_liabilities"]
    ratios["debt_to_equity"] = df["total_debt"] / df["total_equity"]
    ratios["ebitda_margin"] = df["ebitda"] / df["revenue"]
    ratios["revenue_growth"] = df["revenue"].pct_change()
    # Division by zero gives infinity; show it as blank rather than a misleading number.
    return ratios.replace([np.inf, -np.inf], np.nan).round(2)


def financials_as_text(df: pd.DataFrame, ratios: pd.DataFrame) -> str:
    """Format inputs, ratios and ratio definitions for the prompt."""
    definitions = "\n".join(f"- {name}: {meaning}" for name, meaning in RATIO_DEFINITIONS.items())
    return (
        "Reported figures:\n"
        + df.to_string(index=False)
        + "\n\nCalculated ratios (blank = could not be calculated):\n"
        + ratios.to_string(index=False, na_rep="")
        + "\n\nRatio definitions:\n"
        + definitions
    )
