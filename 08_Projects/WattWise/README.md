# WattWise

Forecasts household appliance energy use for the next 10 minutes. The full design is in [docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md).

It compares nine regression algorithms, serves the selected one through a REST API, stores each forecast and shows everything in a web interface. It is an educational project, run on your own machine.

## How it fits together

```
React (frontend/) ── REST ──> FastAPI (backend/) ──> PostgreSQL
                                     │
                                     └──> saved model <── training (ml/)
```

Training runs offline. The API loads the selected model and never trains. Both build features with the same code, in `ml/wattwise_ml/features`.

## Results

Errors in Wh per 10 minutes, from run `20270102T054858Z`. Lower is better.

| Model | Validation MAE | Validation RMSE | Test MAE | Test RMSE |
|---|---|---|---|---|
| Random Forest | 29.9 | 64.1 | 25.8 | 58.9 |
| Gradient Boosting | 30.1 | 64.7 | 25.6 | 58.7 |
| Decision Tree (selected) | 28.5 | 66.2 | 24.4 | 60.6 |
| Ridge Regression | 30.3 | 66.7 | 27.1 | 60.1 |
| Elastic Net | 30.2 | 66.8 | 27.0 | 60.2 |
| KNN | 31.3 | 66.9 | 26.6 | 60.3 |
| Lasso Regression | 30.3 | 67.0 | 27.1 | 60.1 |
| Linear Regression | 30.4 | 67.0 | 27.1 | 60.1 |
| Support Vector Regression | 27.5 | 67.1 | 23.2 | 59.5 |
| Baseline: always the median | 50.9 | 109.9 | 43.3 | 98.0 |
| Baseline: repeat the last reading | 30.3 | 73.0 | 26.7 | 66.4 |

The selected model is not the one with the lowest RMSE: models within one standard error count as tied, and the rule, fixed before the run, prefers the simpler one. The full record is in [the report](reports/20270102T054858Z/report.json).

## Limitations

- Sudden spikes are hard to foresee and are often forecast badly.
- The data is one house over about four and a half months of 2016.
- It forecasts appliance energy only, not total household electricity.
- There is no login. Do not expose the API or the web server to a network.

## Setup

Requires Python 3.13, Node 24 and a running PostgreSQL (developed on 18). The end-to-end tests also need Google Chrome. Run these from the `WattWise` folder.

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

```bash
createdb wattwise_e2e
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

### End-to-end tests

These drive the real application in Chrome: API, database and trained models. Train the models first.

```bash
npm --prefix frontend run e2e
```

They use ports 8001 and 5174, so your running app is left alone. They **erase** the database named by `E2E_DATABASE_URL` (default `wattwise_e2e`), and refuse any name that does not end in `_e2e`.

The backend tests **erase** the database named by the `TEST_DATABASE_URL` environment variable (default `wattwise_test`). They refuse any name that does not end in `_test`.

## Open the notebooks

```bash
jupyter lab ml/notebooks
```

- `01_eda.ipynb`: exploratory analysis
- `02_features_and_baselines.ipynb`: hand-checked features, time split and baseline scores
- `03_model_comparison.ipynb`: results of the latest training run

In VS Code, select the `WattWise/.venv` kernel.

## If something goes wrong

| Symptom | Cause and fix |
|---|---|
| `No module named 'app'` or `'wattwise_ml'` | Run the `export PYTHONPATH` line under Setup |
| The page says it cannot reach the API | Start the API, and open the page as `localhost:5173`, not `127.0.0.1:5173` |
| "The database is not set up" | Run the `alembic` command under Set up the database |
| "No model is registered" | Train, then register the models |
| "The selected model cannot be loaded" | The saved files are missing or changed. Train and register again |

## Dataset

Candanedo, L. (2017). *Appliances Energy Prediction* [Dataset]. UCI Machine Learning Repository. <https://doi.org/10.24432/C5VC8G>. Licensed CC BY 4.0.
