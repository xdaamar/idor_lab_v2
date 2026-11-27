# Panduan Peserta — 4 Lab IDOR v2

Selamat datang di Program Pengujian Keamanan **NusaMart Bug Bounty (IDOR Lab v2)**!
Panduan ini dirancang untuk memandu alur praktikmu: mulai dari pendaftaran, eksplorasi celah, manipulasi request, hingga pengiriman flag.

---

## 1. Alur Utama Praktikum

```
1. Daftar Akun di Portal (:5000)
2. Pelajari Konsep & Materi IDOR
3. Praktik Terbimbing LAB 1 bersama Mentor
4. Eksplorasi Mandiri LAB 2, 3, dan 4
5. Submit Flag di Menu 'Akun Saya'
6. Cek Perolehan Poin di Leaderboard
```

---

## 2. Alamat Layanan Lab

| Layanan | Alamat URL | Keterangan |
|---|---|---|
| **Portal Peserta** | `http://IP-SERVER:5000` | Materi, Submit Flag, dan Leaderboard Realtime |
| **Toko NusaMart (Target)** | `http://IP-SERVER:9000` | Web e-commerce yang menjadi target audit keamanan |
| **Mini Repeater (Proxy)** | `http://IP-SERVER:8081` | Web proxy untuk analisis & manipulasi request |

> **Kredensial Login Target NusaMart:**
> - Username: `budi` | Password: `nusa2026` (Akun pengujian utama)
> - Akun Portal Peserta: Silakan klik menu **Daftar** di portal untuk membuat akun pribadimu.

---

## 3. Rincian 4 Lab Praktik

### LAB 1 — Audit Bersama: Invoice Toko (Praktik Bersama Mentor)
- **Fokus:** IDOR pada parameter path URL.
- **Tujuan:** Membuktikan invoice rahasia milik pembeli lain dapat dibaca tanpa izin.
- **Langkah Ringkas:**
  1. Login ke target NusaMart sebagai `budi`.
  2. Buka menu **Pesanan** → klik **Detail** → klik tombol **Lihat invoice**.
  3. Perhatikan nomor invoice pada URL: `/invoice/5001`.
  4. Ganti nomor pada URL menjadi `/invoice/5004` (bisa lewat browser atau Repeater).
  5. Temukan baris `FLAG{...}` pada catatan internal finance, lalu submit di menu Akun!

---

### LAB 2 — Ulasan + IDOR Dasar (Praktik Mandiri)
- **Fokus:** IDOR pada parameter query string profil pengguna.
- **Tujuan:** Menemukan catatan rahasia dengan mengubah ID user di URL.
- **Langkah Ringkas:**
  1. Akses menu **Akun** setelah login. URL akan memuat query parameter `?user_id=2`.
  2. Lakukan *enumerasi* (mencoba nomor berurutan dari 1 sampai 6).
  3. Salah satu profil pengguna memuat catatan internal rahasia berisi flag.
  4. Salin flag dan submit ke portal penilaian.

---

### LAB 3 — Manipulasi Request API (Praktik Mandiri)
- **Fokus:** Manipulasi header identitas (`X-User-Id`) pada request API backend.
- **Tujuan:** Membaca data pesanan rahasia melalui API yang mempercayai header klien.
- **Langkah Ringkas:**
  1. Buka Mini Repeater dan pastikan riwayat request terekam.
  2. Di tab Repeater, siapkan request ke endpoint: `GET /api/v1/orders`.
  3. Tambahkan header identitas: `X-User-Id: <angka_id>` (coba ID 1 sampai 6).
  4. Temukan pesanan dengan `gift_note` yang memuat flag rahasia.

---

### LAB 4 — Rantai Logika: Nested Object (Tantangan Utama)
- **Fokus:** Otorisasi objek bersarang (*nested array JSON*).
- **Tujuan:** Mengeksploitasi fitur pengembalian barang (*returns*) di mana objek anak tidak diverifikasi pemiliknya.
- **Langkah Ringkas:**
  1. Buka menu **Pengembalian** di NusaMart, pilih pesanan sah milik Budi (misal #1002), lalu kirim formulir.
  2. Di Mini Repeater, salin request `POST /api/v1/returns` ke tab Repeater.
  3. Perhatikan struktur body JSON: biarkan `order_id` utama tetap `1002`, tetapi ubah `order_id` pada array anak `items[0].order_id` menjadi `1004`.
  4. Kirim request dan periksa respons: field `catatan_gudang` akan membocorkan flag!

---

## 4. Cara Submit Flag & Sistem Poin

1. Setiap kali menemukan flag berformat `FLAG{...}`, buka menu **Akun Saya** di portal (`:5000/akun`).
2. Pada **Menu Submit Flag Terpusat**:
   - Pilih nama lab yang sesuai pada dropdown.
   - Masukkan kode flag secara lengkap.
   - Klik **Kirim Flag & Catat Skor**.
3. **Konfigurasi Skor Dinamis:**
   - Solver pertama mendapatkan skor penuh: LAB 1 (100 pts), LAB 2 (200 pts), LAB 3 (300 pts), LAB 4 (500 pts).
   - Solver berikutnya mendapat 80% dari poin solver sebelumnya (sistem dynamic scoring kompetitif).
   - Skor langsung tercatat di **Leaderboard Realtime**!

---

## 5. Jika Mengalami Kendala (Tips Belajar)
- Manfaatkan fitur **Hint** bertingkat di halaman detail masing-masing lab jika kamu mengalami kebuntuan.
- Periksa kode status HTTP di Mini Repeater: status `400` berarti ada header/parameter yang kurang, status `403` berarti ada proteksi yang menolak aksesmu.
- Diskusikan pola dan logika temuan dengan teman dan instruktur kelas.
