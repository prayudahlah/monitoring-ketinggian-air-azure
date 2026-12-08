# System flow - Azure hydrology

Dokumen ini menjelaskan alur end-to-end, dari sumber data sampai serving.
Artefak Synapse, Azure ML, dan serving dapat di-deploy dari repo ini.

## Diagram

```mermaid
flowchart LR
    USGS[USGS NWIS] --> TRG
    OM[Open-Meteo] --> TRG
    TRG[Synapse trigger<br/>tr_daily_1300_wib] --> SYN[Synapse pipeline<br/>pl_daily_hidrologi_syn]
    SYN --> I[01_ingest]
    I --> BZ[(Bronze<br/>ADLS)]
    BZ --> S[02_silver]
    S --> SV[(Silver Delta)]
    SV --> G[03_gold]
    G --> GO[(Gold Delta)]
    GO --> ML[Azure ML training]
    MS[Azure ML schedule<br/>weekly retrain] --> ML
    ML --> MLF[Managed MLflow]
    MLF --> P[04_predict]
    P --> PD[(Predictions Delta)]
    PD --> PUB[05_publish_serving]
    PUB --> ST[(serving_state.json)]
    PUB --> MT[(model_metrics.json)]
    ST --> CA[Container Apps<br/>API + dashboard]
    MT --> CA
    KV[Key Vault] -. secret .-> CA
    ACR[ACR] -. image .-> CA
    ACR -. image .-> ML
    LOG[Log Analytics] -. log .-> SYN
    LOG -. log .-> CA
```

## Tahap

| Tahap | Input | Proses | Output | Compute | Cara cek |
|---|---|---|---|---|---|
| Sumber | USGS dan Open-Meteo | HTTP request | JSON mentah | Synapse driver | `01_ingest` |
| Bronze | JSON sumber | Tulis per `ingest_date` | `abfss://bronze@...` | Synapse Spark | Container `bronze` |
| Silver | Bronze JSON | Schema, dedup, DQ, quarantine | Delta `silver/delta/...` | Synapse Spark | Container `silver` |
| Gold | Silver Delta | Hourly, fitur, target | Delta `gold/delta/...` | Synapse Spark | Container `gold` |
| Training | Gold features | 9 model LightGBM | Model di MLflow | Azure ML DS3_v2 | ML Studio |
| Prediction | Gold features + model | Prediksi per horizon | Delta `gold/delta/predictions` | Synapse Spark | Container `gold` |
| Publish | Gold dan predictions | Bentuk JSON serving | `serving_state.json`, `model_metrics.json` | Synapse Spark | Container `gold` |
| Serving | Dua JSON serving | API dan dashboard | HTTP | Container Apps | URL |

## Storage

```text
bronze/
  usgs/continuous/parameter_code=00065/station_id=<site>/ingest_date=YYYY-MM-DD/
  usgs/continuous/parameter_code=00060/station_id=<site>/ingest_date=YYYY-MM-DD/
  usgs/daily/parameter_code=00060/station_id=<site>/ingest_date=YYYY-MM-DD/
  open-meteo/station_id=<site>/ingest_date=YYYY-MM-DD/

silver/
  delta/usgs/continuous/parameter_code=00065/
  delta/usgs/continuous/parameter_code=00060/
  delta/usgs/daily/parameter_code=00060/
  delta/open-meteo/
  _dq/
  _quarantine/

gold/
  delta/station_hourly/
  delta/features/
  delta/dataset_versions/
  delta/predictions/
  models/
  serving/
    serving_state.json
    model_metrics.json
  _dq/
```

Delta silver dipartisi `station_id` dan `ingest_month`. Delta gold dipartisi
`station_id` dan `date_utc`.

## Notebook

| Notebook | Fungsi | Output |
|---|---|---|
| `01_ingest` | Ambil USGS dan Open-Meteo | Bronze JSON |
| `02_silver` | Bersihkan, DQ, quarantine | Silver Delta |
| `03_gold` | Hourly, 48 fitur, target h+1/6/24 | Gold Delta |
| `04_predict` | Load champion MLflow, prediksi | Predictions Delta |
| `05_publish_serving` | Bentuk JSON API dan metrik selection | `serving_state.json`, `model_metrics.json` |

Parameter cell di notebook adalah default. Saat dipanggil pipeline, parameter
dari pipeline menimpa default. Code cell tidak meng-assign ulang default.

## Orkestrasi

```text
Synapse trigger tr_daily_1300_wib
  -> Synapse pipeline pl_daily_hidrologi_syn
       ingest_bronze
       transform_silver
       build_gold
       predict
       publish_serving

Azure ML schedule weekly_retrain_tuesday_1400_wib
  -> Azure ML pipeline hydrology-lightgbm-weekly-retrain
       retrain (command job)
```

- Trigger ingest berjalan harian pukul 13:00 Jakarta.
- Schedule retrain berjalan setiap Selasa pukul 17:10 Jakarta, empat jam setelah
  ingest agar memakai gold hari itu.
- Retry dan timeout ada di setiap activity.
- `publish_serving` hanya berjalan kalau `predict` sukses.

## Training

- Azure ML command job, dibungkus pipeline satu langkah untuk schedule.
- Schedule `weekly_retrain_tuesday_1400_wib` dibuat dari
  `azureml/schedule_retrain.yml`; pipeline-nya `azureml/pipeline_retrain.yml`.
- Environment `hydrology-training:v1`.
- Image `acrhidrogkiq7v7oc3lns.azurecr.io/training:v1`.
- Input gold lewat datastore `adls_gold`.
- 9 model: 3 stasiun x 3 horizon.
- Metrik: MAE, RMSE, bias, NSE, KGE, POD, FAR, CSI.
- Model registry: `hydrology-<site>-h<horizon>`.
- Champion disimpan di `gold/models/<model>/`; versi lama di `_archive/`.

## Serving

- API `ca-api-hidrologi`, min 0, max 2.
- Dashboard `ca-dash-hidrologi`, min 0, max 1.
- ACR pull memakai user-assigned identity `id-hidrologi-acr`.
- API membaca `gold/serving/serving_state.json` dan
  `gold/serving/model_metrics.json`.

| Endpoint | Membaca |
|---|---|
| `/health` | `serving_state.json` |
| `/stations` | `serving_state.json` |
| `/dashboard` | `serving_state.json` + `model_metrics.json` |
| `/predict` | `serving_state.json` + `model_metrics.json` lewat `/dashboard` |

`model_metrics.json` berasal dari `selection_metrics` metadata champion.
