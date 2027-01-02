import json

import numpy as np
import pytest

from app.core.config import PROJECT_ROOT
from app.services.model_store import ModelStore
from app.services.registry import register_run
from wattwise_ml.data import CSV_PATH, load_raw
from wattwise_ml.evaluate import predict_wh
from wattwise_ml.features import build_features
from wattwise_ml.inference import load_model

URL = "/api/v1/predictions"
REQUEST = {"readings": [60, 50, 50, 40, 50, 60], "target_time": "2027-01-02T10:00:00"}


def test_forecast_is_saved_with_its_model_version(client, registered):
    response = client.post(URL, json=REQUEST)

    assert response.status_code == 201
    body = response.json()
    assert body["unit"] == "Wh"
    assert body["model"]["algorithm"] == "decision_tree"
    assert body["model"]["version"] == "20200101T000000Z"
    assert body["readings"] == REQUEST["readings"]
    assert body["source"] == "manual"
    assert body["warnings"] == []
    assert client.get(f"{URL}/{body['id']}").json() == body


def test_unusual_readings_are_accepted_with_a_warning(client, registered):
    body = client.post(URL, json={**REQUEST, "readings": [1500] * 6}).json()
    assert "outside 10 to 1080" in body["warnings"][0]


@pytest.mark.parametrize(
    "change, field",
    [
        ({"readings": [1] * 5}, "body.readings"),
        ({"readings": [1] * 7}, "body.readings"),
        ({"readings": [-1, 1, 1, 1, 1, 1]}, "body.readings.0"),
        ({"readings": [1, 2001, 1, 1, 1, 1]}, "body.readings.1"),
        ({"readings": [1, 1, "x", 1, 1, 1]}, "body.readings.2"),
        ({"target_time": "2027-01-02T10:05:00"}, "body.target_time"),
        ({"target_time": "2027-01-02T10:00:00Z"}, "body.target_time"),
        ({"target_time": "soon"}, "body.target_time"),
        ({"source": "guess"}, "body.source"),
        ({"temperature": 20}, "body.temperature"),
    ],
)
def test_invalid_input_is_explained_and_not_saved(client, registered, change, field):
    response = client.post(URL, json={**REQUEST, **change})

    assert response.status_code == 422
    assert field in [d["field"] for d in response.json()["error"]["details"]]
    assert client.get(URL).json()["total"] == 0


@pytest.mark.parametrize("number", ["NaN", "Infinity", "1e999"])
def test_non_finite_readings_are_rejected(client, registered, number):
    content = json.dumps(REQUEST).replace("60,", f"{number},", 1)
    response = client.post(
        URL, content=content, headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 422


def test_no_model_means_503_and_nothing_saved(client):
    response = client.post(URL, json=REQUEST)
    assert response.status_code == 503
    assert client.get(URL).json()["total"] == 0


def test_altered_model_file_is_refused(client, app, registered):
    _, artifact_dir = registered
    with open(artifact_dir / "20200101T000000Z" / "decision_tree.joblib", "ab") as f:
        f.write(b"x")
    app.state.model_store = ModelStore(artifact_dir)

    assert client.post(URL, json=REQUEST).status_code == 503


def test_history_is_newest_first_paginated_and_filtered(client, registered):
    ids = [client.post(URL, json=REQUEST).json()["id"] for _ in range(3)]

    page = client.get(URL, params={"limit": 2}).json()
    assert [p["id"] for p in page["items"]] == ids[::-1][:2]
    assert page["total"] == 3
    rest = client.get(URL, params={"limit": 2, "offset": 2}).json()
    assert [p["id"] for p in rest["items"]] == ids[:1]

    model_id = page["items"][0]["model"]["id"]
    assert client.get(URL, params={"model_id": model_id}).json()["total"] == 3
    assert client.get(URL, params={"model_id": model_id + 999}).json()["total"] == 0
    future = {"created_from": "2999-01-01T00:00:00Z"}
    assert client.get(URL, params=future).json()["total"] == 0


@pytest.mark.parametrize(
    "path", ["?limit=0", "?limit=101", "?offset=-1", "?created_from=2027-01-01", "/0"]
)
def test_bad_history_queries_are_rejected(client, registered, path):
    assert client.get(URL + path).status_code == 422


def test_missing_prediction_is_404(client, registered):
    response = client.get(f"{URL}/999999")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


REPORTS = sorted((PROJECT_ROOT / "reports").glob("*/report.json"))


@pytest.mark.skipif(
    not (
        CSV_PATH.exists()
        and REPORTS
        and (PROJECT_ROOT / "artifacts" / REPORTS[-1].parent.name).exists()
    ),
    reason="needs the dataset and trained models",
)
def test_api_matches_offline_predictions(client, app, session):
    """The selected real model, through the API and offline, on the same rows."""
    report = json.loads(REPORTS[-1].read_text())
    artifact_dir = PROJECT_ROOT / "artifacts"
    register_run(session, report, artifact_dir)
    app.state.model_store = ModelStore(artifact_dir)

    df = load_raw()
    X, _ = build_features(df)
    model = load_model(
        artifact_dir / report["run_id"], report["selection"]["selected"]
    )
    offline = predict_wh(model, X)
    readings = df["Appliances"].to_numpy()

    for row in np.random.default_rng(0).choice(len(X), size=200, replace=False):
        position = row + 6  # X starts at the seventh reading
        request = {
            "readings": readings[position - 6 : position][::-1].tolist(),
            "target_time": X.index[row].isoformat(),
        }
        body = client.post(URL, json=request).json()
        assert body["predicted_wh"] == pytest.approx(offline[row], abs=1e-9)
