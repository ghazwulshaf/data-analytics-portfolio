# Data Analyst Portfolio — Full Stack (React + FastAPI)

Starter full-stack portfolio untuk menampilkan karya **Microsoft Excel, Tableau, Power BI, dan Data Analysis**. Project ini melanjutkan desain portfolio React sebelumnya, menambahkan Admin Dashboard dan backend REST API.

## 1. Fitur

### Public website
- Bahasa Indonesia and English routes: `/id/...` and `/en/...`; `/` redirects using the saved language preference or browser language.
- Profile, page, portfolio, and project translations are stored separately by language. Missing or incomplete translations are identified and Indonesian content is used as the fallback.
- Home: ringkasan profil, skills, dan featured projects.
- About Me: profil, pendekatan kerja, dan tools.
- Portfolio: galeri proyek dengan filter kategori dan halaman detail setiap karya.
- Projects: studi kasus dengan halaman detail, rich text, galeri gambar, serta filter kategori katalog, spesialisasi, teknologi, dan metodologi.
- Contact: formulir yang menyimpan pesan ke database.
- Tampilan responsif untuk desktop, tablet, dan ponsel.

### Admin dashboard (`/admin`)
- Login administrator menggunakan JWT.
- Overview: jumlah proyek, proyek terpublikasi, skills, dan pesan belum dibaca.
- Profile: edit nama, role, lokasi, email, bio, LinkedIn, dan GitHub.
- Language selector for the dashboard and independent Indonesian/English content editors for profile, pages, portfolio items, and projects.
- Page content: edit judul, subtitle, deskripsi, dan visibilitas lima halaman.
- Portfolio & Projects: halaman admin khusus untuk tambah/edit detail, rich text, publish/draft, featured, kategori, tools, cover image, serta CRUD galeri gambar.
- Catalog: kelola kategori portfolio, spesialisasi, teknologi, dan metodologi; hubungkan catalog ke project.
- Project editor: susun section, content blocks, dan resources yang ditampilkan pada halaman detail publik.
- Skills & Tools: tambah, edit, hapus, urutkan, dan tampil/sembunyikan.
- Messages: membaca, menandai telah dibaca, dan menghapus pesan masuk.
- Settings: pengaturan key-value dan mengganti password administrator.
- Upload gambar: JPG, PNG, WEBP, GIF; ukuran maksimal dikonfigurasi pada backend `.env`.

### Backend
- FastAPI REST API dengan dokumentasi OpenAPI otomatis.
- PostgreSQL database menggunakan SQLAlchemy 2.
- Password administrator di-hash menggunakan Argon2.
- JWT bearer token untuk endpoint admin.
- Validasi payload dengan Pydantic.
- Upload file dengan validasi tipe dan ukuran.
- Seed data awal untuk profil, skills, proyek contoh berstatus draft, dan halaman.
- Structured project case studies: dataset, preparation, exploratory analysis, methodology, objectives, findings, recommendations, outcomes, visualizations, references, dates, and SEO fields.
- Additive startup upgrades and Indonesian backfill for existing content.

## 2. Teknologi dan versi

| Komponen | Versi / teknologi |
|---|---|
| Node.js | 26.x (disarankan 26.13.0 LTS) |
| React | 19.3.1 |
| Vite | 8.3.5 |
| React Router | 7.18.3 |
| Frontend icons | Lucide React 1.66.0 |
| Backend | Python 3.10+ dan FastAPI |
| ORM | SQLAlchemy 2 |
| Database development | PostgreSQL 18+ |
| Authentication | JWT + Argon2 |

Node.js 26 adalah jalur Active LTS per akhir Oktober 2026. Vite 8 membutuhkan Node.js 20.19+ atau 22.12+, sehingga Node.js 26 memenuhi persyaratan runtime.

## 3. Struktur direktori

```text
data-analytics-portfolio/
├── backend/
│   ├── app/
│   │   ├── routers/
│   │   │   ├── auth.py       # Login, identitas, ubah password
│   │   │   ├── public.py     # API untuk website publik
│   │   │   └── admin.py      # CRUD yang memerlukan login
│   │   ├── config.py         # Konfigurasi environment
│   │   ├── database.py       # SQLAlchemy engine/session
│   │   ├── models.py         # Struktur tabel database
│   │   ├── schemas.py        # Validasi request/response
│   │   ├── security.py       # JWT dan password hashing
│   │   ├── seed.py           # Data awal
│   │   └── main.py           # Aplikasi FastAPI
│   ├── uploads/              # File gambar yang diunggah
│   ├── requirements.txt
│   ├── .env.example
│   └── run_linux_mac.sh
├── src/
│   ├── admin/                # Admin dashboard dan autentikasi
│   ├── components/           # Komponen UI publik
│   ├── context/              # State data website dari API
│   ├── data/                 # Fallback/demo data
│   ├── lib/api.js            # API client frontend
│   ├── pages/                # Lima halaman publik
│   ├── App.jsx
│   ├── main.jsx
│   ├── styles.css
│   └── admin/admin.css
├── .env.example
├── .nvmrc
├── package.json
└── README.md
```

## 4. Persiapan perangkat

Install terlebih dahulu:

1. Node.js 26.x (disarankan 26.13.0 LTS) dan npm.
2. Python 3.10 atau lebih baru.
3. VS Code atau editor kode pilihan.

Verifikasi instalasi pada PowerShell:

```powershell
node -v
npm -v
py --version
```

Node harus menunjukkan `v26.x.x`. Python harus menunjukkan `3.10` atau lebih baru.

## 5. Konfigurasi backend FastAPI

Buka PowerShell pada folder `backend`:

```powershell
cd backend
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Jika PowerShell menolak aktivasi environment, jalankan perintah ini hanya untuk sesi terminal saat ini:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

### Edit file `backend/.env`

Ganti nilai berikut sebelum menjalankan backend:

```env
SECRET_KEY=GANTI_DENGAN_RANDOM_SECRET_MINIMAL_32_KARAKTER
ADMIN_USERNAME=nama-pengguna-admin-unik
ADMIN_PASSWORD=PasswordAwal-Yang-Panjang-123!
FRONTEND_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

Gunakan secret acak minimal 32 karakter dan password admin minimal 16 karakter. Pada `ENVIRONMENT=production`, backend menolak secret/password default, username `admin`, atau password admin yang terlalu pendek. Username dan password harus eksplisit sebelum server dijalankan. Jangan membagikan file `.env` atau memasukkannya ke GitHub. `.env` sudah tercantum dalam `.gitignore`.

Jalankan API:

```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Alamat:
- API health: http://127.0.0.1:8000/api/health
- Dokumentasi Swagger: http://127.0.0.1:8000/docs
- Dokumentasi ReDoc: http://127.0.0.1:8000/redoc

Backend menggunakan PostgreSQL lokal pada `localhost:5432`, dengan database `portfolio` dan role pengembangan `dev`. Tabel akan dibuat otomatis saat backend pertama kali dijalankan. Seed data awal juga dibuat otomatis jika tabel masih kosong. Pastikan PostgreSQL berjalan dan role/database tersebut sudah dibuat sebelum menjalankan backend. `DATABASE_URL` dapat diubah di `backend/.env`.

> Catatan: nilai `ADMIN_PASSWORD` hanya digunakan saat akun admin pertama kali dibuat. Setelah itu, ganti password melalui Admin Dashboard → Settings. Mengubah `.env` saja tidak mengganti password akun yang sudah tersimpan di database.

## 6. Konfigurasi dan jalankan frontend React

Buka terminal PowerShell kedua dari folder utama project (folder yang berisi `package.json`):

```powershell
Copy-Item .env.example .env
npm install
npm run dev
```

File root `.env` berisi alamat API:

```env
VITE_API_URL=http://127.0.0.1:8000
```

Buka website pada URL yang ditampilkan Vite, umumnya http://127.0.0.1:5173.

Kedua server harus berjalan bersamaan. Di Windows, `setup_windows.bat` menyiapkan `backend/.venv`, memasang dependency backend dan frontend, lalu menyiapkan file `.env` jika belum ada. Jalankan `start_windows.bat` untuk memulai FastAPI menggunakan Python dari `backend/.venv` dan Vite menggunakan Node.js. `start_localhost.bat` tetap tersedia sebagai alias.

Untuk akses dari perangkat lain dalam jaringan Wi-Fi/LAN yang sama, gunakan `start_lan.bat`, `check_lan.bat`, dan panduan [LAN_SETUP_GUIDE.md](./LAN_SETUP_GUIDE.md). `stop_lan.bat` menghentikan kedua server yang dijalankan launcher project.

## 7. Login dan menggunakan Admin Dashboard

Buka:

http://127.0.0.1:5173/admin

Gunakan username dan password yang Anda atur pada `backend/.env` sebelum database pertama kali dibuat.

### Alur pengelolaan konten

1. **Overview** — lihat ringkasan jumlah data dan akses cepat.
2. **Profile** — isi identitas, profesi, ringkasan, bio, email, dan social media.
3. **Page content** — edit title, subtitle, dan deskripsi untuk Home, About Me, Portfolio, Projects, dan Contact. Nonaktifkan visibilitas jika halaman tidak ingin ditampilkan.
4. **Portfolio** — kelola item pilihan yang ditampilkan pada halaman Portfolio. Informasi kartu, detail rich text, dan galeri disimpan terpisah dari data project.
5. **Projects** — kelola studi kasus melalui editor tersendiri. Pada editor project, pilih item portfolio secara opsional agar project tampil sebagai bagian dari portfolio tersebut.
6. **Catalog** — buat kategori, spesialisasi, teknologi, dan metodologi terlebih dahulu; pilih relasi tersebut pada editor project agar muncul pada filter dan detail publik.
7. Pada project tersimpan, gunakan **Dynamic content** untuk membuat section dengan layout default, wide, atau two-column; tambahkan rich-text, text, atau callout blocks dan resources. Simpan setiap item secara terpisah; atur visibilitas dan publikasi sebelum menayangkannya.
8. Slug harus unik pada masing-masing bagian, huruf kecil, dan gunakan tanda hubung, misalnya `sales-dashboard-2026`. Isi detail melalui rich text editor dan atur galeri gambar menggunakan URL atau upload.
9. Isi `Problem`, `Approach` (satu langkah per baris), `Outcome`, dan `Tools` (pisahkan dengan koma) pada project untuk ringkasan studi kasus.
10. Aktifkan **Featured** pada item portfolio jika ingin menampilkannya di Home.
11. Aktifkan **Publish** agar konten tampil di website publik. Draft tetap tersimpan di dashboard. Section tersembunyi/tidak terbit, block tidak visible, dan resource draft tidak diekspos oleh API publik.
12. **Skills & tools** — atur kemampuan, level, deskripsi, dan urutan.
13. **Messages** — formulir Contact menyimpan pesan ke database; baca atau hapus dari menu ini.
14. **Settings** — edit setting yang tersedia dan ganti password admin.

Perubahan data disimpan ke PostgreSQL melalui API. Frontend mengambil data `portfolios` dan `projects` secara terpisah dari `GET /api/public/site`; data contoh awal berstatus draft dan tidak tampil ke publik sebelum ditinjau serta dipublikasikan melalui dashboard. Jika API tidak tersedia, website menampilkan pesan error dan tombol coba lagi, bukan mengganti konten dengan data contoh frontend.

Konten terjemahan berada pada tabel `profile_translations`, `page_translations`, `portfolio_translations`, dan `project_translations`, dengan satu versi per bahasa dan pemilik konten. Konten lama di-backfill sebagai Bahasa Indonesia. Jika terjemahan Inggris belum ada atau belum lengkap, API menampilkan fallback dan status kelengkapan agar editor dapat melengkapinya. Migrasi skema tambahan berjalan saat startup; backup database terlebih dahulu sebelum menjalankan versi baru pada salinan production.

Halaman contoh bawaan tersedia dalam Bahasa Indonesia dan Inggris. Saat startup, nilai halaman contoh lama yang masih persis default akan diperbarui ke versi bilingual; halaman atau terjemahan yang telah dikustomisasi tidak ditimpa.

URL publik menggunakan prefix bahasa, misalnya `/id/projects` dan `/en/projects`. Pengalih bahasa mempertahankan halaman aktif, sedangkan `/` memilih bahasa terakhir yang dipakai atau menggunakan preferensi browser. Admin tetap berada di `/admin`; pengalih bahasa admin memilih versi konten yang diedit, tanpa menimpa bahasa lainnya.

Untuk pengujian backend lokal, pasang dependency development di backend virtual environment lalu jalankan dari root project:

```powershell
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
backend\.venv\Scripts\python.exe -m pytest backend\tests -q
```

Halaman Portfolio dan Projects menyediakan pencarian, filter kategori, dan pengurutan. Ringkasan Bento di Home memakai jumlah konten yang benar-benar dikembalikan API; tidak menampilkan metrik performa rekaan.

Project detail juga mendukung metadata catalog dan konten dinamis. Endpoint admin `/api/admin/projects/{project_id}/sections` serta `/resources` menyediakan CRUD item terkait; endpoint section `/api/admin/project-sections/{section_id}/blocks` menyediakan CRUD blocks. Public payload hanya menyertakan section yang published dan visible, blocks yang visible, serta resources yang published.

## 8. API endpoint utama

| Method | Endpoint | Akses | Fungsi |
|---|---|---|---|
| GET | `/api/health` | Publik | Health check |
| GET | `/api/public/site` | Publik | Semua data website yang dipublikasikan |
| GET | `/api/public/site?lang=id` atau `?lang=en` | Publik | Data website untuk bahasa yang diminta beserta status fallback terjemahan |
| GET | `/api/public/portfolio-categories` | Publik | Kategori portfolio yang dipublikasikan |
| POST | `/api/public/contact` | Publik | Simpan pesan kontak |
| POST | `/api/auth/login` | Publik | Login admin |
| GET | `/api/auth/me` | Admin | Verifikasi token |
| POST | `/api/auth/change-password` | Admin | Ubah password |
| GET/PUT | `/api/admin/profile` | Admin | Baca/perbarui profil |
| GET/PUT | `/api/admin/translations/{entity_type}/{entity_id}` | Admin | Membaca atau menyimpan terjemahan konten; PUT menyertakan `/{language_code}` |
| GET/POST/PUT/DELETE | `/api/admin/skills` | Admin | CRUD skills |
| GET/POST/PUT/DELETE | `/api/admin/portfolio` | Admin | CRUD item portfolio |
| GET/POST/PUT/DELETE | `/api/admin/projects` | Admin | CRUD proyek |
| GET/POST/PUT/DELETE | `/api/admin/portfolio-categories`, `/portfolio-specializations`, `/technologies`, `/methodologies` | Admin | CRUD katalog |
| GET/POST/PUT/DELETE | `/api/admin/projects/{id}/sections`, `/projects/{id}/resources` | Admin | Sections dan resources project |
| GET/POST/PUT/DELETE | `/api/admin/project-sections/{id}/blocks` | Admin | Content blocks project |
| GET/PUT | `/api/admin/pages` | Admin | Baca/perbarui halaman |
| GET/PUT | `/api/admin/settings` | Admin | Pengaturan key-value |
| GET/PATCH/DELETE | `/api/admin/messages` | Admin | Kelola pesan masuk |
| POST | `/api/admin/upload` | Admin | Upload gambar |

Endpoint admin membutuhkan header `Authorization: Bearer <access_token>`.

## 9. Mengubah desain dan kode

- Warna, tipografi, spacing, layout publik: `src/styles.css` dan `src/responsive-overrides.css`.
- Tampilan dashboard admin: `src/admin/admin.css`.
- Komponen publik: `src/components/`.
- Halaman publik: `src/pages/`.
- Layout navigasi: `src/components/SiteLayout.jsx`.
- Navigasi dan routing: `src/App.jsx`.
- API client: `src/lib/api.js`.
- Model/tabel database: `backend/app/models.py`.
- Validasi data: `backend/app/schemas.py`.
- Endpoint API: `backend/app/routers/`.
- Seed/demo data: `backend/app/seed.py`.

Gunakan Admin Dashboard untuk mengubah konten rutin. Ubah source code jika ingin mengubah struktur visual, layout, interaksi, atau menambah fitur.

## 10. Backup dan pemeliharaan

Untuk backup data lokal, hentikan backend lalu salin:

- PostgreSQL database `portfolio` — profil, proyek, skills, halaman, setting, dan pesan.
- `backend/uploads/` — file gambar yang diunggah.
- `backend/.env` — simpan secara privat dan terenkripsi; jangan unggah ke repositori.

Untuk memindahkan website ke perangkat lain, salin database dan folder uploads bersama source code. Instal dependencies kembali pada perangkat tujuan.

## 11. Build frontend

```powershell
npm run build
npm run preview
```

Output produksi berada di `dist/`. Deploy frontend ke hosting static (misalnya Vercel/Netlify/Cloudflare Pages) dan deploy backend FastAPI ke server Python. Atur `VITE_API_URL` ke URL backend production serta ubah `FRONTEND_ORIGINS` pada backend ke domain frontend yang sebenarnya. Deployment remote/provider belum dikonfigurasi atau diuji untuk workspace ini.

Untuk React Router, atur hosting frontend agar URL selain file statis diarahkan ke `index.html` (SPA fallback).

## 11a. Bundle deploy Linux dengan Git terpisah

`build-deployment.ps1` membuat output produksi minimal di `deployment/`, yang merupakan repositori Git independen dan diabaikan oleh Git source utama. Frontend dibangun menjadi aset statis; backend hanya menyertakan aplikasi dan dependency runtime. Setiap build mencatat commit dan tag SemVer berurutan, mulai dari `v1.0.0`; default menaikkan patch, sedangkan `-Bump minor` atau `-Bump major` tersedia untuk rilis terencana.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\build-deployment.ps1
```

Lihat `deployment/README.md` untuk konfigurasi server. Atur remote Git khusus di repositori `deployment/`, lalu push commit dan tag deployment ke remote tersebut. Caddy menyediakan HTTPS, mengarahkan domain utama ke frontend publik, `admin.<domain>` ke dashboard admin, serta `api.<domain>` ke FastAPI. URL `/admin` pada domain utama dialihkan ke subdomain admin. DNS ketiga host tersebut harus mengarah ke server.

## 12. Catatan keamanan dan batasan starter project

Project ini merupakan fondasi development lokal, bukan konfigurasi production yang sudah diaudit.

Font DM Sans, DM Mono, dan Playfair Display disajikan dari aset lokal agar tampilan tidak memerlukan koneksi ke Google Fonts.

Sebelum dipublikasikan:
- Ganti password admin dan `SECRET_KEY`; gunakan HTTPS.
- Batasi CORS ke domain resmi frontend.
- Simpan `.env`, database, dan file upload di storage privat; jangan commit database berisi pesan pengunjung.
- Tambahkan rate limiting / CAPTCHA pada endpoint Contact dan login.
- Pertimbangkan refresh token berbasis cookie `HttpOnly`, `Secure`, `SameSite` untuk production; implementasi starter ini menyimpan access token pada `sessionStorage`.
- Startup menjalankan `Base.metadata.create_all()`, tetapi project belum menggunakan Alembic. Sebelum perubahan skema production berikutnya, siapkan migration management formal dan uji migrasi terhadap salinan backup database.
- Siapkan backup otomatis, logging, monitoring, dan kebijakan retensi pesan.
- Pastikan screenshot/dashboard/dataset yang dipublikasikan tidak mengandung informasi rahasia klien atau instansi.

## 13. QA staging lokal terisolasi

Staging QA memakai schema acak tersendiri pada PostgreSQL lokal, kredensial sintetis, backend terpisah pada port `8001`, HTTPS gateway pada `8443`, dan HTTP redirect pada `8080`. Database aktif tidak menjadi target CRUD/clear/restore. Staging dibersihkan otomatis saat proses dihentikan dengan `Ctrl+C`.

Pastikan PostgreSQL lokal dan backend virtual environment sudah tersedia. Pasang development tooling jika belum:

```powershell
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
```

Mulai staging dari root repo:

```powershell
backend\.venv\Scripts\python.exe qa\staging.py start
```

Alamat UI: `https://localhost:8443`. HTTP `http://localhost:8080` mengalihkan ke HTTPS. Sertifikat self-signed, private key, password admin sintetis, upload, dan backup QA disimpan di `.qa-staging/` yang diabaikan Git. Gunakan file `credentials.json` yang path-nya dicetak oleh launcher untuk login. Playwright mengabaikan sertifikat lokal hanya saat `QA_BASE_URL` memakai HTTPS.

Jalankan E2E terhadap staging dari terminal kedua; isi path kredensial dengan lokasi yang dicetak launcher:

```powershell
$env:PLAYWRIGHT_BROWSERS_PATH = '.playwright-browsers'
$env:QA_BASE_URL = 'https://localhost:8443'
$env:QA_CREDENTIALS_FILE = 'D:\PROJECTS\data-analytics-portfolio\.qa-staging\<schema>\credentials.json'
npm.cmd run test:e2e -- --workers=1
```

Tes admin menggunakan akun sintetis staging saja. Tes API, upload, backup/restore, dan clear harus dijalankan pada schema staging ini. Jangan arahkan operasi maintenance ke port `8000` atau URL database aktif.

Jika proses dihentikan paksa dan schema tertinggal, pastikan port `8001` sudah bebas lalu jalankan:

```powershell
backend\.venv\Scripts\python.exe qa\staging.py cleanup
```

## 14. Troubleshooting

**Frontend tidak menampilkan data API**
- Pastikan FastAPI berjalan pada port 8000.
- Periksa `VITE_API_URL` di root `.env`.
- Restart Vite setelah mengubah file `.env`.
- Periksa CORS `FRONTEND_ORIGINS` pada `backend/.env`.

**Login gagal**
- Pastikan backend sudah berjalan dan akun admin sudah dibuat.
- Jika database sudah pernah dibuat, password awal dari `.env.example` tidak otomatis mengganti password tersimpan. Gunakan password yang sudah diubah sebelumnya atau reset database hanya jika Anda rela menghapus seluruh data.

**Halaman admin terus memeriksa sesi**
- Pastikan API aktif dengan membuka `http://127.0.0.1:8000/api/health`.
- Pemeriksaan sesi akan berhenti setelah 12 detik dan menampilkan opsi untuk mencoba lagi jika backend tidak merespons.
- Gangguan jaringan sementara tidak menghapus token sesi; sesi yang ditolak oleh API akan meminta login ulang.

**Port sudah digunakan**
- Tutup proses lain pada port 5173/8000 atau ubah port saat menjalankan server.

**Upload gambar gagal**
- Gunakan JPG, PNG, WEBP, atau GIF dan ukuran di bawah batas `MAX_UPLOAD_MB`.
