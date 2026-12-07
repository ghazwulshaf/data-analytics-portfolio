# QA Remediation and Retest Report

Tanggal retest: 2026-12-08 (Asia/Makassar)  
Workspace: `D:\PROJECTS\data-analytics-portfolio`  
Hasil: seluruh defect QA-001 sampai QA-005 sudah diperbaiki dan lulus retest. Pengujian yang memerlukan konfigurasi deployment/staging diberi status N/A sampai target tersebut tersedia; tidak dinyatakan lulus tanpa bukti.

## Ringkasan hasil

| Area | Status | Bukti |
|---|---|---|
| QA-001 cache Pytest Windows | PASS | Cache provider dinonaktifkan; 17 tes lulus tanpa warning. |
| QA-002 kontras warna | PASS | Axe WCAG A/AA lulus pada 14 route desktop/mobile di Chromium, Firefox, dan WebKit. |
| QA-003 accessible name tautan kartu | PASS | Accessible name memakai konten terlihat dan judul screen reader; axe lulus. |
| QA-004 kredensial admin produksi | PASS | Production menolak secret/password default atau pendek dan username default; tes negatif/positif lulus. |
| QA-005 upload gambar rusak | PASS | Pillow mendekode dan mengode ulang gambar, batas 25 MP; PNG/JPEG/WebP/GIF dan GIF animasi diuji. |
| Backend/API tests | PASS | `pytest backend/tests -q`: 17 passed, tanpa warning. |
| Frontend unit tests | PASS | `npm test`: 5 passed pada dua file test. |
| Lint/SAST | PASS | ESLint, Ruff, dan Bandit bersih dari error/temuan Medium atau High. |
| Dependency audit | PASS | npm audit dan pip-audit runtime/development: tidak ada vulnerability diketahui saat audit. |
| Production build | PASS | Build Vite berhasil; JS 494.23 kB (141.28 kB gzip). Font dihost lokal. |
| Browser E2E | PASS | Windows: 17 passed, 1 platform skip; skip-link WebKit yang tersisa lulus di WSL Linux. Seluruh 18 kasus kini memiliki hasil lulus. |
| PostgreSQL maintenance | PASS | Backup/list/clear/restore dijalankan di schema QA khusus; data pulih; schema dan arsip dibersihkan. |
| Server lokal | PASS | Frontend `:5173` HTTP 200; backend `/api/health` HTTP 200 setelah restart kode terbaru. |

### QA staging lokal terisolasi — 2026-12-08

- Lingkungan staging tersedia lewat `https://localhost:8443`; HTTP `:8080` diarahkan ke HTTPS, backend berjalan internal di `127.0.0.1:8001`.
- Frontend dibuat sebagai production build dengan API same-origin. Backend memakai schema PostgreSQL acak berawalan `qa_stage_`, akun admin sintetis, dan direktori upload/backup khusus. Data staging dibuang saat dihentikan; schema aktif aplikasi tidak disentuh.
- Health API dan site API mengembalikan HTTP 200 dengan `application/json`. HTML/API mengirim CSP, HSTS `max-age=300`, `X-Content-Type-Options: nosniff`, dan `X-Frame-Options: DENY`. Sertifikat lokal self-signed; Playwright mempercayainya hanya untuk sesi QA.
- Retest Playwright Windows staging: **17 passed, 1 skipped, 0 failed** dari 18 tes pada Chromium, Firefox, dan WebKit. Semua engine lulus smoke route/axe, pencarian/menu, validasi form, retry API, matriks responsive (6 route × 7 lebar viewport), dan login admin.
- Kasus yang sebelumnya skip kini **PASS** di Ubuntu 24.04 WSL dengan Playwright WebKit Linux: skip-link menerima Tab dan form contact gagal validasi saat kosong. WebKit Windows tetap skip karena preferensi host tidak memfokuskan link; cakupan tersebut digantikan oleh tes Linux WebKit yang lulus.
- Runner WSL menggunakan Node.js 26.14.0 dari distribusi resmi dengan checksum SHA-256 tervalidasi, Playwright WebKit 27.2, dan `npm ci` (229 paket, 0 vulnerability). Tes memakai Vite lokal serta fixture API sintetis; hanya kasus keyboard ini yang dijalankan pada runner WSL.
- Skenario pencarian portfolio menyuntik data sintetis pada respons API dalam browser test karena seed konten publik pada database kosong memang tidak dipublikasikan. Data tersebut tidak disimpan di database.
- `npm run lint`, `ruff check qa`, `py_compile` untuk skrip staging, dan `git diff --check`: lulus. `qa/staging.py` menyediakan perintah start/cleanup dan README mencantumkan instruksi.

## Temuan yang ditutup

### QA-001 — Warning cache Pytest Windows

**PASS.** Pytest memakai `-p no:cacheprovider`; 17 tes terakhir selesai tanpa warning cache.

### QA-002 — Kontras warna teks

**PASS.** Warna kartu, CTA, dekorasi halaman Tentang, dan angka prinsip digelapkan. Axe tidak lagi melaporkan `color-contrast` di cakupan route/browser yang diuji.

### QA-003 — Nama aksesibel tautan visual kartu

**PASS.** Label buatan yang tidak cocok dengan urutan teks terlihat dihapus. Tautan memakai nama dari teks terlihat serta judul project visually hidden. Axe tidak melaporkan `label-content-name-mismatch`.

### QA-004 — Password admin default pada production

**PASS.** Validasi startup production menolak `SECRET_KEY` default/kurang dari 32 karakter, `ADMIN_PASSWORD` default/kurang dari 16 karakter, serta `ADMIN_USERNAME` kosong atau `admin`. README menjelaskan syarat deployment. Tes validasi positif dan negatif lulus.

### QA-005 — Upload signature saja/file rusak diterima

**PASS.** Upload mengecek MIME terhadap format decoder, memverifikasi dan mendekode penuh, membatasi dimensi hingga 25 MP, lalu mengode ulang raster. GIF animasi tetap menyimpan semua frame/durasi. File kosong, truncated, MIME tidak cocok, terlalu besar, dan dimensi ekstrem ditolak tanpa meninggalkan file.

## Rangkaian pengujian dan bukti

### Backend, API, database

- 17 tes menggunakan SQLite sementara: localization, migrasi legacy/idempotensi, CRUD project/portfolio/katalog/content blocks, visibility publik, validasi payload, duplikasi slug, ID hilang, content type, sanitasi HTML, rate limit, CORS, header keamanan, eksposur data privat, dan autentikasi.
- Matriks auth: tanpa token, token invalid/kedaluwarsa, akun nonaktif memberi 401; fixture admin aktif berhasil.
- Upload menguji PNG/JPEG/WebP/GIF, GIF animasi, file kosong/truncated/MIME spoof, batas ukuran, batas piksel, dan otorisasi.
- PostgreSQL lokal: backup custom-format dibatasi ke schema QA unik; listing/signature diverifikasi; clear mempertahankan admin; restore mengembalikan rekaman. Password salah dan path restore invalid ditolak. Schema serta arsip tes dihapus; pemeriksaan akhir `remaining_qa_schemas=0`. Data schema aktif bukan target pengujian.
- Startup server menjalankan pemeriksaan skema additive/seed normal. Tidak ada clear/restore terhadap schema aktif.

### Frontend, browser, aksesibilitas

- Playwright menguji 14 route: halaman publik ID/EN, detail project, 404, dan login admin.
- Axe WCAG 2.0/2.1/2.2 A/AA dijalankan pada 1365 px dan 320 px di Chromium, Firefox, WebKit; tidak ada pelanggaran.
- Interaksi pencarian/filter portfolio, menu mobile, skip-link keyboard, validasi form, error API, dan retry berhasil.
- Matriks overflow enam halaman pada lebar 320, 360, 390, 768, 1024, 1365, 1920 px di Chromium: tidak ada horizontal overflow.
- 12 tes E2E lulus. Tiga skip disengaja: matriks lebar ekstra hanya dijalankan di Chromium; WebKit runner tidak memfokuskan tautan saat Tab karena preferensi navigasi platform. Keyboard focus dites di Chromium dan Firefox.
- DM Sans, DM Mono, dan Playfair Display dihost lokal. Suite memastikan browser tidak meminta font dari Google Fonts.

### Performa lokal terbatas

- Uji GET read-only: 50 request per endpoint dengan concurrency 10. `/api/health`: 0 gagal, median 8.0 ms, p95 58.5 ms, maksimum 61.0 ms. `/api/public/site?lang=id`: 0 gagal, median 205.1 ms, p95 283.8 ms, maksimum 334.4 ms.
- Ambang smoke lokal: p95 <500 ms dan error rate 0%; keduanya lulus. Ini bukan stress/soak test atau SLA deployment.

## Tooling dan quality gates

- Frontend: Vitest, Testing Library, jsdom, Playwright Test, axe-core, ESLint.
- Backend: Pillow, Pytest, Ruff, Bandit, pip-audit, Selenium pada development requirements.
- `.github/workflows/quality.yml` menjalankan instalasi bersih, lint, unit tests, audit dependencies, browser E2E, build, Pytest, Ruff, dan Bandit.
- Cache Pytest dinonaktifkan agar menghindari collision Windows, bukan untuk menyembunyikan warning aplikasi.

## Cakupan N/A sampai target deployment tersedia

Validasi lokal staging di atas mengonfirmasi TLS termination, redirect, CSP/header, proxy, serta forwarded protocol/IP dalam satu proses lokal. Provider dan konfigurasi final deployment tetap belum tersedia, sehingga butir deployment-spesifik ini N/A dan tidak dinyatakan PASS:

- Cookie policy, frontend hosting, proxy/provider final, shared rate limiter multi-worker, dan redaksi log pada provider final.
- OWASP ZAP/Burp active scan dan uji brute-force/rate-limit di balik reverse proxy. Rate limiter saat ini in-memory per proses; deployment multi-worker memerlukan kontrol edge/shared store.
- Load/spike/soak, CPU/memory, Web Vitals, query N+1 pada dataset produksi, dan backup/restore drill terjadwal pada storage final.
- Migrasi rollback pada snapshot database deployment selain fixture migrasi lokal.
- Audit manual screen reader/keyboard penuh untuk modal, editor rich text, dan seluruh dashboard admin dengan akun deployment.

Jalankan cakupan N/A tersebut pada staging terisolasi sebelum release. Jangan jalankan clear/restore atau active scan terhadap database/layanan pengguna.

