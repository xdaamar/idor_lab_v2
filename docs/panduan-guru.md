# Panduan Instruktur / Guru — Sesi Pembelajaran IDOR v2

**Materi:** Insecure Direct Object Reference (IDOR) & Broken Object Level Authorization (BOLA)  
**Tingkat:** SMK Jurusan TKJ / RPL / SIJA  
**Estimasi Waktu:** 90 Menit  
**Prasyarat:** Pemahaman dasar HTTP (Request, Response, URL) dan konsep autentikasi login.

---

## 1. Tujuan Pembelajaran

Setelah mengikuti praktikum ini, peserta didik diharapkan mampu:
1. Menjelaskan perbedaan mendasar antara **Autentikasi** (siapa yang mengakses) dan **Otorisasi** (apa hak aksesnya).
2. Memahami mekanisme kerja HTTP request melalui analisis raw data (Method, Path, Header, Body JSON).
3. Melakukan identifikasi celah IDOR pada berbagai titik input aplikasi menggunakan **Mini Repeater**.
4. Melakukan perbaikan (mitigasi) kode program di sisi backend agar kebal terhadap IDOR.

---

## 2. Persiapan Sebelum Kelas (10 Menit)

1. Jalankan script setup otomatis satu file:
   ```bash
   cd idor_lab_v2
   python3 setup_lab.py
   ```
   *Script ini secara otomatis memeriksa dependensi, menyiapkan database, dan menjalankan seluruh layanan.*

2. Catat alamat IP komputer server/lab (misal `192.168.1.50`):
   - Portal Peserta: `http://192.168.1.50:5000`
   - Target NusaMart: `http://192.168.1.50:9000`
   - Mini Repeater: `http://192.168.1.50:8081`

3. Minta peserta membuka browser ke Portal Peserta (`:5000`) dan mendaftarkan akun masing-masing melalui menu **Daftar**.

4. **Reset Data (Jika Dibutuhkan):**
   ```bash
   python3 setup_lab.py --reset
   ```

---

## 3. Rencana Alokasi Waktu (90 Menit)

| Alokasi | Aktivitas | Deskripsi |
|---|---|---|
| **00 - 15 Menit** | Pengantar & Ulasan Konsep | Review singkat pertemuan sebelumnya (`?uid=1`), pengenalan BOLA (OWASP Top 10 API). |
| **15 - 30 Menit** | Pengenalan Mini Repeater | Cara membaca raw HTTP request, perbedaan browser biasa vs proxy tool. |
| **30 - 45 Menit** | **LAB 1 (Praktik Bersama)** | Mentor memandu step-by-step: membaca invoice orang lain melalui path URL (`/invoice/5004`). Peserta mencoba bersama dan submit flag pertama. |
| **45 - 75 Menit** | **LAB 2, 3, dan 4 (Mandiri)** | Peserta berburu flag secara mandiri dengan kompetisi dynamic scoring di Leaderboard realtime. |
| **75 - 90 Menit** | Evaluasi, Mitigasi & Etika | Menampilkan rekap nilai di `/guru/nilai`, membahas mitigasi kode di server, serta penekanan etika UU ITE. |

---

## 4. Kunci Jawaban & Panduan Teknis Instruktur (Offline Only)

Langkah detail eksploitasi (Proof of Concept) sengaja disimpan dalam berkas teks terpisah di folder `poc/` agar **tidak dapat diakses oleh siswa melalui jaringan**:

- `poc/poc_lab2.txt` : POC LAB 2 (Query parameter `?user_id=4`)
- `poc/poc_lab3.txt` : POC LAB 3 (Header injection `X-User-Id: 6`)
- `poc/poc_lab4.txt` : POC LAB 4 (Nested JSON array `items[0].order_id = 1004`)

**Ringkasan Kunci Flag:**
| Lab | Endpoint Target | Trik Eksploitasi Kunci | Flag |
|---|---|---|---|
| **LAB 1** | `GET /invoice/5004` | Naikkan ID invoice dari 5001 ke 5004 | `FLAG{invoice_1004_bocor}` |
| **LAB 2** | `GET /akun?user_id=4` | Enumerasi query string, temukan profil Rina | `FLAG{profil_query_id_tanpa_cek}` |
| **LAB 3** | `GET /api/v1/orders` | Tambahkan header HTTP `X-User-Id: 6` | `FLAG{header_user_id_dipercaya}` |
| **LAB 4** | `POST /api/v1/returns` | Ganti `items[0].order_id` ke 1004, induk tetap 1002 | `FLAG{items_nested_tanpa_owner}` |

---

## 5. Sistem Penilaian & Monitoring Real-Time

- **Scoreboard Otomatis:** Setiap kali siswa mengirimkan flag, sistem memvalidasi kecocokan flag menggunakan secure hash compare.
- **Dynamic Scoring:** Solver ke-*n* mendapatkan poin menurun secara otomatis untuk memicu antusiasme kompetisi.
- **Halaman Monitoring Guru:** Akses `http://127.0.0.1:5000/guru/nilai` langsung dari browser komputer server untuk melihat rekap nilai per lab dan mengunduh format CSV nilai kelas.
