# WattWise

Forecasts household appliance energy use for the next 10 minutes. The full design is in [docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md).

**Progress:** Phase 5 (full-stack integration) is done and awaiting review.

## Setup

Requires Python 3.13, Node 24 and a running PostgreSQL (developed on 18). Run these from the `WattWise` folder.

```bash
python3 -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
pip install -e "ml[notebook,test]" -e "backend[test]"
```

On some Macs the files in `.venv` get marked hidden, and Python then skips the files that make the two local packages importable (`No module named 'app'` or `'wattwise_ml'`). Setting this in each new terminal avoids the problem:

```bash
export PYTHONPATH="$PWD/ml:$PWD/backend"
```

## Get the data

```bash
python -m wattwise_ml.data.download
```

This saves `data/raw/energydata_complete.csv` (about 12 MB, not committed) and checks it.

If it fails with `CERTIFICATE_VERIFY_FAILED` on macOS, point Python at the system certificate file and run it again:

```bash
SSL_CERT_FILE=/etc/ssl/cert.pem python -m wattwise_ml.data.download
```

## Set up the database

```bash
createdb wattwise
```

```bash
createdb wattwise_test
```

The defaults connect as your OS user without a password. To change that, copy `.env.example` to `.env`.

```bash
alembic -c backend/alembic.ini upgrade head
```

```bash
python backend/scripts/load_readings.py
```

## Train the models

```bash
python -m wattwise_ml.train
```

Saved models are not committed, so a new machine has to train once. This takes about 4 minutes on the development Mac. It tunes the nine algorithms, selects one, scores the test period and writes:

- `reports/<run_id>/report.json`: metrics, settings and the reason for the selection (committed)
- `artifacts/<run_id>/`: saved models and their checksums (not committed, rebuild with the command above)

Add `--quick --output-root <temporary folder>` to check the wiring without scoring the test period.

## Register the models

After training:

```bash
python backend/scripts/register_models.py
```

## Run the API

```bash
uvicorn app.main:app --reload
```

The health check is at <http://localhost:8000/api/v1/health> and the interactive docs, listing every endpoint, at <http://localhost:8000/docs>.

A forecast takes the six previous readings in Wh, most recent first:

```bash
curl -H 'Content-Type: application/json' -d '{"readings":[60,50,50,40,50,60],"target_time":"2027-01-02T10:00:00"}' http://localhost:8000/api/v1/predictions
```

## Run the web interface

Keep the API running, and in a second terminal:

```bash
npm --prefix frontend install
```

```bash
npm --prefix frontend run dev
```

Open <http://localhost:5173>. The pages are Dashboard, Predict, Model comparison, History and Model information.

## Run the tests

```bash
pytest ml
```

```bash
pytest backend
```

```bash
npm --prefix frontend test
```

The backend tests **erase** the database named by the `TEST_DATABASE_URL` environment variable (default `wattwise_test`). They refuse any name that does not end in `_test`.

## Open the notebooks

```bash
jupyter lab ml/notebooks
```

- `01_eda.ipynb`: exploratory analysis
- `02_features_and_baselines.ipynb`: hand-checked features, time split and baseline scores
- `03_model_comparison.ipynb`: results of the latest training run

In VS Code, select the `WattWise/.venv` kernel.

## Dataset

Candanedo, L. (2017). *Appliances Energy Prediction* [Dataset]. UCI Machine Learning Repository. <https://doi.org/10.24432/C5VC8G>. Licensed CC BY 4.0.
