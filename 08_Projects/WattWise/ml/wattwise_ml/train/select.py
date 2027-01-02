"""The selection rule, fixed before any results were seen.

It is given cross-validation results only, so the test period cannot
influence the choice.

1. Find the lowest mean validation RMSE.
2. Models within one standard error of it are tied.
3. Among tied models, keep those whose MAE is within one standard error of the
   lowest tied MAE.
4. Of those, take the simplest (the order of MODEL_SPECS).

Fold-to-fold stability enters through the standard errors and is reported.
"""

import math

from .models import MODEL_SPECS

COMPLEXITY = [spec.key for spec in MODEL_SPECS]


def _standard_error(values: list[float]) -> float:
    n = len(values)
    mean = sum(values) / n
    return math.sqrt(sum((v - mean) ** 2 for v in values) / (n - 1) / n)


def _mean(values: list[float]) -> float:
    return sum(values) / len(values)


def select_model(fold_scores: dict[str, dict[str, list[float]]]) -> dict:
    """``fold_scores[key]`` holds the lists ``rmse`` and ``mae``, one per fold."""
    rmse = {k: _mean(v["rmse"]) for k, v in fold_scores.items()}
    mae = {k: _mean(v["mae"]) for k, v in fold_scores.items()}

    best_rmse = min(rmse, key=rmse.get)
    rmse_limit = rmse[best_rmse] + _standard_error(fold_scores[best_rmse]["rmse"])
    tied = [k for k in rmse if rmse[k] <= rmse_limit]

    best_mae = min(tied, key=mae.get)
    mae_limit = mae[best_mae] + _standard_error(fold_scores[best_mae]["mae"])
    finalists = [k for k in tied if mae[k] <= mae_limit]

    chosen = min(finalists, key=COMPLEXITY.index)
    reason = (
        f"Lowest validation RMSE was {rmse[best_rmse]:.2f} Wh ({best_rmse}). "
        f"Tied within one standard error (RMSE <= {rmse_limit:.2f}): "
        f"{', '.join(sorted(tied, key=rmse.get))}. "
        f"Of these, MAE <= {mae_limit:.2f}: {', '.join(sorted(finalists, key=mae.get))}. "
        f"Simplest of those: {chosen} "
        f"(RMSE {rmse[chosen]:.2f}, MAE {mae[chosen]:.2f})."
    )
    return {"selected": chosen, "tied": tied, "finalists": finalists, "reason": reason}
