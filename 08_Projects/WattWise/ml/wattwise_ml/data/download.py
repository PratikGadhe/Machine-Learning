"""Download the dataset from UCI into data/raw/.

Usage: python -m wattwise_ml.data.download
"""

import io
import urllib.request
import zipfile

from .config import CSV_NAME, CSV_PATH, CSV_SHA256, DATASET_URL
from .load import DataValidationError, load_raw, sha256_of


def download() -> None:
    """Fetch the CSV unless a verified copy is already present."""
    if CSV_PATH.exists() and sha256_of(CSV_PATH) == CSV_SHA256:
        print(f"Already present and verified: {CSV_PATH}")
        return

    print(f"Downloading {DATASET_URL}")
    with urllib.request.urlopen(DATASET_URL, timeout=60) as response:
        archive = zipfile.ZipFile(io.BytesIO(response.read()))

    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    partial = CSV_PATH.with_suffix(".partial")
    partial.write_bytes(archive.read(CSV_NAME))
    if sha256_of(partial) != CSV_SHA256:
        partial.unlink()
        raise DataValidationError(
            "The downloaded file differs from the version this project was "
            "planned on. Nothing was saved."
        )
    partial.replace(CSV_PATH)
    print(f"Saved and verified: {CSV_PATH}")


if __name__ == "__main__":
    download()
    df = load_raw()
    print(f"{len(df):,} rows, {df.shape[1]} columns, all checks passed")
