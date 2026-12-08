# Bab 4 - Hasil dan Pembahasan (bahan)

Dokumen ini disusun mengikuti empat pertanyaan penelitian. Setiap bagian berisi
jawaban ringkas, bukti angka, artefak yang bisa diperiksa, dan daftar screenshot
yang perlu diambil.

| Bagian | Pertanyaan |
|---|---|
| 4.1 | Integrasi data USGS dan Open-Meteo melalui pipeline di ADLS Gen2 |
| 4.2 | Performa model machine learning dan MLOps |
| 4.3 | Penyajian hasil dengan API inference dan dashboard analitik |
| 4.4 | Penerapan CI/CD, RBAC, dan monitoring biaya |

Versi kode yang dilaporkan: tag `v1.0-mvp`, commit `30ab85a`.

## 4.1 Integrasi Data (RQ1)

### Jawaban ringkas

Data USGS dan Open-Meteo diintegrasikan melalui pipeline tiga lapis di Azure Data
Lake Storage Gen2: Bronze menyimpan respons mentah, Silver membersihkan dan
menyeragamkan waktu, Gold membentuk fitur dan target per jam. Pipeline berjalan
di Synapse Spark dan menulis Delta Lake dengan overwrite per window, sehingga
pengulangan tidak menggandakan data.

### Sumber data

| Sumber | Parameter | Cakupan sumber | Peran |
|---|---|---|---|
| USGS NWIS 11525670 | 00065 stage, 00060 discharge | stage 2007-10, debit 2004-10 | target dan fitur |
| USGS NWIS 11150500 | 00065, 00060 | stage 2007-10, debit 1988-10 | target dan fitur |
| USGS NWIS 11454000 | 00065, 00060 | stage 2007-10, debit 1987-10 | target dan fitur |
| Open-Meteo Archive | hujan, suhu, RH, ET0, soil moisture, angin, radiasi | 1940-01-01 | fitur meteorologi |

Cakupan bersama ketiga stasiun untuk stage dan debit adalah 2007-10-01 sampai
2026-11-30, sekitar 19 tahun. Eksperimen v1 memakai potongan historis 2015.

### Lingkup eksperimen v1

| Item | Nilai |
|---|---|
| Window fitur | 2015-07-03 sampai 2015-10-31 |
| Stasiun | 3 |
| Granularitas | per jam |
| Baris fitur Gold | 9.216 |
| Baris trainable | 8.497 |
| Dataset version | `g1-a2062812` |
| Fitur | 48 |
| Target | `y_h1`, `y_h6`, `y_h24` |

### Volume penyimpanan

| Layer | File | Ukuran |
|---|---:|---:|
| Bronze | 3.091 | 39,6 MB |
| Silver | 549 | 5,8 MB |
| Gold | 2.146 | 29,6 MB |

Storage bukan bottleneck. Total ketiga layer sekitar 75 MB.

### Kualitas data dan idempotensi

- DQ mencatat jumlah baris, timestamp null, nilai null, nilai negatif, dan rasio
  karantina per tabel.
- Gate DQ berjalan sebelum penulisan tabel authoritative. Uji paksa dengan
  `min_trainable_ratio=1.1` gagal di gate dan Delta log Gold tidak bertambah,
  membuktikan tidak ada penulisan saat gate gagal.
- Uji idempotensi pipeline: run A1 dan A2 masing-masing 216 baris, run B
  menambah 216, total 432 tanpa duplikat. Silver tetap 4.295 baris pada uji
  tersebut.
- Backfill 120 hari menghasilkan Silver sekitar 10.500 baris dan Gold 9.216
  baris, tanpa duplikat.

### Artefak dan screenshot

| Yang diambil | Lokasi |
|---|---|
| Container `bronze`, `silver`, `gold` | Storage account `sthidrogkiq7v7oc3lns` |
| Delta table Gold | `gold/delta/features` |
| DQ report | `gold/_dq/table=features/...` |
| Notebook pipeline | `01_ingest`, `02_silver`, `03_gold` |
| Riwayat run | Synapse Monitor, pipeline `pl_backfill_120` |

### Keterbatasan

- Window eksperimen pendek dan hanya mencakup satu musim.
- Silver mengganti data per bulan, bukan per tanggal. Uji window pendek harus
  memakai jalur terisolasi.
- Data 2015 dipilih untuk eksperimen, bukan data terbaru.

## 4.2 Performa Model dan MLOps (RQ2)

### Jawaban ringkas

Sembilan model LightGBM, satu per stasiun dan horizon, dilatih dari 48 fitur.
Champion dipilih pada selection window, dievaluasi sekali pada final test, dan
didaftarkan di MLflow registry dengan stage `Production`. Performa terbaik ada
di H+1, sementara H+24 lemah pada satu stasiun.

### Protokol evaluasi

| Window | Tanggal | Hari | Peran |
|---|---|---:|---|
| Train | 2015-07-10..2015-09-25 | 78 | melatih |
| Selection | 2015-09-26..2015-10-10 | 15 | memilih champion |
| Final test | 2015-10-11..2015-10-28 | 18 | evaluasi sekali |

Final test tidak dipakai memilih model. Champion dibekukan sebelum final test.

### Hasil selection dan final test

| Slot | MAE selection | NSE selection | MAE final | NSE final | KGE final |
|---|---:|---:|---:|---:|---:|
| 11525670 H+1 | 0,0047 | 0,960 | 0,0049 | 0,905 | 0,948 |
| 11525670 H+6 | 0,0109 | 0,783 | 0,0124 | 0,674 | 0,853 |
| 11525670 H+24 | 0,0129 | 0,694 | 0,0106 | 0,708 | 0,881 |
| 11150500 H+1 | 0,0057 | 0,969 | 0,0084 | 0,735 | 0,866 |
| 11150500 H+6 | 0,0089 | 0,931 | 0,0122 | 0,482 | 0,688 |
| 11150500 H+24 | 0,0216 | 0,752 | 0,0155 | 0,162 | 0,713 |
| 11454000 H+1 | 0,0041 | 0,986 | 0,0055 | 0,999 | 0,997 |
| 11454000 H+6 | 0,0230 | 0,799 | 0,0288 | 0,961 | 0,972 |
| 11454000 H+24 | 0,0783 | 0,019 | 0,1145 | 0,689 | 0,829 |

MAE dalam feet.

### Pembahasan

- H+1 paling stabil, NSE final 0,735 sampai 0,999.
- H+6 melemah di 11525670 dan 11150500, tetapi sangat kuat di 11454000.
- H+24 titik terlemah. 11150500 H+24 hanya NSE 0,162. 11454000 H+24 punya NSE
  0,689 tetapi MAE 0,1145 ft, tertinggi di antara semua slot.
- Arah selection dan final test tidak selalu sama. 11454000 H+24 naik dari 0,019
  ke 0,689, sedangkan 11150500 H+6 turun dari 0,931 ke 0,482. Ini menunjukkan
  window pendek rentan terhadap satu peristiwa hidrologi.

### MLOps

| Komponen | Bukti |
|---|---|
| Tracking | MLflow run `wheat_brush_hdd6w6wy5z`, 216 metrik |
| Registry | 9 model, versi v6/v7, stage `Production` |
| Gate | Kandidat dibandingkan champion pada selection window |
| Artefak | `gold/models/<slot>/metadata.json` dengan versi, fingerprint, metrik |
| Arsip | `gold/models/_archive` menyimpan model sebelumnya |
| Rollback | `promote.py --previous` dengan validasi dan arsip |
| Final test | Marker `gold/models/_final_test/v1_b3867c26321cc532.json` |
| Baseline | Persistence dicatat di MLflow untuk setiap slot |

Final test dijalankan job `nifty_camel_7qmf7xdxqy`. Job berstatus Failed setelah
evaluasi karena `summary.json` ditulis dua kali. Seluruh 54 metrik dan marker
sudah lengkap sebelum kegagalan, jadi hasil valid dan tidak diulang.

Sembilan champion adalah baseline bootstrap: metadata lama belum punya
`registry_version`, sehingga tidak ada perbandingan dengan champion sebelumnya.
Ini bukan bukti peningkatan.

### Artefak dan screenshot

| Yang diambil | Lokasi |
|---|---|
| Run MLflow | Experiments > `hydrology-training` > `wheat_brush_hdd6w6wy5z` |
| Model registry | Models > `hydrology-*` > versi dan stage |
| Metadata champion | `gold/models/hydrology-11525670-h6/metadata.json` |
| Marker final test | `gold/models/_final_test/v1_b3867c26321cc532.json` |
| Tabel hasil | `docs/azure/evaluation-v1.md` |

### Keterbatasan

- Data pendek, satu musim, tiga stasiun.
- Tidak ada benchmark model lain. Baseline yang tersedia adalah persistence.
- 11150500 H+24 dan 11454000 H+24 memiliki variansi besar.

## 4.3 API Inference dan Dashboard (RQ3)

### Jawaban ringkas

Hasil model disajikan melalui API FastAPI di Container Apps dan dashboard React.
API membaca artefak serving JSON, dashboard menampilkan observasi, prediksi,
metrik selection, dan identitas model per horizon.

### API

| Endpoint | Fungsi |
|---|---|
| `/health` | status layanan |
| `/stations` | daftar stasiun dan horizon |
| `/dashboard` | observasi, prediksi, metrik, metadata model |
| `/predict` | prediksi langsung dari model terdaftar |

Parameter `/dashboard`: `station_id`, `horizon` (1, 6, 24), `hours`
(24, 72, 168, 720). Contoh respons memuat `model.version` seperti
`v6 - Production` dan metrik selection dengan provenance run.

Jumlah titik yang diuji:

| Range | Titik |
|---|---:|
| 24 jam | 25 |
| 72 jam | 73 |
| 7 hari | 169 |
| 30 hari | 721 |

### Dashboard

- Preset rentang 24J, 72J, 7H, 30H.
- Judul hidrograf memakai rentang tanggal aktual, bukan label statis.
- Kartu metrik berlabel `Selection`, sesuai window pemilihan champion.
- Kartu model menampilkan nama, versi, stage, jumlah fitur, dan tanggal latih.
- Layout diuji desktop dan mobile.

### Artefak dan screenshot

| Yang diambil | Lokasi |
|---|---|
| API docs | `https://ca-api-hidrologi.../docs` |
| Respons JSON | `/dashboard?station_id=11525670&horizon=6&hours=720` |
| Dashboard desktop | range 30H, metrik `Selection`, model `v6 - Production` |
| Dashboard mobile | lebar 390 px |
| Serving JSON | `gold/serving/serving_state.json` dan `model_metrics.json` |

### Keterbatasan

- Belum ada autentikasi pengguna.
- CORS masih `*`.
- API menyajikan angka selection, bukan final test. Final test hanya untuk laporan.
- Cache serving 60 detik.

## 4.4 CI/CD, RBAC, dan Monitoring Biaya (RQ4)

### CI/CD

Workflow `azure-ci` di GitHub Actions:

| Job | Isi |
|---|---|
| `test` | ruff, compileall, pytest 44 test, build frontend |
| `images` | buildx image API, web, training, tag commit SHA |
| `serving` | update Container Apps, smoke test API dan dashboard |

Deploy memakai OIDC tanpa secret Azure. Kendala yang ditemukan: federated
credential lama tidak cocok dengan subject immutable GitHub, lalu diperbaiki
dengan menambah FIC baru. Deploy juga pernah gagal karena bug CLI
`containerapp ingress update`, lalu langkah itu dihapus.

| Bukti | Nilai |
|---|---|
| Deploy sukses terakhir | `46511384432` |
| Image API dan web | tag `30ab85a` |
| Health API | 200 |
| Dashboard | 200 |

### RBAC

| Identitas | Peran | Lingkup |
|---|---|---|
| `id-hidrologi-acr` | AcrPull | ACR |
| `id-hidrologi-acr` | Storage Blob Data Contributor | ADLS |
| `id-hidrologi-acr` | Key Vault Secrets User | Key Vault |
| `id-hidrologi-acr` | AzureML Data Scientist | ML workspace |
| Workspace identity | Storage Blob Data Contributor | ADLS |
| AML compute identity | Storage Blob Data Contributor | ADLS |
| OIDC app `gh-hidrologi-v0` | federated credential ke repo | GitHub Actions |

Tidak ada kredensial storage di kode. Container Apps memakai user-assigned
identity dan `AZURE_CLIENT_ID`.

### Monitoring biaya

| Item | Nilai |
|---|---|
| Budget | $40 per bulan |
| Notifikasi | email pada 50%, 80%, 100% actual |
| Forecast alert | belum ada |
| Action group | `ag-hidrologi-v0` (email) |
| Alert lain | `alert-adf-pipeline-failed` |
| Aktual November 2026 | $10,09 |
| Synapse | $7,96 |
| ACR | $1,14 |
| VM | $0,51 |
| Storage | $0,22 |
| Load Balancer | $0,11 |
| App Service | $0,08 |
| Container Apps | $0,04 |
| VNet | $0,02 |
| Layanan lain | sekitar $0,00 |

Synapse memakai 49,8 vCore-hour dengan tarif efektif $0,1587 per vCore-hour,
atau sekitar $1,91 per jam untuk pool 3 node Small. Synapse menyumbang sekitar
79 persen biaya.

Kontrol biaya: Spark auto-pause 15 menit, Container Apps min replica 0, trigger
Synapse dan schedule Azure ML berhenti otomatis 11 Desember, compute ML min 0.

Keterbatasan monitoring: budget API bisa tertinggal dari Cost Management
($4,26 versus $10,09 pada periode yang sama), belum ada notifikasi forecast,
belum ada biaya per run di dashboard, dan saldo kredit student dicek manual.

### Artefak dan screenshot

| Yang diambil | Lokasi |
|---|---|
| Actions run | GitHub Actions `azure-ci` |
| Federated credential | Entra ID app `gh-hidrologi-v0` |
| Role assignment | IAM resource group dan storage |
| Budget dan biaya | Cost Management `rg-hidrologi-v0` |

### Keterbatasan

- ACR admin masih aktif.
- Belum ada private endpoint.
- Pipeline harian dijalankan lewat trigger Synapse, bukan ADF.
- Belum ada alert freshness, DQ, atau error rate API.
- Benchmark pipeline formal belum dilakukan.

## 4.5 Ringkasan Jawaban

1. **Integrasi data.** USGS dan Open-Meteo masuk melalui Bronze, dibersihkan di
   Silver, dan dibentuk menjadi 48 fitur per jam di Gold. Untuk window
   eksperimen, Gold berisi 9.216 baris dengan 8.497 trainable, dan pipeline
   terbukti idempoten.
2. **Model dan MLOps.** Sembilan model LightGBM dipilih pada selection window
   dan dievaluasi sekali pada final test. H+1 kuat (NSE 0,735 sampai 0,999),
   H+24 lemah pada 11150500 (NSE 0,162). Registry, gate, arsip, dan rollback
   tersedia; champion saat ini adalah baseline bootstrap.
3. **Penyajian.** API dan dashboard menyajikan observasi, prediksi, metrik, dan
   identitas model per horizon, dengan range 24J sampai 30H dan respons 200.
4. **Operasional.** CI/CD berjalan dengan GitHub Actions dan OIDC, RBAC memakai
   managed identity tanpa kredensial di kode, dan biaya November $10,09 dari
   budget $40.

## Lampiran: perintah verifikasi

```bash
# API
curl https://ca-api-hidrologi.thankfulrock-98208269.eastasia.azurecontainerapps.io/health
curl "https://ca-api-hidrologi.thankfulrock-98208269.eastasia.azurecontainerapps.io/dashboard?station_id=11525670&horizon=6&hours=720"

# Tests
pytest -q azureml/tests

# Bukti evaluasi
sed -n '1,120p' docs/azure/evaluation-v1.md
sed -n '1,120p' docs/azure/mlops-run-log.md
```
