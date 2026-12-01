# Audit Kapasitas dan Biaya Backfill

Audit read-only untuk memperluas dataset historis tanpa mengubah eksperimen v1.
Tidak ada Spark job, notebook, atau backfill yang dijalankan untuk dokumen ini.

Status: audit selesai, pilot belum disetujui.

## 1. Ringkasan keputusan

| Item | Nilai |
|---|---|
| Skenario utama | 10 tahun, window 2016-12-01..2026-11-30 |
| Pembanding | 1 tahun dan 19 tahun |
| Estimasi biaya Synapse 10 tahun | $13-19 |
| Storage 10 tahun | sekitar 2,1 GB |
| Batas pilot | $2 |
| Pilot yang diusulkan | 6 bulan, sekitar $0,70 |
| Keputusan | audit disetujui, pilot menunggu persetujuan |

Alasan memilih window 10 tahun terbaru: relevan untuk prediksi ke depan dan
tidak beririsan dengan final test v1 (2015-10-11..2015-10-28).

## 2. Ketersediaan data

| Sumber | Seri | Awal | Akhir |
|---|---|---|---|
| USGS 11525670 | stage 00065 | 2007-10-01 | 2026-11-30 |
| USGS 11525670 | discharge 00060 | 2004-10-01 | 2026-11-30 |
| USGS 11150500 | stage 00065 | 2007-10-01 | 2026-11-30 |
| USGS 11150500 | discharge 00060 | 1988-10-01 | 2026-11-30 |
| USGS 11454000 | stage 00065 | 2007-10-01 | 2026-11-30 |
| USGS 11454000 | discharge 00060 | 1987-10-01 | 2026-11-30 |
| Open-Meteo Archive | meteorologi | 1940-01-01 | 2026-11-30 |

Window bersama semua seri: 2007-10-01 sampai 2026-11-30, sekitar 19 tahun.

Rentang tanggal dari API belum menjamin kelengkapan. Audit lanjutan perlu
menghitung persentase timestamp hilang per periode sebelum pilot.

## 3. Pilihan window

| Opsi | Rentang | Catatan |
|---|---|---|
| 1 tahun | 2025-12-01..2026-11-30 | pembanding kecil |
| 10 tahun B | 2016-12-01..2026-11-30 | skenario utama, tidak menyentuh v1 |
| 10 tahun A | 2007-10-01..2017-09-30 | pembanding, memuat periode v1 2015 |
| 19 tahun | 2007-10-01..2026-11-30 | batas maksimum data bersama |

## 4. Kapasitas storage

Baseline 128 hari:

| Layer | Ukuran | File | Ukuran per hari | File per hari |
|---|---:|---:|---:|---:|
| Bronze | 39,6 MB | 3.091 | 0,31 MB | 24,1 |
| Silver | 5,8 MB | 549 | 0,05 MB | 4,3 |
| Gold | 29,6 MB | 2.146 | 0,23 MB | 16,8 |

Proyeksi:

| Skenario | Ukuran | File |
|---|---:|---:|
| 1 tahun | 214 MB | 16,5 ribu |
| 10 tahun | 2,1 GB | 165 ribu |
| 19 tahun | 4,1 GB | 313 ribu |

Biaya storage pada tarif LRS sekitar $0,02 per GB per bulan: di bawah $0,10
per bulan untuk 10 tahun. Storage bukan bottleneck.

Risiko sebenarnya adalah jumlah file kecil. 165 ribu file Delta dapat
memperlambat listing dan kompaksi. Rencana perlu memasukkan `OPTIMIZE` atau
penulisan ulang partisi setelah backfill.

## 5. Kapasitas pipeline

Konfigurasi aktual:

| Item | Nilai |
|---|---|
| Spark pool | Small, 3 node, autoscale mati |
| vCore per node | 4 |
| Total vCore | 12 |
| Auto-pause | 15 menit |
| Spark | 3.5 |

Durasi run aktual:

| Run | Durasi |
|---|---:|
| Backfill 30 hari | 4 menit 09 detik |
| Backfill 120 hari | 12 menit 27 detik |
| Prediksi | 5 menit 35 detik |
| Export serving | 2 menit 26 detik |
| Gate test Gold | 5 menit 52 detik |

Model empiris dari dua titik backfill: sekitar 1,4 menit startup tetap plus
0,092 menit per hari data.

## 6. Biaya

### Rate aktual

| Item | Nilai |
|---|---|
| Meter Synapse vCore November | $7,90 |
| Kuantitas | 49,8 vCore-hour |
| Tarif efektif | $0,1587 per vCore-hour |
| Biaya wall-clock pool | $1,907 per jam |

Rate ini berasal dari Cost Management, bukan asumsi retail.

### Biaya November

| Layanan | Biaya |
|---|---:|
| Synapse | $7,96 |
| ACR | $1,14 |
| VM | $0,51 |
| Storage | $0,22 |
| Load Balancer | $0,11 |
| App Service | $0,08 |
| Container Apps | $0,04 |
| VNet | $0,02 |
| Lainnya | sekitar $0,00 |
| **Total** | **$10,09** |

### Biaya marginal backfill

Hanya Synapse, memakai model startup plus per hari:

| Skenario | Waktu | Biaya dasar | Rentang dengan overhead 20-50% |
|---|---:|---:|---:|
| 30 hari | 4,2 menit | $0,16 | $0,16-0,24 |
| 120 hari | 12,4 menit | $0,47 | $0,47-0,71 |
| 6 bulan | 18,3 menit | $0,70 | $0,70-1,05 |
| 1 tahun | 35 menit | $1,34 | $1,34-2,01 |
| 10 tahun | 5,6 jam | $12,90 | $13-19 |
| 19 tahun | 10,7 jam | $24,40 | $24-37 |

Overhead mencakup pertumbuhan file, shuffle, dan penulisan Delta. Angka ini
belum terbukti dan harus divalidasi pilot.

Biaya idle terpisah: storage, ACR, Log Analytics, dan layanan lain di luar
Synapse. Pada November, komponen non-Synapse sekitar $2,13.

## 7. Isolasi dari v1

| Layer | Aturan |
|---|---|
| Bronze | Prefix baru `experiments/v2/bronze`; jangan force refresh path v1 |
| Silver | Prefix baru `experiments/v2/silver`; replaceWhere per bulan tidak boleh menyentuh v1 |
| Gold | Prefix baru `experiments/v2/gold` |
| Serving | Tetap `gold/serving` v1 |
| Registry | Model name dan experiment baru, misalnya `hydrology-v2-*` |
| Protokol | Manifest versi baru, bukan mengubah v1 |

Tanpa isolasi Silver, reproduksi Gold v1 dapat berubah karena penulisan ulang
bulan yang sama.

## 8. Rekomendasi pilot

| Item | Nilai |
|---|---|
| Rentang | 2026-06-01..2026-11-30 (6 bulan) |
| Layer | Prefix `experiments/v2` |
| Biaya perkiraan | $0,70 |
| Batas maksimum | $2 |
| Yang diukur | runtime, vCore-hour, jumlah file, DQ, kelengkapan |
| Yang tidak dijalankan | training, final test, serving v2 |

Setelah pilot, bandingkan biaya aktual dengan model. Jika selisih di bawah 30
persen, ekstrapolasi 10 tahun dapat diterima. Jika di atas, model harus
diperbaiki sebelum backfill penuh.

## 9. Kriteria lanjut atau berhenti

| Aspek | Lanjut | Tahan |
|---|---|---|
| Kelengkapan | lebih dari 95 persen timestamp | banyak periode kosong |
| DQ | rasio karantina di bawah 5 persen | gate sering gagal |
| Runtime | sesuai model plus minus 30 persen | jauh lebih lambat |
| Biaya | 10 tahun di bawah $25 | di atas $40 |
| File | kompaksi terkendali | ledakan file kecil |
| Isolasi | v1 tidak berubah | ada risiko overwrite |

Jika salah satu kategori "tahan" muncul, backfill 10 tahun tidak dilanjutkan
tanpa perbaikan.

## 10. Hasil pilot 6 bulan

Pilot dijalankan dengan prefix `v2` dan window 2026-06-01..2026-11-30.

| Item | Nilai |
|---|---|
| Run | `2392673d-d11f-4cc2-ae1e-2d620ff7f916` |
| Pipeline | `pl_pilot_v2` |
| Durasi | 17 menit |
| Gold rows | 13.176 |
| Gold trainable | 12.596 |
| Dataset version | `g1-7be2373b` |
| Bronze | 4.417 file, 58,1 MB |
| Silver | 224 file, 2,3 MB |
| Gold | 2.225 file, 23,5 MB |
| Biaya run sukses | sekitar $0,54 |
| Biaya termasuk dua percobaan gagal | sekitar $0,98 |

Perbandingan dengan model audit: estimasi 18,3 menit, aktual 17 menit. Selisih
di bawah 10 persen, jadi model startup plus per hari dapat diterima.

Dua percobaan gagal: yang pertama karena `end_date` Open-Meteo 2026-12-01 di
luar rentang yang diizinkan, yang kedua karena perubahan parameter pipeline
belum tersebar. Keduanya tidak menulis ke v1.

### Integritas v1

| Layer | Sebelum | Sesudah |
|---|---|---|
| Gold `features` Delta version | 4 | 4 |
| Gold `station_hourly` Delta version | 4 | 4 |
| Bronze file v1 | 3.091 | 3.091 data, plus satu entri direktori `v2` |
| Silver file v1 | 549 | 549 data, plus satu entri direktori `v2` |
| Gold file v1 | 2.146 | 2.146 data, plus satu entri direktori `v2` |

Tidak ada data v1 yang berubah. Entri tambahan hanya marker direktori `v2`.

### Ekstrapolasi

Dengan model yang sama, 10 tahun memerlukan sekitar 5,6 jam dan biaya
$10-11 sebelum overhead. Rentang audit $13-19 tetap dipakai sebagai batas
konservatif.

## 11. Hasil backfill 8 tahun

| Item | Nilai |
|---|---|
| Run | `dac8b025-8ab7-433d-9492-256ee35acda5` |
| Window | 2018-12-01..2026-11-30 |
| Durasi | 105 menit |
| Gold rows | 210.384 |
| Gold trainable | 205.298 |
| Dataset version | `g1-a3a0f6fb` |
| Bronze v2 | 35.067 file, 918,5 MB |
| Silver v2 | 1.262 file, 41,5 MB |
| Gold v2 | 18.645 file, 401,4 MB |
| Biaya run | sekitar $3,34 |
| Total termasuk tiga kegagalan | sekitar $5,76 |

Run jauh lebih cepat dari estimasi 4,5 jam karena penulisan Bronze dan meteo
dikelompokkan, bukan lagi memindai seluruh data per hari.

Tiga kegagalan sebelumnya:

1. USGS menolak rentang lebih dari 1.100 hari.
2. Open-Meteo mengembalikan 500 untuk request 8 tahun dengan 12 variabel.
3. Open-Meteo mengembalikan respons non-JSON yang tidak ditangkap retry.

Perbaikannya: fetch USGS per 1.100 hari, fetch meteo per tahun kalender,
penulisan dikelompokkan per hari, dan retry menangkap error parsing.

v1 tetap utuh: Gold `features` dan `station_hourly` berada di Delta version 4.

## Lampiran query read-only

```bash
# Ketersediaan USGS
curl "https://waterservices.usgs.gov/nwis/site/?format=rdb&sites=11525670,11150500,11454000&seriesCatalogOutput=true&outputDataTypeCd=iv"

# Kapasitas layer
az storage fs file list --account-name sthidrogkiq7v7oc3lns \
  --file-system gold --auth-mode login --recursive \
  --query "sum([].contentLength)"

# Biaya per meter Synapse
az rest --method post \
  --url "https://management.azure.com/subscriptions/$SUB/resourceGroups/rg-hidrologi-v0/providers/Microsoft.CostManagement/query?api-version=2023-11-01" \
  --body '{"type":"ActualCost","timeframe":"Custom","timePeriod":{"from":"2026-11-01T00:00:00Z","to":"2026-11-30T23:59:59Z"},"dataset":{"granularity":"None","aggregation":{"totalCost":{"name":"Cost","function":"Sum"},"usage":{"name":"UsageQuantity","function":"Sum"}},"grouping":[{"type":"Dimension","name":"Meter"}]}}'
```
