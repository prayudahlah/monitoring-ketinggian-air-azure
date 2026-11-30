# Evaluasi champion v1

Dokumen ini adalah bahan Bab 4: hasil selection dan final test untuk sembilan
champion protokol v1, beserta keterbatasannya.

## Protokol

| Window | Tanggal | Baris | Peran |
|---|---|---|---|
| Train | 2015-07-10..2015-09-25 | 78 hari | melatih model |
| Selection | 2015-09-26..2015-10-10 | 15 hari | memilih champion |
| Final test | 2015-10-11..2015-10-28 | 18 hari | evaluasi sekali, tidak dipakai memilih |

Final test tidak pernah masuk training dan tidak dipakai pada gate promosi.
Champion dipilih hanya dari selection window.

## Eksekusi final test

| Item | Nilai |
|---|---|
| Job | `nifty_camel_7qmf7xdxqy` |
| Experiment | `hydrology-final-test` |
| Mode | `--final-test-only` |
| Marker | `gold/models/_final_test/v1_b3867c26321cc532.json` |
| Status job | Failed setelah evaluasi selesai |
| Penyebab | `mlflow.log_dict` menulis `summary.json` dua kali |
| Metrik tercatat | 54 metrik `final_champion_*` |

Evaluasi seluruh slot selesai dan marker tertulis sebelum kegagalan artifact
logging. Karena itu hasilnya valid dan tidak diulang. Kode sudah diperbaiki agar
hanya menulis `summary.json` sekali pada run berikutnya.

## Hasil per slot

MAE dalam feet. Selection adalah angka yang dipakai memilih champion. Final test
adalah angka out-of-sample untuk laporan.

| Slot | MAE sel | MAE final | NSE sel | NSE final | KGE final | Baris final |
|---|---:|---:|---:|---:|---:|---:|
| 11525670 H+1 | 0.0047 | 0.0049 | 0.960 | 0.905 | 0.948 | 432 |
| 11525670 H+6 | 0.0109 | 0.0124 | 0.783 | 0.674 | 0.853 | 432 |
| 11525670 H+24 | 0.0129 | 0.0106 | 0.694 | 0.708 | 0.881 | 432 |
| 11150500 H+1 | 0.0057 | 0.0084 | 0.969 | 0.735 | 0.866 | 416 |
| 11150500 H+6 | 0.0089 | 0.0122 | 0.931 | 0.482 | 0.688 | 416 |
| 11150500 H+24 | 0.0216 | 0.0155 | 0.752 | 0.162 | 0.713 | 416 |
| 11454000 H+1 | 0.0041 | 0.0055 | 0.986 | 0.999 | 0.997 | 432 |
| 11454000 H+6 | 0.0230 | 0.0288 | 0.799 | 0.961 | 0.972 | 432 |
| 11454000 H+24 | 0.0783 | 0.1145 | 0.019 | 0.689 | 0.829 | 432 |

## Analisis

**H+1 paling stabil.** Ketiga stasiun memberi NSE final di atas 0.73 dan KGE di
atas 0.86. 11454000 H+1 hampir sempurna (NSE 0.999), tetapi stasiun itu relatif
tenang sehingga persistence juga kuat.

**H+6 mulai melemah, kecuali 11454000.** 11525670 dan 11150500 turun ke NSE 0.67
dan 0.48. 11454000 justru naik ke 0.961 pada final test, lebih baik dari
selection. Ini menunjukkan selection window 15 hari belum selalu mewakili rezim
final test.

**H+24 adalah titik terlemah.** 11150500 H+24 hanya NSE 0.162. 11454000 H+24
punya NSE 0.689 tetapi MAE 0.1145 ft, jauh di atas slot lain, karena periode
final test memuat perubahan stage yang besar. 11525670 H+24 paling seimbang
dengan NSE 0.708 dan KGE 0.881.

**Selection dan final test tidak selalu searah.** 11454000 H+24 berubah dari NSE
0.019 di selection menjadi 0.689 di final test. Sebaliknya 11150500 H+6 turun
dari 0.931 ke 0.482. Selisih ini adalah bukti bahwa window pendek rentan
terhadap satu peristiwa hidrologi, dan menjadi keterbatasan utama evaluasi.

## Keterbatasan

- Data hanya 120 hari, satu musim, tiga stasiun di California.
- Final test 18 hari dan selection 15 hari. Keduanya terlalu pendek untuk
  mengklaim performa musiman.
- Sembilan model adalah baseline bootstrap. Tidak ada bukti peningkatan
  dibanding model sebelumnya karena model lama tidak dievaluasi pada protokol ini.
- Metrik event (POD, FAR, CSI) memakai ambang persentil 95 dari data latih,
  sehingga sensitif terhadap nilai ekstrem.
- 11150500 H+24 dan 11454000 H+24 menunjukkan variansi besar; klaim performa
  harus disertai rentang, bukan satu angka.
- Dashboard menampilkan selection metrics, bukan final test. Final test hanya
  untuk laporan dan tidak boleh dipakai memilih model.

## Reproduksi

```bash
az ml job create --file azureml/train_final_test.yml \
  -g rg-hidrologi-v0 -w mlw-hidrologi-v0
```

Marker mencegah evaluasi kedua untuk protokol dan snapshot yang sama. Jangan
menghapus marker atau menjalankan ulang final test untuk "memperbaiki" angka.
