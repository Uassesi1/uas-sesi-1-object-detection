# Ujian Akhir Semester (UAS) — Sesi 1: Implementasi Edge AI Deteksi Objek & Dashboard Cloud

**Waktu Pengerjaan:** 1 Hari (Perorangan)  
**Target Pengumpulan:** Link Repository GitHub \+ Laporan Teknis (PDF)

---

## 1\. Latar Belakang & Tugas&nbsp;

Kamu diminta membangun sistem **Deteksi Objek berbasis Edge AI** dengan arsitektur *Hybrid Cloud–Edge* berstandar produksi agar bisa diakses pengguna dari HP tanpa perlu menyalakan VPN:

- **NVIDIA Jetson AGX Xavier (`aarch64`)** di laboratorium berperan sebagai **Edge AI Server** yang menjalankan model deteksi objek (**ONNX Runtime / OpenCV**) untuk mendeteksi objek pada foto yang dikirim, menghitung waktu inferensinya (`ms`), serta menyimpan riwayat statistik deteksi secara persisten.  
- **Microsoft Azure VPS (`x86_64`)** berperan sebagai **Dashboard Web Publik** berprotokol **HTTPS** yang menerima unggahan foto dari pengguna, meneruskannya ke Jetson melalui jaringan VPN privat dengan menyisipkan token otorisasi internal, lalu menampilkan gambar hasil deteksi beserta statistiknya.

Repository *starter* ini hanya berisi kode aplikasi mentah dan model AI-nya—tanpa `Dockerfile`, `docker-compose.yml`, konfigurasi Nginx, maupun `.env`. Baca dulu kode aplikasinya untuk mengetahui port, *endpoint*, dan variabel lingkungan yang dibutuhkan, lalu bangun seluruh infrastrukturnya dari nol.

### Struktur Folder Starter

```text
├── edge-ai/
│   ├── app.py
│   ├── detector.py
│   ├── requirements.txt
│   └── models/
│       ├── download_model.py
│       └── yolov8n.onnx
└── dashboard/
    ├── app.py
    ├── requirements.txt
    └── templates/
        └── index.html
```

---

## 2\. Target Infrastruktur yang Wajib Dicapai

1. **Inisialisasi Bersih Jetson dari Nol (Tanpa Flashing) & Manajemen Memori Cloud:**

   - Tanpa melakukan *flashing* ulang OS, akses unit Jetson secara *headless* melalui akun lab dasar, lalu lakukan **pembersihan awal (*clean-slate reset*)** dari sisa sesi sebelumnya: hentikan & hapus seluruh *container*/volume Docker lama, reset aturan UFW ke kondisi awal, dan pastikan VPN Tailscale sebelumnya sudah *logout*. Setelah bersih, buat akun pengguna baru **`uas-NIM`** (masukkan ke grup `sudo` dan `docker`), lalu kerjakan seluruh konfigurasi berikutnya menggunakan akun **`uas-NIM`** tersebut.
   - Pada VM Azure (yang hanya memiliki RAM 1 GiB), buat dan aktifkan **Linux Swap minimal 2 GB secara permanen** agar tetap aktif setelah VM di-*reboot* dan mencegah sistem kehabisan memori.
2. **Keamanan Berlapis (*Zero-Trust* & *Hardening*):**

   - Matikan login SSH memakai *password* serta matikan login `root` di kedua server (hanya autentikasi *SSH Key* yang boleh diterima; pada Jetson gunakan file konfigurasi *drop-in* seperti `/etc/ssh/sshd_config.d/99-uas.conf` agar mudah dipulihkan di akhir sesi).
   - Amankan domain publik Azure (`uas-nim.<region>.cloudapp.azure.com`) menggunakan **HTTPS (`443/tcp`)** dengan sertifikat SSL *self-signed*, dan atur agar setiap akses ke `http://` (port `80`) otomatis dialihkan (`301 Redirect`) ke `https://`.  
   - *Firewall* di Azure (NSG & OS) hanya boleh membuka port SSH, HTTP, dan HTTPS.  
   - *Firewall* di **Jetson** wajib menerapkan aturan ketat per-IP: trafik HTTP ke Jetson **hanya boleh diizinkan masuk dari alamat IP VPN milik VM Azure saja** (akses HTTP langsung ke Jetson dari perangkat lain di VPN yang sama harus ditolak\!). Port aplikasi *backend* di kedua server sama sekali tidak boleh terekspos keluar *container*.  
   - Konfigurasikan Nginx di Azure agar menyisipkan *secret header* internal (`X-Edge-Token`) yang cocok dengan nilai pada `.env` di Jetson sehingga *request* tanpa token ditolak oleh aplikasi Edge.  
3. **Standar Produksi Container & Persistensi:**

   - Semua *container* dibangun dari satu repository GitHub hasil *fork* milikmu. Di dalam `Dockerfile`, aplikasi Python wajib dijalankan menggunakan *production server* (bukan *development server* bawaan) dan berjalan sebagai **user non-root** di dalam *container*.  
   - Pasang konfigurasi *healthcheck* pada *container* aplikasi, pastikan riwayat statistik deteksi di Jetson tersimpan secara persisten, tambahkan *header* publik **`X-UAS-Student: Nama Lengkap - NIM`**, serta pastikan server sanggup menerima unggahan foto minimal **5 MB**.  
   - Seluruh layanan wajib otomatis pulih saat proses dimatikan paksa maupun setelah perangkat di-*reboot*. File `.env`, sertifikat/private key SSL, dan folder data lokal dilarang keras masuk ke GitHub.  
4. **Penghematan Sumber Daya & Pemulihan Unit Lab di Akhir Sesi:**

   - Setelah seluruh pengujian dan pengambilan bukti selesai: hentikan VM Azure hingga berstatus *deallocated*; sedangkan pada Jetson, hentikan *container* Docker milikmu, hapus file *drop-in* *hardening* SSH (`/etc/ssh/sshd_config.d/99-uas.conf`) lalu *reload* layanan `ssh`, reset UFW agar akses SSH LAN akun lab dasar kembali terbuka untuk sesi berikutnya, serta *logout* VPN Tailscale.

---

## 3\. Pengujian & Bukti yang Harus Disajikan di Laporan

Sajikan bukti (*screenshot* beserta analisis teknisnya) untuk seluruh skenario berikut:

1. **Setup Bersih Jetson (`uas-NIM`), Swap Cloud, & SSH Hardening:** Bukti pembersihan awal Jetson (Docker, UFW, dan Tailscale bersih) serta pembuatan/penggunaan akun `uas-NIM` (`id uas-NIM` & `whoami`), bukti Swap 2 GB aktif permanen di Azure (`free -h` & `/etc/fstab`), bukti *container* berjalan sebagai *user non-root*, serta bukti login SSH memakai *password* ditolak di kedua server.
2. **HTTPS Redirect & Deteksi Objek Publik (\> 2 MB):** Bukti akses `http://` otomatis dialihkan ke `https://` beserta `X-UAS-Student` di *header*, lalu unggah foto **\> 2 MB** dari HP (kuota seluler, tanpa VPN) ke `https://uas-nim.<region>.cloudapp.azure.com/` hingga tampil gambar hasil deteksi objek dari Jetson (`aarch64`, kernel `tegra`) dan waktu inferensinya (`ms`).  
3. **Uji Zero-Trust Firewall & Token Internal:** Buktikan akses HTTP ke IP VPN Jetson dari **Azure berhasil (`200 OK`)**, sedangkan akses HTTP langsung ke IP VPN Jetson dari **laptop kamu ditolak oleh *firewall* Jetson**, serta buktikan port *backend* tertutup di kedua server.  
4. **Uji Ketahanan (*Crash* & *Reboot*):** Matikan paksa proses aplikasi di Jetson lalu lanjutkan dengan *reboot* unit Jetson—buktikan *container* kembali `healthy` secara otomatis **dan riwayat statistik deteksi sebelumnya tidak hilang**.  
5. **Eksperimen Performa AI & Mode Daya:** Bandingkan waktu inferensi (`ms`), jumlah *core* CPU aktif, suhu, dan daya Jetson pada mode daya bawaan vs mode performa penuh untuk foto yang sama.  
6. **Penutupan & Reset Lab:** Bukti Azure VM berstatus *deallocated*, serta pada Jetson bukti VPN sudah di-*logout* dan akses SSH dasar / UFW telah direset untuk sesi berikutnya.

---

## 4\. Pertanyaan Analisis (Wajib Dijawab di Akhir Laporan)

1. Mengapa menjalankan proses di dalam *container* Docker sebagai `root` berbahaya di lingkungan produksi, dan masalah *permission* apa yang biasanya muncul saat memetakan *volume* ke *container* yang memakai *user non-root*?  
2. Jika pengguna membuka `https://uas-nim...` lalu saat mengunggah foto muncul **`502 Bad Gateway`**, **`504 Gateway Timeout`**, atau **`413 Request Entity Too Large`**, jelaskan perbedaan penyebab ketiga kode error tersebut dan cara melacaknya\!  
3. Berdasarkan angka waktu inferensi (`ms`), suhu, dan konsumsi daya dari eksperimenmu, mode daya mana yang paling tepat untuk operasional lapangan 24 jam nonstop? Jelaskan alasannya.

---

## 5\. Bobot Penilaian & Pengumpulan

- **Hardening Infrastruktur (Setup Bersih `uas-NIM`, Swap, Non-Root Docker, SSH, HTTPS Redirect, Zero-Trust Firewall):** 35%
- **Integrasi Edge AI Deteksi Objek ↔ Dashboard Azure (Upload \> 2 MB & Validasi Token):** 30%  
- **Uji Ketahanan (*Crash*, *Reboot*, Persistensi Volume, Healthcheck) & Eksperimen Mode Daya:** 20%  
- **Kedalaman Analisis Laporan, Jawaban 3 Pertanyaan, & Penutupan Wajib (*Deallocate* & *Logout*):** 15%

Kumpulkan laporan dalam format **PDF** (cantumkan link repo GitHub di halaman awal) ke Google Drive menggunakan akun students UNNES pada folder **`UAS_Sesi1_NIM_Nama Lengkap`** maksimal **1 hari** setelah sesi dimulai.