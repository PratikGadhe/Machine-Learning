"""Dashboard, reading, model and registration behaviour, on SYNTHETIC data."""

import pandas as pd
import pytest
from sqlalchemy import func, select

from app.db.models import Model, TrainingRun
from app.services.errors import RegistrationError
from app.services.readings import load_readings
from app.services.registry import register_run
from synthetic import build_synthetic_run


@pytest.fixture
def history(session):
    """Two hours of readings across midnight: 10, 20, ... 120 Wh."""
    load_readings(
        session,
        pd.DataFrame(
            {
                "date": pd.date_range("2020-01-01 23:00", periods=12, freq="10min"),
                "Appliances": range(10, 130, 10),
                "lights": 0,
            }
        ),
    )


def test_summary_when_empty(client):
    body = client.get("/api/v1/dashboard/summary").json()
    assert body["historical"]["readings"] == 0
    assert body["historical"]["average_wh"] is None
    assert body["predictions"] == {"total": 0, "average_wh": None, "latest_at": None}


def test_summary_of_history(client, history):
    historical = client.get("/api/v1/dashboard/summary").json()["historical"]
    assert historical["readings"] == 12
    assert historical["average_wh"] == 65
    assert (historical["minimum_wh"], historical["maximum_wh"]) == (10, 120)
    assert historical["start"] == "2020-01-01T23:00:00"


def test_consumption_by_day_and_hour(client, history):
    days = client.get("/api/v1/dashboard/consumption").json()
    assert [(d["total_wh"], d["readings"]) for d in days] == [(210, 6), (570, 6)]

    hours = client.get(
        "/api/v1/dashboard/consumption",
        params={"interval": "hour", "start": "2020-01-02T00:00:00"},
    ).json()
    assert [(h["period_start"], h["total_wh"]) for h in hours] == [
        ("2020-01-02T00:00:00", 570)
    ]


def test_hour_profile(client, history):
    assert client.get("/api/v1/dashboard/hour-profile").json() == [
        {"hour": 0, "average_wh": 95},
        {"hour": 23, "average_wh": 35},
    ]


def test_unknown_interval_is_rejected(client):
    url = "/api/v1/dashboard/consumption?interval=week"
    assert client.get(url).status_code == 422


def test_window_is_most_recent_first_with_the_actual(client, history):
    body = client.get("/api/v1/readings/window?at=2020-01-02T00:00:00").json()
    assert body["readings"] == [60, 50, 40, 30, 20, 10]
    assert body["actual_wh"] == 70


def test_window_just_after_the_data_has_no_actual(client, history):
    body = client.get("/api/v1/readings/window?at=2020-01-02T01:00:00").json()
    assert body["actual_wh"] is None


@pytest.mark.parametrize(
    "at, status",
    [
        ("2020-01-01T23:50:00", 404),  # only five readings before it
        ("2030-01-01T00:00:00", 404),
        ("2020-01-02T00:05:00", 422),
        ("0001-01-01T00:00:00", 422),
    ],
)
def test_window_without_a_full_hour(client, history, at, status):
    assert client.get(f"/api/v1/readings/window?at={at}").status_code == status


def test_model_endpoints_without_registration(client):
    assert client.get("/api/v1/models").json() == []
    assert client.get("/api/v1/models/comparison").status_code == 404
    assert client.get("/api/v1/models/selected").status_code == 404


def test_comparison_and_selected_model(client, registered):
    comparison = client.get("/api/v1/models/comparison").json()
    assert [m["algorithm"] for m in comparison["models"]] == [
        "linear", "decision_tree",
    ]
    assert [m["is_selected"] for m in comparison["models"]] == [False, True]
    assert comparison["baselines"][0]["name"] == "median"
    assert comparison["training"]["dataset_name"] == "synthetic"

    selected = client.get("/api/v1/models/selected").json()
    assert selected["model"]["algorithm"] == "decision_tree"
    assert selected["loaded"] is True
    assert selected["input_rules"]["readings"] == 6


def count(session, table):
    return session.scalar(select(func.count()).select_from(table))


def test_registering_twice_adds_nothing(session, trained):
    assert register_run(session, *trained) is True
    assert register_run(session, *trained) is False
    assert (count(session, TrainingRun), count(session, Model)) == (1, 2)


def test_newer_run_takes_over_the_selection(client, registered, session, tmp_path):
    newer = build_synthetic_run(tmp_path, "20200202T000000Z", "linear")
    register_run(session, *newer)

    selected = client.get("/api/v1/models/selected").json()["model"]
    assert (selected["algorithm"], selected["version"]) == ("linear", "20200202T000000Z")
    assert len(client.get("/api/v1/models").json()) == 4
    assert len(client.get("/api/v1/models/comparison").json()["models"]) == 2


def test_quick_run_is_not_registered(session, trained):
    report, artifact_dir = trained
    with pytest.raises(RegistrationError, match="quick"):
        register_run(session, {**report, "quick_run": True}, artifact_dir)


def test_missing_model_file_stops_registration(session, trained):
    report, artifact_dir = trained
    (artifact_dir / report["run_id"] / "linear.joblib").unlink()
    with pytest.raises(RegistrationError, match="linear"):
        register_run(session, report, artifact_dir)
    assert count(session, TrainingRun) == 0
