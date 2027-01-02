"""Load the raw CSV and refuse data that does not match what we expect.

Problems are reported, never repaired: filling or dropping values silently
would change what the model learns from without anyone noticing.
"""

import hashlib
from pathlib import Path

import pandas as pd

from .config import CSV_PATH, CSV_SHA256, EXPECTED_COLUMNS, INTERVAL, TARGET


class DataValidationError(ValueError):
    """The data does not match the expected structure or content."""


def sha256_of(path: Path) -> str:
    """Return the SHA-256 checksum of a file."""
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def validate(df: pd.DataFrame) -> None:
    """Raise DataValidationError listing every problem found in ``df``."""
    if list(df.columns) != EXPECTED_COLUMNS:
        missing = sorted(set(EXPECTED_COLUMNS) - set(df.columns))
        extra = sorted(set(df.columns) - set(EXPECTED_COLUMNS))
        raise DataValidationError(
            f"Unexpected columns. Missing: {missing}. Extra: {extra}."
        )
    if df.empty:
        raise DataValidationError("The dataset has no rows.")

    problems = []
    if not pd.api.types.is_datetime64_any_dtype(df["date"]):
        problems.append("'date' is not a datetime column")
    else:
        # A single check covers gaps, duplicates and wrong ordering.
        bad_steps = int((df["date"].diff().iloc[1:] != INTERVAL).sum())
        if bad_steps:
            problems.append(f"{bad_steps} timestamp steps are not exactly 10 minutes")

    n_missing = int(df.isna().sum().sum())
    if n_missing:
        problems.append(f"{n_missing} missing values")

    non_numeric = [
        c for c in df.columns
        if c != "date" and not pd.api.types.is_numeric_dtype(df[c])
    ]
    if non_numeric:
        problems.append(f"non-numeric columns: {non_numeric}")
    else:
        for column in (TARGET, "lights"):
            if (df[column] < 0).any():
                problems.append(f"negative values in '{column}'")

    if problems:
        raise DataValidationError("; ".join(problems))


def load_raw(path: Path = CSV_PATH, *, verify_checksum: bool = True) -> pd.DataFrame:
    """Read the raw CSV, check it and return it with ``date`` parsed."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found. Run: python -m wattwise_ml.data.download"
        )
    if verify_checksum and sha256_of(path) != CSV_SHA256:
        raise DataValidationError(
            f"{path} does not match the expected checksum. Download it again."
        )
    df = pd.read_csv(path, parse_dates=["date"])
    validate(df)
    return df
