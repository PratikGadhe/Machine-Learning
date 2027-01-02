"""Run the whole experiment.

    python -m wattwise_ml.train            full run, scores the test period
    python -m wattwise_ml.train --quick    wiring check: tiny search, no test scores
"""

import argparse
import json
import platform
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import clone

from wattwise_ml.data import CSV_SHA256, load_raw
from wattwise_ml.data.config import PROJECT_ROOT
from wattwise_ml.data.split import split_dev_test
from wattwise_ml.evaluate import (
    compute_metrics,
    cross_validate_model,
    make_baselines,
    predict_wh,
    summarise,
)
from wattwise_ml.features import FEATURE_NAMES, build_features
from wattwise_ml.inference import load_model, save_model, write_metadata

from .experiments import sensor_experiment
from .models import MODEL_SPECS
from .select import select_model
from .tune import describe_params, tune


def log_target_comparison(search) -> dict:
    """Best validation RMSE found with and without the log target."""
    results = pd.DataFrame(search.cv_results_)
    is_log = results["params"].map(lambda p: p["func"] is not None)
    return {
        label: float(-results.loc[mask, "mean_test_score"].max())
        for label, mask in (("raw_target", ~is_log), ("log_target", is_log))
        if mask.any()
    }


def run(output_root: Path, quick: bool) -> Path:
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    report_dir = output_root / "reports" / run_id
    artifact_dir = output_root / "artifacts" / run_id

    X, y = build_features(load_raw())
    X_dev, y_dev, X_test, y_test = split_dev_test(X, y)
    libraries = {
        "python": platform.python_version(),
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "scikit-learn": sklearn.__version__,
        "joblib": joblib.__version__,
    }

    # --- Development period only from here until the choice is made ---------
    baselines = {
        name: {"cv": summarise(cross_validate_model(model, X_dev, y_dev))}
        for name, model in make_baselines().items()
    }

    fitted, models, fold_scores = {}, {}, {}
    for spec in MODEL_SPECS:
        started = time.perf_counter()
        search = tune(spec, X_dev, y_dev, n_iter=2 if quick else None)
        best = search.best_estimator_
        folds = cross_validate_model(best, X_dev, y_dev)

        fit_started = time.perf_counter()
        fitted[spec.key] = clone(best).fit(X_dev, y_dev)
        fit_seconds = time.perf_counter() - fit_started

        summary = summarise(folds)
        fold_scores[spec.key] = {m: folds[m].tolist() for m in ("rmse", "mae")}
        models[spec.key] = {
            "name": spec.name,
            "version": run_id,
            "hyperparameters": describe_params(search.best_params_),
            "cv": summary,
            "folds": json.loads(
                folds.reset_index().to_json(orient="records", date_format="iso")
            ),
            "candidates_tried": len(search.cv_results_["params"]),
            "log_target_experiment": log_target_comparison(search),
            "fit_seconds": fit_seconds,
        }
        print(
            f"{spec.name:28s} RMSE {summary['rmse']:6.2f}  MAE {summary['mae']:6.2f}  "
            f"R2 {summary['r2']:.3f}  ({time.perf_counter() - started:.0f}s)",
            flush=True,
        )

    selection = select_model(fold_scores)
    print("\n" + selection["reason"], flush=True)

    print("\nRoom and weather experiment...", flush=True)
    sensors = sensor_experiment(fitted, X_dev, y_dev)

    # --- The choice is frozen. Score the test period once -------------------
    if not quick:
        for name, model in make_baselines().items():
            model.fit(X_dev, y_dev)
            baselines[name]["test"] = compute_metrics(y_test, predict_wh(model, X_test))
        for key, model in fitted.items():
            models[key]["test"] = compute_metrics(y_test, predict_wh(model, X_test))

    # --- Save, then prove each saved file reproduces the model --------------
    metadata = {
        "run_id": run_id,
        "dataset_sha256": CSV_SHA256,
        "feature_names": FEATURE_NAMES,
        "library_versions": libraries,
        "selected": selection["selected"],
        "models": {k: save_model(m, artifact_dir, k) for k, m in fitted.items()},
    }
    write_metadata(artifact_dir, metadata)
    for key, model in fitted.items():
        reloaded = load_model(artifact_dir, key)
        if not np.array_equal(reloaded.predict(X_dev), model.predict(X_dev)):
            raise RuntimeError(f"Reloaded '{key}' predicts differently.")
        saved = metadata["models"][key]
        models[key]["artifact"] = {
            "path": f"artifacts/{run_id}/{saved['file']}",
            "sha256": saved["sha256"],
            "bytes": saved["bytes"],
        }

    report = {
        "run_id": run_id,
        "quick_run": quick,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "dataset": {"name": "UCI Appliances Energy Prediction", "sha256": CSV_SHA256},
        "split": {
            "train_start": X_dev.index.min().isoformat(),
            "train_end": X_dev.index.max().isoformat(),
            "test_start": X_test.index.min().isoformat(),
            "test_end": X_test.index.max().isoformat(),
            "train_rows": len(X_dev),
            "test_rows": len(X_test),
        },
        "feature_names": FEATURE_NAMES,
        "library_versions": libraries,
        "notes": [
            "Validation scores also guided tuning, so they are slightly optimistic.",
            "Test scores were computed after the model was selected.",
        ],
        "selection": selection,
        "baselines": baselines,
        "models": models,
        "sensor_experiment": sensors,
    }
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / "report.json").write_text(json.dumps(report, indent=2))
    print(f"\nReport: {report_dir / 'report.json'}\nModels: {artifact_dir}")
    return report_dir


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--output-root", type=Path, default=PROJECT_ROOT)
    args = parser.parse_args()
    run(args.output_root, args.quick)


if __name__ == "__main__":
    main()
