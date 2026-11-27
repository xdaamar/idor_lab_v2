# Panduan Lengkap Mini Repeater

**Mini Repeater** adalah alat bantu praktikum keamanan siber untuk **melihat, memodifikasi, dan mengirim ulang request HTTP**.
Cara kerjanya mirip dengan Burp Suite, tetapi dirancang jauh lebih sederhana untuk pemula dan **tidak memerlukan instalasi sertifikat HTTPS CA**.

---

## 1. Konsep Kerja: Reverse Proxy (Tanpa Sertifikat)

Pada software proxy seperti Burp Suite, browser terhubung sebagai *Man-in-the-Middle* (MitM) HTTPS sehingga kita harus menginstal sertifikat CA ke dalam browser atau sistem operasi.

Mini Repeater menggunakan pendekatan **Reverse Proxy HTTP**:

```
[Browser Peserta]  --->  http://IP-SERVER:8081  --->  [Mini Repeater]  --->  http://127.0.0.1:9000 [Target NusaMart]
```

1. Browser hanya mengirim request HTTP biasa ke Mini Repeater di port `8081`.
2. Mini Repeater merekam seluruh isi request (Method, Path, Header, Body).
3. Mini Repeater meneruskan request tersebut ke aplikasi target di port `9000`.
4. Respons dari target diterima oleh Mini Repeater, dicatat, dan dikembalikan ke browser.

Semua header penting (seperti `Cookie`, `X-User-Id`, dan `Content-Type`) diteruskan secara utuh.

---

## 2. Cara Menjalankan

Jalankan perintah berikut di komputer yang memiliki tampilan desktop (GUI):

```bash
python3 tools/mini_repeater/mini_repeater.py
```
*(Atau gunakan shortcut: `python3 tools/mini_repeater.py`)*

Jendela aplikasi Mini Repeater terdiri dari:
- **Target URL**: Alamat aplikasi sasaran (default: `http://127.0.0.1:9000`).
- **Connect / Disconnect**: Tombol menyalakan/mematikan proxy di port `8081`.
- **Buka di Browser**: Pintasan untuk membuka browser ke alamat proxy.
- **Intercept**: Kotak centang untuk menahan request secara langsung.
- **Tab Navigasi**: Tab **History**, **Repeater**, dan **Panduan**.

---

## 3. Langkah Dasar Penggunaan

1. Pastikan target lab NusaMart sudah aktif di port `9000`.
2. Masukkan Target URL: `http://127.0.0.1:9000`, lalu klik **Connect**.
3. Buka browser dan akses alamat `http://localhost:8081` (atau `http://IP-SERVER:8081`).
4. Login ke NusaMart dengan akun uji: `budi / nusa2026`.
5. Navigasikan ke beberapa menu (Pesanan, Akun, Invoice).
6. Kembali ke Mini Repeater dan buka tab **History**. Semua request kamu sudah terekam rapi!

---

## 4. Fitur History

Tab History menampilkan seluruh riwayat request yang melewati proxy:
- **Pilih Request**: Klik salah satu baris untuk melihat **Raw Request** (kiri) dan **Response** (kanan).
- **Kirim ke Repeater**: Klik tombol ini untuk menduplikasi request ke tab Repeater agar bisa dimanipulasi.
- **Export JSON**: Menyimpan rekaman riwayat pengujian sebagai berkas bukti laporan bug bounty.
- **Hapus**: Membersihkan riwayat agar pengujian berikutnya lebih fokus.

---

## 5. Fitur Repeater (Inti Manipulasi Request)

Repeater memungkinkan kamu mengubah bagian apa pun dari request dan mengirimkannya berulang-ulang tanpa harus mengklik tombol di browser:

1. Pilih request dari History, klik **Kirim ke Repeater**.
2. Modifikasi bagian yang ingin diuji:
   - **Method**: Ganti `GET` menjadi `POST`, `PUT`, atau `DELETE`.
   - **Path**: Ubah ID, misal `/invoice/5001` menjadi `/invoice/5004`.
   - **Headers**: Tambahkan atau ubah header, misal `X-User-Id: 6`.
   - **Body JSON**: Ubah parameter objek atau array, misal `{"order_id": 1004}`.
3. Klik **Send**. Hasil respons langsung muncul di panel sebelah kanan!

---

## 6. Fitur Intercept (Menahan Request Langsung)

Jika kamu ingin memeriksa dan mengubah data sebelum browser sempat mengirimkannya ke server:
1. Centang opsi **Intercept** di toolbar atas.
2. Lakukan klik atau pengiriman form di browser.
3. Browser akan menunggu (loading), dan pop-up dialog Intercept akan muncul di layar.
4. Edit teks request secara langsung, lalu:
   - Klik **Forward** untuk meneruskan request hasil modifikasimu.
   - Klik **Drop** untuk membatalkan request.
5. Setelah selesai, hilangkan centang **Intercept** agar browsing normal kembali.

---

## 7. Tips Menghadapi Masalah (Troubleshooting)

| Gejala Masalah | Penyebab & Solusi |
|---|---|
| `Port 8081 tidak bisa dipakai` | Port masih digunakan proses lama. Matikan proses dengan perintah: `fuser -k 8081/tcp`. |
| Browser menampilkan *Connection Refused* | Pastikan tombol **Connect** sudah diklik di Mini Repeater dan aplikasi masih menyala. |
| Respons kosong atau kode status `502` | Web target (NusaMart) mati atau belum dijalankan. Jalankan `python3 target/app.py`. |
| Gagal login di web target | Hapus cookie pada browser kamu, lalu login ulang secara konsisten melalui port `8081`. |
| Error `no display name` saat start | Mini Repeater GUI memerlukan sesi desktop Kali (X11). Jika lewat SSH, jalankan langsung di desktop atau gunakan mode headless. |
