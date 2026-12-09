# MLOps run log

Catatan bukti untuk pipeline Azure hydrology. Diperbarui 2026-12-01.

## Protokol

| Versi | Mode | Train | Selection | Final test |
|---|---|---|---|---|
| v1 | fixed | 2015-07-10..2015-09-25 | 2015-09-26..2015-10-10 | 2015-10-11..2015-10-28 |
| v2 | bounded expanding | dinamis, cap 730 hari | 21 hari | tidak ada |

Manifest: `azureml/src/holdout.yml`. Hash protokol v1: `2a6768643e0edd98`.

## Run training

| Job | Tujuan | Hasil |
|---|---|---|
| `orange_cherry_ts22nk47nz` | backfill 30 hari | 9 model, metrik test 30 hari |
| `sweet_lemon_x7ytj9r5vj` | backfill 120 hari | 9 model, 216 metrik |
| `cool_heart_cps62sftd1` | export otomatis | 9 model dengan metadata |
| `calm_bear_3b56wrw249` | controlled v1 | gagal: `MLFLOW_RUN_ID` vs `set_experiment` |
| `wheat_brush_hdd6w6wy5z` | controlled v1 | 9 champion, 360 baris selection per slot |

Run `wheat_brush_hdd6w6wy5z` memakai protokol v1 dan menjadi dasar champion saat ini.
Keputusan untuk semua slot adalah `bootstrap` karena metadata lama belum memiliki
`registry_version`. Ini baseline, bukan bukti peningkatan.

## Champion v1

| Slot | Registry | MAE selection | NSE selection |
|---|---|---|---|
| 11525670-h1 | v7 Production | 0.0047 | 0.960 |
| 11525670-h6 | v6 Production | 0.0109 | 0.783 |
| 11525670-h24 | v6 Production | 0.0129 | 0.694 |
| 11150500-h1 | v6 Production | 0.0057 | 0.969 |
| 11150500-h6 | v6 Production | 0.0089 | 0.931 |
| 11150500-h24 | v6 Production | 0.0216 | 0.752 |
| 11454000-h1 | v6 Production | 0.0041 | 0.986 |
| 11454000-h6 | v6 Production | 0.0230 | 0.799 |
| 11454000-h24 | v6 Production | 0.0783 | 0.019 |

Serving `gold/serving/model_metrics.json` memakai angka selection di atas, dengan
provenance run, versi model, protokol, dan window.

## Serving

| Run | Hasil |
|---|---|
| `e268f30d-d417-4224-aafb-b6d82ec27a62` | prediksi 7 hari dari 9 champion |
| `e1a366cd-a227-44cd-9a43-147c91f0ca35` | publish serving_state.json dan model_metrics.json |

`serving_state.json` berisi 3.072 observasi per stasiun dan 3 prediksi per stasiun.
API menampilkan versi dan stage per horizon.

## PR dan deploy

| Item | Nilai |
|---|---|
| PR #1 | serving range dan metrik |
| PR #2 | pipeline idempoten |
| PR #3 | Bicep user-assigned identity |
| PR #4 | champion protocol dan controlled run, merge `bd2410b` |
| Deploy run | `46494607618`, success |
| Image API | `api:bd2410b86b61cae57872192e542b1a063c2d530a` |
| Image web | `web:bd2410b86b61cae57872192e542b1a063c2d530a` |

## Risiko yang masih terbuka

- Final test v1 belum dijalankan.
- `mark_legacy.py` belum dijalankan.
- Notebook Silver menulis ulang seluruh bulan yang dibaca, bukan hanya window
  tanggal. Uji DQ dengan window pendek harus memakai jalur yang aman atau
  predicate yang lebih sempit.
- Atomicity rename pada mount ADLS belum terbukti.
- Trigger Synapse dan schedule Azure ML aktif untuk 7-16 Desember 2026.
- Metrik dashboard adalah selection metrics, bukan final test.

## Final test v1

| Item | Nilai |
|---|---|
| Job | `nifty_camel_7qmf7xdxqy` |
| Experiment | `hydrology-final-test` |
| Mode | `--final-test-only` |
| Marker | `gold/models/_final_test/v1_b3867c26321cc532.json` |
| Hasil | 9 slot, 416-432 baris per slot |
| Status job | Failed setelah evaluasi, karena `summary.json` ditulis dua kali |

Evaluasi selesai sebelum kegagalan artifact logging. Metrik `final_champion_*`
tercatat lengkap dan marker tertulis, jadi hasil dipakai tanpa mengulang final
test. Kode diperbaiki agar `summary.json` hanya ditulis sekali.

Rincian hasil dan keterbatasan ada di `docs/azure/evaluation-v1.md`.
