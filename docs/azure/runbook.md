# Runbook Azure

Jangan jalankan pipeline sebelum sample dan budget disetujui.

## Deploy artefak

```bash
python scripts/deploy_synapse.py
./scripts/build_training.sh v1
az ml environment create --file azureml/environment.yml \
  --resource-group rg-hidrologi-v0 --workspace-name mlw-hidrologi-v0
```

`deploy_synapse.py` mengunggah `01_ingest` sampai `06_retrain`, pipeline
harian dan retrain, lalu men-start `tr_daily_1300_wib` dan
`tr_weekly_tuesday_1400_wib`. Trigger lama `tr_daily_0600_wib` dan
`tr_weekly_monday_0700_wib` dihapus otomatis bila masih ada.

## Gate 0 - preflight

```bash
az synapse trigger show --workspace-name syn-hidrologi-v0 \
  --name tr_daily_1300_wib --query "properties.runtimeState" -o tsv

az synapse trigger show --workspace-name syn-hidrologi-v0 \
  --name tr_weekly_tuesday_1400_wib --query "properties.runtimeState" -o tsv

az synapse spark pool show --workspace-name syn-hidrologi-v0 \
  --resource-group rg-hidrologi-v0 --name sparksmall -o json

az ml compute show -g rg-hidrologi-v0 -w mlw-hidrologi-v0 \
  -n cpu-cluster --query "{min:min_instances,max:max_instances}" -o json
```

Trigger boleh `Started` hanya selama jendela demo. Compute harus `0/2`.

## Gate 1 - sample Synapse

```bash
az synapse pipeline create-run \
  --workspace-name syn-hidrologi-v0 \
  --name pl_daily_hidrologi_syn \
  --parameters '{"window_start":"2015-10-01","window_end":"2015-10-07","predict_days":"7"}'
```

`04_predict` bisa skip kalau model belum ada. Bronze, silver, dan gold tetap
terbentuk. `05_publish_serving` tetap menulis serving state dan model metrics.

## Gate 2 - training

```bash
az ml job create --file azureml/train_job.yml \
  --resource-group rg-hidrologi-v0 \
  --workspace-name mlw-hidrologi-v0
```

Training membutuhkan gold yang cukup. Sample 7 hari tidak cukup untuk
`TRAIN_MIN_ROWS=5000`. Lakukan backfill dulu atau turunkan batas hanya untuk
smoke test.

## Gate 3 - prediction

Jalankan Synapse pipeline dengan window yang sama setelah model ada.
`04_predict` akan memuat champion dari `gold/models/<model>/`.

## Gate 4 - backfill

Satu run penuh atau per tahun, bukan per bulan.

```bash
az synapse pipeline create-run \
  --workspace-name syn-hidrologi-v0 \
  --name pl_daily_hidrologi_syn \
  --parameters '{"window_start":"2015-10-01","window_end":"2026-11-23","predict_days":"7"}'
```

## Gate 5 - publish check

```bash
az storage fs file list -f gold --account-name sthidrogkiq7v7oc3lns \
  --auth-mode login --path serving -o table

curl -fsS "https://ca-api-hidrologi.thankfulrock-98208269.eastasia.azurecontainerapps.io/health"
curl -fsS "https://ca-api-hidrologi.thankfulrock-98208269.eastasia.azurecontainerapps.io/dashboard?station_id=11525670&horizon=6&hours=720"
```

Pastikan `serving_state.json` dan `model_metrics.json` ada. Respons `/dashboard`
harus punya `metrics` yang tidak null.

## Gate 6 - trigger

```bash
az synapse trigger start --workspace-name syn-hidrologi-v0 \
  --name tr_daily_1300_wib

az synapse trigger start --workspace-name syn-hidrologi-v0 \
  --name tr_weekly_tuesday_1400_wib
```

Stop darurat:

```bash
az synapse trigger stop --workspace-name syn-hidrologi-v0 \
  --name tr_daily_1300_wib

az synapse trigger stop --workspace-name syn-hidrologi-v0 \
  --name tr_weekly_tuesday_1400_wib
```

Ingest berjalan harian pukul 13.00 WIB. Retrain berjalan setiap Selasa pukul
14.00 WIB, satu jam setelah ingest, agar memakai gold hari itu.

Container Apps sudah `minReplicas: 0`. Tidak perlu stop manual.

## Biaya

| Gate | Perkiraan |
|---|---|
| Idle | $6 sampai $7,5/bulan |
| Sample | $1 sampai $1,5 |
| Training | $0,2 sampai $0,5 |
| Prediction | $0,6 sampai $0,8 |
| Backfill satu run | $3 sampai $5 |
| Backfill tahunan, 11 run | $9 sampai $11 |
| Backfill bulanan | $85 sampai $100, tidak disarankan |

## CI/CD

| Job | Isi |
|---|---|
| `test` | Lint, pytest, frontend build |
| `build-images` | Build dan push image api, web, training |
| `deploy-serving` | Update Container Apps dan smoke test |
| `deploy-synapse` | Upload notebook, pipeline, dan trigger |

Infrastruktur tidak dikelola CI/CD. Perubahan resource dilakukan manual di
Azure.
