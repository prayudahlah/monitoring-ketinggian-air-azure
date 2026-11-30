# Frontend — Monitoring Ketinggian Air

Frontend React untuk landing page dan dashboard, diimplementasikan dari desain
Google Stitch yang sudah di-approve.

## Stack

- Vite + React 19 + TypeScript
- Tailwind CSS v4
- React Router
- Lucide React untuk ikon
- Fontsource untuk Plus Jakarta Sans dan JetBrains Mono
- SVG hydrograph custom dengan tooltip

## Menjalankan

```bash
cd serving/web
npm install
npm run dev
```

Buka `http://localhost:5173`.

## Build

```bash
npm run build
npm run preview
```

Type check saja:

```bash
npm run typecheck
```

## Route

| Route | Isi |
|---|---|
| `/` | Landing page |
| `/dashboard` | Dashboard dengan empty state (default) |
| `/dashboard?demo=1` | Dashboard dengan data contoh |
| `/dashboard?station=11150500&horizon=24&demo=1` | Stasiun dan horizon tertentu |

Parameter yang didukung:

- `station`: `11525670`, `11150500`, atau `11454000`
- `horizon`: `1`, `6`, atau `24`
- `demo`: `1` untuk mengaktifkan data contoh

## Data

Dashboard **belum terhubung ke API**. Semua angka pada mode demo adalah data
contoh deterministik yang diberi badge **Data contoh** dan tidak boleh dipakai
sebagai hasil penelitian.

Empty state adalah default karena pipeline dan model belum dijalankan. Tombol
**Tampilkan data contoh** ada di dalam empty state untuk melihat tampilan
terisi.

## Struktur

```text
src/
  components/
    landing/       Navbar, hero, pipeline card, layanan, stasiun, CTA, footer
    dashboard/     Top bar, header, KPI, hydrograph, prediksi, metrik, model
    BrandMark.tsx
  data/            Daftar stasiun dan generator data contoh
  hooks/           URL params dan media query
  lib/             Format tanggal/WIB dan angka
  pages/           LandingPage, DashboardPage
  styles/          Tailwind theme dan komponen dasar
```

## Catatan

- Desain mengikuti `design/stitch_hydrology_monitoring_ui_prototype.zip`.
- Tidak ada autentikasi pengguna.
- Tidak ada deploy pada tahap ini.
- Streamlit di `serving/dashboard` belum dihapus; migrasi dilakukan terpisah.
- Jika build statis disajikan tanpa Vite, konfigurasikan fallback ke
  `index.html` untuk route `/dashboard` (SPA fallback).
