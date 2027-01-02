# WattWise: Project Plan

**Intelligent Energy Consumption Prediction System**

**Status:** Approved on 2 January 2027. Phase 0 is frozen. Phases 1 to 6 are built; Phase 6 awaits review.
**Date:** 2 January 2027

---

## 1. Project overview

WattWise is a full-stack Machine Learning application that forecasts household appliance energy use. It compares nine supervised regression algorithms, serves the selected model through a REST API, stores predictions in PostgreSQL and presents results in a React dashboard.

It is an educational project built with real-world engineering practices. It should demonstrate correct ML methodology as clearly as working software.

### Users can

1. Explore historical energy consumption on a dashboard.
2. Enter recent readings and get a forecast.
3. Compare the regression algorithms.
4. View past predictions and their inputs.
5. See which model is in use and how well it performs.

## 2. Agreed decisions

| Decision | Choice |
|---|---|
| Dataset | UCI Appliances Energy Prediction |
| Problem | Forecast appliance energy use for the next 10 minutes |
| Authentication | Not in version 1 |
| Environment | Separate virtual environment for WattWise, inside the existing learning repository |
| Extra tools | React Router, Vitest, Testing Library, Playwright, pytest, httpx |

## 3. Development rules

1. Work one phase at a time. Do not start a phase until the previous one is reviewed and approved.
2. Every phase follows: understand, discuss, identify affected files, manual setup, implement the approved scope, test, review, document, freeze.
3. No unnecessary features, technologies or abstraction.
4. No dummy or hardcoded results, metrics or predictions.
5. Keep code modular. Keep secrets and configuration in environment variables.
6. Include meaningful error handling and tests.
7. Explain important implementation decisions.
8. Change approved decisions only with justification and discussion.
9. Inspect existing files before changing them.
10. Never fabricate observations, silently fill missing values or redefine the target. Label synthetic data as synthetic.

## 4. Dataset

### 4.1 Source

- Page: <https://archive.ics.uci.edu/dataset/374/appliances+energy+prediction>
- Authors' repository: <https://github.com/LuisM78/Appliances-energy-prediction-data>
- Licence: CC BY 4.0
- DOI: 10.24432/C5VC8G
- Citation: Candanedo, L. (2017). *Appliances Energy Prediction* [Dataset]. UCI Machine Learning Repository.
- File: `energydata_complete.csv`, SHA-256 `2820bf712ad0275cb18b85a05250926100d8e65ebb9f4d2d016ca91ea152a25d`

### 4.2 Profile (checked on the downloaded file)

| Item | Finding |
|---|---|
| Size | 19,735 rows, 29 columns |
| Period | 11 January 2016 17:00 to 27 May 2016 18:00 |
| Interval | 10 minutes, no gaps or duplicate timestamps |
| Missing values | None |
| Duplicate rows | None |
| Target column | `Appliances`, energy in Wh per 10-minute interval |
| Target distribution | Mean 97.7, median 60, minimum 10, maximum 1080, skew 3.4, steps of 10 Wh |
| Other columns | `lights`, indoor temperature and humidity, weather, `rv1`, `rv2` |

### 4.3 Things to keep in mind

- The target is **appliance** energy. Lights are recorded separately, so it is not total household electricity.
- The data comes from one low-energy house over about 4.5 months.
- Weather comes from Chièvres airport, Belgium. The source says some hourly values were interpolated.
- `rv1` and `rv2` are random noise added by the authors and are dropped.
- The authors' script splits rows at random. This leaks information between neighbouring time steps, so their scores are not our benchmark.

### 4.4 Why forecasting

Exploratory Random Forest, untuned, on the first 80% of the data:

| Inputs | Random 5-fold R² | Time-ordered 5-fold R² |
|---|---|---|
| All sensors, weather, time | 0.56 | -0.09 |
| Compact conditions and time | 0.52 | 0.09 |

Estimating consumption from room and weather conditions does not generalise to later periods. Recent consumption does, so WattWise is a forecasting application.

## 5. Prediction problem

> Given the previous hour of appliance readings and the target time, forecast appliance energy use in Wh for that 10-minute interval.

### 5.1 Target

`Appliances` at time *t* (Wh per 10 minutes).

### 5.2 User inputs

| Input | Description | Validation |
|---|---|---|
| Six readings | Appliance Wh at t-1 to t-6 | Required, 0 to 2000. Warn outside the observed 10 to 1080 |
| Target time | Date and time of interval *t* | Required, on a 10-minute boundary |

"Load from history" fills both from a past moment and shows the actual value beside the forecast.

The dataset's timestamps are local time without a time zone. The application treats target times the same way.

### 5.3 Model features (derived by code)

- Lags 1, 2 and 3
- Mean of the six readings
- Hour of day as sine and cosine
- Day of week
- Weekend flag

Room and weather features did not improve exploratory results. Phase 1 tests them again. If the evidence changes, the feature list and input form are revised and approved before Phase 2.

Any sensor feature must be taken from t-1 or earlier, never from time *t*.

## 6. ML strategy

### 6.1 Steps

1. Load the data and check its checksum, columns and 10-minute spacing.
2. Explore the development period.
3. Clean and build features using past values only.
4. Split by time.
5. Score baselines.
6. Train the nine algorithms.
7. Tune with time-ordered cross-validation.
8. Evaluate and compare.
9. Select a model.
10. Save the pipelines, metadata and report.

### 6.2 Split

- **Test:** the final 20% of the data (from about 30 April 2016). Used once, after model selection is frozen.
- **Development:** the first 80%, with 5-fold expanding-window validation. Each fold trains on the past and validates on the period after it.

Exploratory models were never trained or scored on the test period. The descriptive profile in 4.2 covers the whole file.

### 6.3 Baselines

- Median of the training target
- Persistence: the last reading

### 6.4 Algorithms

Linear Regression, Ridge, Lasso, Elastic Net, KNN, SVR, Decision Tree, Random Forest and Gradient Boosting.

Scaling lives inside each scikit-learn `Pipeline`, so it is fitted on training folds only. A log-transformed target is tried as an experiment and judged on errors in Wh.

### 6.5 Metrics

| Metric | Meaning here |
|---|---|
| MAE | Typical miss in Wh |
| MSE | Squared error in Wh², dominated by spikes |
| RMSE | Square root of MSE, in Wh. A large gap above MAE means some large misses |
| R² | Variation explained compared with always predicting the average. Can be negative |

### 6.6 Model selection

1. Rank by mean validation RMSE.
2. Treat models within one standard error of the best as tied.
3. Among tied models, compare MAE and stability across folds.
4. Then prefer the simpler, faster and smaller model.
5. Record the reason for the choice in the report.

All nine models are then scored once on the test period for the comparison page. Test scores do not change the choice. The served model is the one fitted on the development period, so its reported test metrics describe it exactly.

### 6.7 Exploratory results

These are untuned, on the development period only. They guide the plan and are **not** results to show in the application.

| Approach | MAE (Wh) | RMSE (Wh) | R² |
|---|---|---|---|
| Median | 50.5 | 108.9 | -0.16 |
| Persistence | 30.1 | 72.7 | 0.48 |
| Ridge | 30.1 | 66.7 | 0.56 |
| KNN | 31.0 | 67.0 | 0.56 |
| SVR | 27.3 | 66.4 | 0.57 |
| Gradient Boosting | 30.1 | 65.1 | 0.58 |
| Random Forest | 30.7 | 64.5 | 0.59 |

Linear Regression, Lasso, Elastic Net and Decision Tree have not been tried yet.

Expect modest gains over persistence: about 11% lower RMSE at best so far.

### 6.8 Artifacts and versions

- Each training run has an ID.
- `artifacts/<run_id>/` holds one Joblib pipeline per model and a metadata file: feature list, data checksum, library versions, file checksums.
- `reports/<run_id>/` holds the JSON report and figures, and is committed to Git.
- A register script copies the report into the database. The report is the source of truth.
- Joblib files can run code when loaded, so the backend loads only files produced by this project and checks their checksum first.

## 7. Architecture

```
React (Vite, Tailwind, Recharts)
        │ REST/JSON
FastAPI: routes → services → repositories → PostgreSQL
                     │
                     └→ inference → saved pipeline (loaded at startup)

Offline: notebooks → wattwise_ml → artifacts + reports → register into database
```

| Layer | Responsibility |
|---|---|
| Routes | HTTP and request validation |
| Services | Business rules |
| Repositories | Database access |
| Inference | Load the pipeline and predict |
| `wattwise_ml` | Feature building, training and evaluation |

Training and the API use the same feature code. The API never trains a model.

A negative model output is set to 0, and this rule is applied in evaluation too.

## 8. Database schema

### `training_runs`

| Column | Type | Notes |
|---|---|---|
| id | UUID | Primary key |
| dataset_name, dataset_sha256 | text | Required |
| train_start, train_end, test_start, test_end | timestamp | Required |
| feature_names | JSONB | Required |
| library_versions | JSONB | Required |
| baseline_metrics | JSONB | Median and persistence |
| created_at | timestamptz | Defaults to now |

### `models`

| Column | Type | Notes |
|---|---|---|
| id | integer identity | Primary key |
| run_id | UUID | Foreign key to `training_runs` |
| name, algorithm, version | text | Unique (algorithm, version) |
| cv_mae, cv_mse, cv_rmse, cv_r2, cv_rmse_std | double precision | Required |
| test_mae, test_mse, test_rmse, test_r2 | double precision | Required |
| fit_seconds | double precision | |
| hyperparameters | JSONB | |
| artifact_path, artifact_sha256 | text | Required |
| is_selected | boolean | Partial unique index allows only one selected model |
| created_at | timestamptz | Defaults to now |

### `predictions`

| Column | Type | Notes |
|---|---|---|
| id | bigint identity | Primary key |
| model_id | integer | Foreign key to `models`, delete restricted |
| target_time | timestamp | Required |
| input_data | JSONB | Six readings and source (`manual` or `history`) |
| predicted_wh | double precision | Check ≥ 0 |
| created_at | timestamptz | Indexed |

Index: `created_at` and `model_id`.

### `energy_readings`

| Column | Type | Notes |
|---|---|---|
| recorded_at | timestamp | Primary key |
| appliances_wh | integer | Check ≥ 0 |
| lights_wh | integer | Check ≥ 0 |

Holds the historical dataset for charts and "Load from history".

### Relationships

- One training run has many models.
- One model has many predictions.

### Later: authentication

Version 1 is a single-user local application, so there is no `users` table. A later migration can add `users` (id, name, unique email, password hash, created_at) and `predictions.user_id`. Passwords are stored only as secure hashes.

## 9. API

Base path: `/api/v1`

| Method and path | Purpose |
|---|---|
| `POST /predictions` | Validate, forecast and save |
| `GET /predictions` | History, paginated, filtered by model and date |
| `GET /predictions/{id}` | One prediction |
| `GET /dashboard/summary` | Average, minimum, maximum and prediction counts |
| `GET /dashboard/consumption` | Historical series by hour or day |
| `GET /dashboard/hour-profile` | Average by hour of day (added in Phase 3 for the dashboard chart) |
| `GET /readings/window?at=` | Six readings before a past time, plus the actual value |
| `GET /models` | All registered models |
| `GET /models/comparison` | Metrics and baselines |
| `GET /models/selected` | Selected model and its input rules |
| `GET /health` | Database and model status |

Recent predictions use `GET /predictions?limit=5`.

Errors use one consistent JSON shape: 422 for invalid input, 404 for a missing record, 503 when no valid model is loaded. Internal details are not returned to the client.

## 10. Frontend

Responsive sidebar layout, minimal and data-oriented.

| Route | Page | Main components |
|---|---|---|
| `/` | Dashboard | Stat cards, consumption trend, hour-of-day profile, recent predictions |
| `/predict` | Energy Prediction | Six-reading form, date and time, history loader, result card |
| `/compare` | Model Comparison | Metrics table, metric charts, baselines, selected badge |
| `/history` | Prediction History | Filters, paginated table, detail drawer |
| `/model` | Model Information | Algorithms, version, dataset, training details, limitations |

Shared components: layout, stat card, chart card, data table, and loading, empty and error states.

The interface labels historical dataset figures separately from user predictions and never presents anything as live consumption.

## 11. Folder structure

```
WattWise/
├── frontend/
│   ├── src/{api,components,pages,hooks}
│   └── e2e/
├── backend/
│   ├── app/{api,schemas,services,repositories,db,core}
│   ├── alembic/
│   ├── scripts/          # register models, load readings
│   └── tests/
├── ml/
│   ├── wattwise_ml/{data,features,train,evaluate,inference}
│   ├── notebooks/
│   └── tests/
├── data/raw/             # ignored by Git, fetched by script
├── artifacts/<run_id>/   # ignored by Git
├── reports/<run_id>/     # committed
├── docs/PROJECT_PLAN.md
├── .env.example
├── .gitignore
└── README.md
```

Configuration comes from environment variables, such as `DATABASE_URL`, `MODEL_ARTIFACT_DIR`, `CORS_ORIGINS` and `VITE_API_BASE_URL`.

## 12. Roadmap and acceptance criteria

Tests are written inside each phase. Phase 6 is the final review.

### Phase 0: Research and planning

- Dataset research, requirements, architecture, database design, this document.
- **Done when:** this plan is approved.

### Phase 1: Data and ML experimentation

- Environment and pinned dependencies, download script, EDA notebook, feature module, nine models, tuning, comparison, saving.
- **Done when:**
  - One command reproduces the report from the raw file.
  - Tests show no feature uses the target time or later.
  - Every fold trains only on data earlier than its validation period.
  - Baselines appear next to all nine models.
  - A reloaded model gives identical predictions.
  - The selected model and reason are recorded.

### Phase 2: Backend foundation

- FastAPI skeleton, configuration, SQLAlchemy models, Alembic migrations, loading of historical readings.
- **Done when:**
  - Migrations upgrade and downgrade cleanly on an empty database.
  - All 19,735 readings load, and loading twice creates no duplicates.
  - Health check and database tests pass.

### Phase 3: ML backend integration

- Model registration and loading, prediction service, validation, storage, model, dashboard and reading APIs.
- **Done when:**
  - API predictions match offline predictions for the same inputs.
  - Invalid input returns clear errors.
  - Predictions are saved with their model version.
  - API tests pass.

### Phase 4: Frontend

- React setup and the five pages.
- **Done when:**
  - Every page uses real API data.
  - Pages work on mobile and desktop widths.
  - Loading, empty and error states are handled.
  - Component tests pass.

### Phase 5: Full-stack integration

- Complete prediction workflow, error handling, setup instructions.
- **Done when:** from a fresh setup, a forecast goes from the form to the database and appears in history.

### Phase 6: Testing and final review

- End-to-end tests, documentation, review.
- **Done when:** all tests pass and the application can be run by following the README alone.

## 13. Risks

| Risk | Response |
|---|---|
| Modest accuracy and hard-to-predict spikes | Show baselines and limitations; do not chase a high R² |
| One house, 4.5 months of 2016 | Present it as a demonstration, not advice for other homes |
| Later months differ from earlier ones | Report spread across folds, not only the mean |
| Training and API features drift apart | One shared feature module and a parity test |
| Unsafe or incompatible model files | Checksums, version checks, own files only |
| Typing six readings is tedious | History loader |
| Scope creep | Phase approval and freeze |

## 14. Dependencies

**Available on the development machine:** Python 3.13, Node 24, PostgreSQL 18 (running). NumPy, pandas, scikit-learn, Joblib and Jupyter are in the parent repository's environment and will be pinned in the WattWise environment.

**To install in the phase that needs them:**

| Area | Packages |
|---|---|
| ML | numpy, pandas, scikit-learn, joblib, jupyter, matplotlib, seaborn |
| Backend | fastapi, uvicorn, pydantic, pydantic-settings, sqlalchemy, alembic, psycopg |
| Frontend | react, vite, tailwindcss, recharts, react-router |
| Testing | pytest, httpx, vitest, @testing-library/react, playwright |
