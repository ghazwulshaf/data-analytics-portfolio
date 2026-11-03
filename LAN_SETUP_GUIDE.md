# Panduan Akses LAN — Windows 11

Panduan ini menjalankan website React/Vite dan API FastAPI/Uvicorn di komputer sendiri agar perangkat pada jaringan lokal tepercaya dapat mengaksesnya. Ini adalah konfigurasi development, bukan deployment production, hosting publik, atau tunneling.

## 1. Arsitektur dan port

- Frontend: React 19 + Vite 8, TCP `5173`.
- Backend: FastAPI + Uvicorn, TCP `8000`.
- API client membaca `VITE_API_URL`; skrip LAN mengisinya dengan IPv4 komputer server.
- CORS hanya mengizinkan `localhost`, `127.0.0.1`, dan IPv4 LAN yang dipilih, semuanya pada port frontend `5173`.
- Database dan autentikasi tetap menggunakan konfigurasi project yang sudah ada.

Komputer server dan perangkat client harus berada di Wi-Fi/LAN yang sama. Beberapa jaringan tamu mengisolasi perangkat satu sama lain; dalam kasus itu, gunakan jaringan tepercaya yang mengizinkan komunikasi lokal.

## 2. Persyaratan

1. Windows 11, Node.js/npm, Python, dan dependencies project telah disiapkan dengan `setup_windows.bat`.
2. File `.env` root dan `backend/.env` tersedia dan telah dikonfigurasi untuk penggunaan lokal.
3. Hubungkan komputer server ke jaringan Wi-Fi/LAN yang tepercaya.
4. Jangan gunakan jaringan Public yang tidak tepercaya dan jangan menonaktifkan Windows Defender Firewall.

Verifikasi versi:

```powershell
node --version
npm --version
py --version
```

## 3. Menemukan IPv4 server dan memeriksa jaringan

Jalankan `check_lan.bat` atau:

```powershell
ipconfig
Get-NetConnectionProfile
```

Gunakan **IPv4 Address** dari adapter yang terhubung ke jaringan yang sama dengan perangkat client. Skrip memilih IPv4 aktif pada route default yang paling diutamakan; bila komputer memiliki beberapa adapter, alamatnya dapat ditentukan dengan `LAN_IP` seperti di bagian 7.

Saat konfigurasi ini dibuat, route aktif menunjukkan `192.168.1.252` pada adapter Wi-Fi. Profil jaringan terdeteksi **Public**, sehingga skrip LAN dengan sengaja menolak memulai server. Saya tidak mengubah profil atau firewall. Jika Wi-Fi tersebut memang jaringan pribadi yang Anda percaya, ubah profilnya sendiri di **Settings → Network & internet → Wi-Fi → [jaringan tersambung] → Network profile type → Private**, lalu verifikasi dengan `Get-NetConnectionProfile`. Jangan memilih Private pada Wi-Fi publik atau jaringan yang tidak tepercaya.

## 4. Menjalankan melalui localhost

Jalankan:

```powershell
.\start_localhost.bat
```

Atau klik dua kali `start_localhost.bat`. Server frontend dan backend akan terbuka pada jendela terminal masing-masing. Akses:

- Website: <http://127.0.0.1:5173>
- Admin: <http://127.0.0.1:5173/admin>
- API health: <http://127.0.0.1:8000/api/health>
- Swagger: <http://127.0.0.1:8000/docs>

Mode ini mengikat server hanya ke loopback (`127.0.0.1`), sehingga tidak dimaksudkan untuk perangkat lain. `start_windows.bat` tetap tersedia dan menjalankan mode localhost ini.

## 5. Menjalankan melalui LAN

1. Pastikan profil adapter jaringan yang digunakan berstatus **Private** pada jaringan tepercaya.
2. Jalankan `check_lan.bat`; pastikan port `5173` dan `8000` tersedia.
3. Jalankan:

   ```powershell
   .\start_lan.bat
   ```

Skrip menggunakan `0.0.0.0` untuk menerima koneksi jaringan, tetapi menjalankan server hanya jika profil adapter route terpilih berstatus Private. Skrip tidak menambah rule firewall, mengubah profil jaringan, atau mengatur port forwarding. Setelah siap, skrip menampilkan URL berdasarkan IPv4 aktual.

Pada alamat yang ditemukan saat audit, URL yang diharapkan ialah:

- Frontend: <http://192.168.1.252:5173>
- Backend: <http://192.168.1.252:8000>
- Swagger: <http://192.168.1.252:8000/docs>
- Health check: <http://192.168.1.252:8000/api/health>

Alamat ini dapat berubah saat router memberi lease DHCP baru. Jalankan `check_lan.bat` lagi setiap kali jaringan berubah.

## 6. Mengakses dari ponsel, tablet, atau komputer lain

1. Pastikan perangkat client tersambung ke Wi-Fi/LAN yang sama dan bukan jaringan guest yang mengisolasi client.
2. Buka URL frontend LAN yang dicetak oleh `start_lan.bat` pada browser perangkat tersebut.
3. Untuk dashboard, tambahkan `/admin`.
4. Untuk Swagger, buka URL backend LAN dengan `/docs`.
5. Untuk menguji API, buka `/api/health`; respons normal berisi `{"status":"ok", ...}`.

`start_lan.bat` mengatur `VITE_API_URL` dan CORS untuk IPv4 yang dipilih. Jangan membuka website dari IPv4 perangkat client sendiri.

## 7. Mengubah atau memilih IP server

Biasanya skrip otomatis memilih alamat pada route default. Jika ada beberapa adapter aktif, tetapkan alamat IPv4 server sebelum menjalankan skrip.

PowerShell:

```powershell
$env:LAN_IP = "192.168.1.252"
.\start_lan.bat
```

CMD:

```bat
set LAN_IP=192.168.1.252
start_lan.bat
```

Ganti contoh IP dengan IPv4 yang benar-benar terpasang pada komputer server. Variabel ini hanya berlaku pada proses skrip tersebut. Mulai ulang server setelah alamat IP berubah.

## 8. Mengubah port

Port pilihan awal adalah Vite `5173` dan FastAPI `8000`. Launcher memilih port kosong berikutnya bila pilihan awal sudah digunakan, lalu memberikan port itu ke Vite, URL API, dan CORS. `vite.config.js` tetap strict; launcher selalu memberikan port yang sudah diperiksa. Launcher tidak menghentikan proses lain untuk mengambil port.

## 9. Windows Defender Firewall

Firewall pada komputer ini terdeteksi aktif untuk profil Domain, Private, dan Public. Tidak ada konfigurasi firewall yang diubah. Jika koneksi masuk diblokir pada jaringan tepercaya, periksa terlebih dahulu bahwa profil aktif adalah Private dan aturan inbound default organisasi/router tidak memblokir koneksi.

Jika Anda memiliki hak Administrator dan memang perlu membuat pengecualian, buka PowerShell **Run as administrator** dan tambahkan rule hanya untuk TCP, port yang dibutuhkan, profil Private, serta alamat jaringan lokal:

```powershell
New-NetFirewallRule `
  -DisplayName "Data Analytics Portfolio LAN" `
  -Direction Inbound `
  -Action Allow `
  -Protocol TCP `
  -LocalPort 5173,8000 `
  -Profile Private `
  -RemoteAddress LocalSubnet
```

Rule tersebut tidak dibuat otomatis oleh project. Hapus hanya rule bernama ini jika ingin membatalkannya:

```powershell
Remove-NetFirewallRule -DisplayName "Data Analytics Portfolio LAN"
```

Jangan membuat rule untuk profil Public, menonaktifkan firewall, atau mengatur port forwarding router.

## 10. Konfigurasi API dan CORS

`src/lib/api.js` menggunakan `VITE_API_URL`, dengan fallback `http://127.0.0.1:8000` untuk workflow lokal. Skrip LAN mengganti nilai tersebut di environment proses Vite menjadi `http://<IPv4-server>:8000`; tidak ada URL IP yang perlu ditanam ke bundle atau file `.env`.

Backend membaca `FRONTEND_ORIGINS` dari environment proses. Mode LAN mengizinkan hanya tiga origin frontend yang tepat: `http://localhost:5173`, `http://127.0.0.1:5173`, serta alamat IPv4 server pada port `5173`. Mode localhost mempertahankan dua origin lokal. `allow_credentials` tetap nonaktif sesuai perilaku backend; autentikasi admin menggunakan bearer token.

Jangan menaruh secret backend, password, atau token di variabel `VITE_*` karena nilainya dapat masuk ke bundle browser.

## 11. Pengujian koneksi

Pada komputer server:

```powershell
Get-NetTCPConnection -State Listen |
  Where-Object { $_.LocalPort -in 5173,8000 }
Invoke-WebRequest http://127.0.0.1:5173/
Invoke-WebRequest http://127.0.0.1:8000/api/health
```

Pada perangkat client Windows, ganti alamat berikut dengan IPv4 yang dicetak skrip:

```powershell
Test-NetConnection -ComputerName 192.168.1.252 -Port 5173
Test-NetConnection -ComputerName 192.168.1.252 -Port 8000
Invoke-WebRequest http://192.168.1.252:8000/api/health
```

`TcpTestSucceeded: True` menunjukkan koneksi TCP berhasil; health endpoint menguji HTTP API. CORS berlaku pada request browser, bukan pada `Test-NetConnection`.

## 12. Pemecahan masalah

### CORS error

- Pastikan memakai URL frontend yang dicetak skrip LAN, bukan IP/port yang berbeda.
- Restart frontend dan backend setelah perubahan IP; skrip menetapkan CORS saat proses backend dimulai.
- Pastikan origin browser persis sama dengan salah satu origin yang diizinkan, termasuk skema `http` dan port `5173`.
- Jangan menyelesaikan masalah dengan wildcard CORS atau mematikan CORS.

### Connection refused

- Jalankan `check_lan.bat`; pastikan kedua port menunjukkan `LISTENING`.
- Pastikan terminal server tidak menampilkan error startup.
- Jika Anda ingin mengosongkan port pilihan awal, periksa PID pemiliknya terlebih dahulu. Launcher memakai port alternatif dan tidak menghentikan proses yang tidak tercatat sebagai server project.

### Timeout

- Pastikan client dan server berada di jaringan yang sama dan bukan Wi-Fi guest/client-isolated.
- Pastikan profil Windows untuk adapter aktif adalah Private hanya pada jaringan yang tepercaya.
- Periksa firewall dan rule inbound Private terbatas seperti contoh di atas.
- Pastikan IPv4 belum berubah dan tidak ada VPN yang mengarahkan trafik ke interface lain.

### Port bentrok atau server tidak siap

Launcher mencoba port standar Vite `5173` dan FastAPI `8000`. Jika salah satu dipakai, launcher memilih port kosong berikutnya dan mencetak URL frontend/API yang harus dibuka. Port yang dipakai proses lain tidak dihentikan. Gunakan `check_lan.bat` untuk melihat port aktif dan PID pemilik bila dapat dibaca. Jika semua 100 port kandidat terpakai atau pemeriksaan health gagal, gunakan URL/error yang dicetak untuk diagnosis.

## 13. Menghentikan server

Jalankan `stop_lan.bat`. Skrip hanya menghentikan PID yang dicatat oleh launcher project, setelah mencocokkan path executable dan waktu mulai proses. Backend berjalan tanpa watcher reload agar proses yang dihentikan sama dengan proses yang diluncurkan; mulai ulang server setelah mengubah kode backend. Proses Node/Python lain tidak disentuh. Jika marker tertinggal setelah proses sudah berhenti, skrip hanya menghapus marker usang.

## 14. Kembali ke localhost

Hentikan server dengan `stop_lan.bat`, lalu jalankan `start_localhost.bat`. Mode localhost kembali menggunakan `127.0.0.1`, API `http://127.0.0.1:8000`, dan CORS localhost. Tidak diperlukan perubahan `.env` untuk berpindah mode.

## 15. Development dan production

Perubahan ini ditujukan untuk development lokal. `npm run build` tetap menghasilkan bundle produksi di `dist/`; `npm run preview` tetap mengikat ke localhost. Jangan menggunakan Vite development server atau Uvicorn development reload sebagai server publik/production. Deployment membutuhkan konfigurasi hosting, HTTPS, secrets, CORS, dan server produksi yang terpisah.

## 16. Catatan keamanan dan batas pengujian

- Windows Defender Firewall tidak dinonaktifkan atau diubah; tidak ada router/port forwarding/tunneling yang dikonfigurasi.
- Skrip LAN menolak profil jaringan selain Private. `0.0.0.0` tetap mendengarkan semua interface pada mesin; perlindungan inbound bergantung pada Windows Firewall dan kebijakan jaringan.
- Login admin dan bearer-token authorization tidak diubah. Gunakan password admin yang kuat; jangan bagikan `.env`.
- API dan halaman admin tidak menggunakan HTTPS di LAN. Gunakan hanya jaringan tepercaya, dan jangan mengirim kredensial melalui jaringan publik.
- Backend menjalankan inisialisasi/migrasi database yang sudah menjadi perilaku startup project. Skrip tidak mengubah skema atau database secara khusus untuk LAN; buat backup seperti workflow project sebelum menjalankan versi baru pada data penting.
- Pengujian dari perangkat client lain belum dilakukan. Periksa URL dan `Test-NetConnection` dari perangkat kedua setelah server LAN berhasil dijalankan.
