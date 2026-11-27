# IDOR LAB V2 — NusaMart Bug Bounty Platform

Selamat datang di **IDOR Lab v2 (NusaMart Bug Bounty)**!
Repositori ini merupakan laboratorium praktikum keamanan siber interaktif yang dirancang khusus untuk siswa SMK (TKJ / RPL / SIJA), mahasiswa, dan pemula di bidang *Web Application Security*.

Materi fokus pada **Insecure Direct Object Reference (IDOR)** dan **Broken Object Level Authorization (BOLA)** melalui manipulasi request HTTP (Path, Query Parameter, Header identitas, dan Nested Body JSON) tanpa kerumitan instalasi sertifikat HTTPS.

---

## 💡 Apa itu IDOR? (Analogi Sederhana untuk SMK)

> **Analogi Paket Ekspedisi:**  
> Bayangkan kamu datang ke kantor ekspedisi untuk mengambil paket. Kamu hanya menyebutkan nomor resi `5001`. Petugas menyerahkan paket tersebut.  
> Lalu kamu penasaran dan menyebut nomor resi `5004` milik orang lain. Jika petugas langsung memberikan paket orang lain tersebut kepadamu **tanpa memeriksa KTP atau identitas asli**, maka sistem kantor ekspedisi tersebut memiliki kelemahan **IDOR**!
>
> Di dunia web, aplikasi sering kali mengambil data dari database hanya berdasarkan ID yang dikirim oleh pengguna di URL atau HTTP request, tanpa memeriksa apakah pengguna yang sedang login benar-benar berhak atas data tersebut.

---

## 📁 Struktur Folder Proyek

```
idor_lab_v2/
├── setup_lab.py             # Script setup otomatis satu file (cek dependensi, DB & jalankan lab)
├── start.sh                 # Script bash launcher alternatif
├── platform/                # Portal Peserta & Penilaian (Flask - Port 5000)
│   ├── app.py               # Aplikasi portal (auth, akun, materi, submit flag, scoreboard)
│   ├── db.py                # Koneksi database (SQLite otomatis fallback / MySQL)
│   └── materi.py            # Modul materi kurikulum IDOR ramah SMK
├── target/                  # Web Target NusaMart E-Commerce (Flask - Port 9000)
│   └── app.py               # Aplikasi target belanja online sengaja dibuat rentan
├── tools/                   # Alat bantu pengujian
│   ├── mini_repeater.py     # Wrapper launcher Mini Repeater
│   └── mini_repeater/       # Tool HTTP Reverse Proxy & Request Tampering (Port 8081)
│       ├── mini_repeater.py # Source code GUI tool Mini Repeater
│       └── README.md        # Dokumentasi lengkap Mini Repeater
├── poc/                     # Berkas Proof-of-Concept (POC) Teknis Instruktur (Offline Only)
│   ├── README.txt           # Petunjuk kerahasiaan & pencegahan akses jaringan
│   ├── poc_lab2.txt         # POC eksploitasi LAB 2 (Query parameter IDOR)
│   ├── poc_lab3.txt         # POC eksploitasi LAB 3 (Header trust API IDOR)
│   └── poc_lab4.txt         # POC eksploitasi LAB 4 (Nested JSON object IDOR)
├── docs/                    # Dokumentasi panduan lengkap
│   ├── panduan-siswa.md     # Panduan alur praktikum untuk peserta
│   ├── panduan-guru.md      # Panduan skenario mengajar 90 menit & rubrik instruktur
│   └── panduan-mini-repeater.md # Panduan pemakaian tool proxy & intercept
├── sql/                     # Skema database SQLite dan MySQL
├── flags.py                 # Konfigurasi kunci flag sistem
└── data/                    # Penyimpanan database lokal SQLite (dibuat otomatis)
```

---

## 🚀 Cara Menjalankan Lab (Paling Cepat & Otomatis)

Kamu cukup menjalankan **1 file script Python**:

```bash
cd idor_lab_v2
python3 setup_lab.py
```

Script `setup_lab.py` akan otomatis:
1. Memeriksa dan memasang dependensi (`flask`, `requests`, `urllib3`).
2. Menyiapkan database portal dan toko NusaMart.
3. Menjalankan Target NusaMart (:9000), Portal Peserta (:5000), dan Mini Repeater (:8081).
4. Mendeteksi IP jaringan lokal dan menampilkan URL yang siap diakses seluruh peserta.

*Ingin opsi lain? Kamu juga bisa memakai `./start.sh`.*

---

## 🌐 Daftar Layanan & Kredensial

| Layanan | Alamat Akses | Keterangan |
|---|---|---|
| **Portal Peserta** | `http://IP-KOMPUTER:5000` | Tempat membaca materi, memantau akun, submit flag, dan melihat leaderboard realtime. |
| **Toko NusaMart (Target)** | `http://IP-KOMPUTER:9000` | Web toko online target pengujian kerentanan. |
| **Mini Repeater (Proxy)** | `http://IP-KOMPUTER:8081` | Tool proxy lokal di browser untuk memanipulasi request. |

**Kredensial Akun Target NusaMart:**
- Username: `budi` | Password: `nusa2026` *(Akun utama yang digunakan peserta)*
- Username: `rina` | Password: `nusa2026` *(Akun korban)*
- Username: `siti` | Password: `nusa2026`
- Username: `dewi` | Password: `nusa2026`

**Akun Portal Peserta:**
Setiap peserta cukup membuka portal (`:5000`) lalu memilih menu **Daftar** untuk membuat akun pribadi. Nama dan kelas akan langsung terhubung ke Scoreboard Real-Time.

---

## 🎯 4 Tantangan Lab

1. **LAB 1 — Audit Bersama: Invoice Toko (Praktik Terbimbing)**
   - *Target:* `GET /invoice/<id>`
   - *Misi:* Menemukan celah path parameter IDOR untuk membuka dokumen invoice finance pelanggan lain. Dipandu bersama guru/mentor di materi.
2. **LAB 2 — Ulasan + IDOR Dasar (Praktik Mandiri)**
   - *Target:* `GET /akun?user_id=<id>`
   - *Misi:* Melakukan enumerasi parameter query profil akun untuk menemukan catatan internal rahasia.
3. **LAB 3 — Manipulasi Request API (Praktik Mandiri)**
   - *Target:* `GET /api/v1/orders` dengan manipulasi HTTP header
   - *Misi:* Memanfaatkan kesalahan backend yang mempercayai header `X-User-Id` kiriman klien.
4. **LAB 4 — Rantai Logika: Nested Object (Tantangan Utama)**
   - *Target:* `POST /api/v1/returns` dengan manipulasi payload JSON
   - *Misi:* Mengelabui validasi otorisasi yang hanya memeriksa objek induk, tetapi melupakan array item bersarang (`items[]`).

---

## 🚩 Menu Submit Flag & Scoreboard Real-Time

Di dalam portal peserta, tersedia menu khusus **Akun Saya**:
- Peserta dapat memilih target Lab dan mengirimkan flag `FLAG{...}` secara langsung.
- Sistem menerapkan **Dynamic Scoring**: solver pertama mendapat poin penuh (100, 200, 300, 500 pts), dan solver berikutnya mendapat poin yang menyesuaikan secara kompetitif.
- Halaman **Leaderboard** diperbarui secara otomatis setiap beberapa detik secara *real-time* tanpa perlu me-refresh browser.
- Instruktur dapat memantau seluruh nilai kelas melalui halaman rahasia `http://127.0.0.1:5000/guru/nilai` dan mengunduh rekapan format CSV.

---

## 🔒 Catatan Keamanan Berkas POC (Proof of Concept)

Langkah detail (POC) untuk LAB 2, LAB 3, dan LAB 4 **sengaja disimpan dalam berkas teks (.txt) lokal di folder `poc/`** dan **tidak dapat diakses melalui web/IP jaringan**.  
Hal ini memastikan peserta melakukan pencarian celah secara mandiri dan mengasah kemampuan *problem-solving* mereka tanpa bisa mengintip jawaban dari browser.

---

## 🔗 Repositori Terkait

- **Mini Repeater (Standalone Tool):** [https://github.com/xdaamar/mini_repeater.git](https://github.com/xdaamar/mini_repeater.git)
- **IDOR Lab v2 (Main Project):** [https://github.com/xdaamar/idor_lab_v2.git](https://github.com/xdaamar/idor_lab_v2.git)

---

## ⚖️ Etika & Aspek Hukum

Lab ini dibangun semata-mata untuk tujuan pendidikan dan pelatihan resmi. Seluruh data (nama pelanggan, produk, transaksi) adalah fiktif. Dilarang keras mempraktikkan teknik manipulasi request ini terhadap sistem online milik siapa pun tanpa izin tertulis resmi karena melanggar ketentuan **UU ITE**.
