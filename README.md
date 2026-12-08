# Monitoring Ketinggian Air - Azure

Azure implementation of the hydrology medallion pipeline.

## Services

```text
ADLS Gen2
  bronze -> silver -> gold

Synapse
  trigger -> pl_daily_hidrologi_syn
  01_ingest -> 02_silver -> 03_gold -> 04_predict -> 05_publish_serving

Azure ML
  LightGBM training + managed MLflow
  schedule -> weekly retrain

Container Apps
  FastAPI + React, minReplicas 0

Key Vault, ACR, Log Analytics, Application Insights
```

## Repository layout

```text
scripts/              deployment helpers
synapse/notebooks/    PySpark notebooks
synapse/pipeline/     Synapse pipeline definition
synapse/trigger/      schedule trigger
azureml/              training image, environment, job
serving/              API and dashboard containers
serving/web/          React frontend
docs/                 architecture, runbook, RBAC
```

## Frontend

The approved Google Stitch design is implemented in `serving/web` as a React
application with a landing page and a dashboard.

```bash
cd serving/web
npm install
npm run dev
```

- `/` landing page
- `/dashboard` empty state (default)
- `/dashboard?demo=1` dashboard with labeled sample data

The frontend is local-only for now: it is not connected to the FastAPI API in
local development, and the Streamlit dashboard is still present. All sample
values are demonstration data, not research results.

## Implementation

Synapse notebooks contain the transformations directly. Training runs as an
Azure ML command job. ADF is no longer used; the daily ingest schedule lives in
the Synapse trigger and the weekly retrain schedule lives in Azure ML.

## Current status

- Synapse notebooks, pipeline, and trigger are deployable from `synapse/`.
- `05_publish_serving` is step 5 of the daily pipeline.
- Serving blobs: `gold/serving/serving_state.json` and
  `gold/serving/model_metrics.json`.
- Trigger `tr_daily_1300_wib` runs daily at 13:00 Jakarta, and the Azure ML
  schedule `weekly_retrain_tuesday_1400_wib` retrains every Tuesday at 17:10
  Jakarta, 7-11 December 2026.
- Container Apps API and dashboard run with `minReplicas: 0`.
- Infrastructure is managed manually in Azure; there is no Bicep in this
  repository.
- CI/CD covers tests, container images, serving, and Synapse artifacts.

## Deploy artifacts

```bash
python scripts/deploy_synapse.py
python scripts/deploy_ml_schedule.py
./scripts/build_training.sh v1
az ml environment create --file azureml/environment.yml \
  --resource-group rg-hidrologi-v0 --workspace-name mlw-hidrologi-v0
```

Serving is deployed by GitHub Actions on push to `main`.

## Run

See `docs/azure/runbook.md`.
