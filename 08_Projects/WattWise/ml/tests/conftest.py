"""Shared test data."""

import numpy as np
import pandas as pd
import pytest

from wattwise_ml.data import INTERVAL, TARGET


@pytest.fixture
def series() -> pd.DataFrame:
    """SYNTHETIC readings for testing code. Never used for analysis or training."""
    rows = 300
    rng = np.random.default_rng(0)
    return pd.DataFrame(
        {
            "date": pd.date_range("2020-01-03 22:00", periods=rows, freq=INTERVAL),
            TARGET: rng.integers(1, 100, rows) * 10,
        }
    )
