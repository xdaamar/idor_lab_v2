"""Isi halaman /materi — kurikulum IDOR v2 (Bahasa Indonesia, ramah untuk level SMK)."""

MATERI_HTML = r"""
<article class="doc">

<section id="tujuan">
<h2>1. Tujuan Sesi 2</h2>
<p>Di pertemuan pertama kita belajar bahwa mengganti angka pada URL bisa membuka data milik orang lain.
Sesi ini menaikkan level kemampuan kita: <b>kita akan memanipulasi request HTTP</b> — bukan cuma alamat URL,
tetapi juga <i>HTTP method</i>, <i>header</i>, <i>cookie</i>, dan <i>body JSON</i> — persis seperti yang dilakukan
seorang bug hunter dan penetration tester profesional di dunia industri.</p>
<div class="callout">
<b>Aturan main:</b> Seluruh pengujian dan latihan hanya dilakukan pada target lab <code>NusaMart</code> di jaringan kelas.
Mengeksploitasi sistem milik pihak lain tanpa izin tertulis adalah tindakan ilegal (melanggar UU ITE).
Dalam dunia profesional dan bug bounty, kita wajib selalu mematuhi <i>scope</i> dan <i>rules of engagement</i>.
</div>
<p>Kompetensi yang akan kamu kuasai setelah menyelesaikan lab ini:</p>
<ul>
<li>Memahami inti masalah IDOR (server mempercayai parameter input pengguna tanpa verifikasi kepemilikan objek).</li>
<li>Menemukan dan mengeksploitasi referensi objek tersembunyi: invoice, profil akun, API pesanan, hingga nested array JSON.</li>
<li>Menguasai alat uji <b>Mini Repeater</b> untuk menangkap, mengedit, dan mengulang request tanpa ribet sertifikat HTTPS.</li>
<li>Menulis laporan temuan kerentanan (vulnerability report) yang profesional dan terstruktur.</li>
</ul>
</section>

<section id="ulasan">
<h2>2. Ulasan Pertemuan 1</h2>
<p>Mari ingat kembali dua bentuk dasar IDOR yang sudah pernah kita bahas:</p>
<pre><code>GET /module1/card?uid=2      → ganti angka 2 jadi 1, berhasil membuka kartu admin
GET /module2/rapor/7         → ganti angka 7 jadi 1, berhasil melihat panel nilai siswa lain</code></pre>
<p>Akar masalahnya selalu sama: server menerima ID dari URL lalu langsung menjalankan query database
(misal: <code>SELECT * FROM data WHERE id = ?</code>) <b>tanpa memeriksa</b> apakah pengguna yang sedang login
benar-benar memiliki hak atas objek tersebut. Pengguna sudah berhasil <b>terautentikasi</b> (login sukses),
tetapi sistem lalai melakukan <b>otorisasi</b> (mengecek hak kepemilikan data).</p>
<div class="callout warn">
<b>Catatan penting:</b> Fitur login bukan jaminan keamanan! Halaman yang wajib login sekalipun tetap bisa rentan IDOR jika otorisasi di tingkat datanya diabaikan oleh programmer.
</div>
</section>

<section id="anatomi">
<h2>3. Anatomi Request yang Bisa Dimanipulasi</h2>
<p>Satu request HTTP memiliki beberapa komponen utama yang seluruhnya dapat kita analisis dan manipulasi melalui Mini Repeater:</p>
<table class="tbl">
<thead><tr><th>Bagian Request</th><th>Contoh Nyata</th><th>Jenis Celah IDOR</th></tr></thead>
<tbody>
<tr><td>Path URL</td><td><code>/invoice/5004</code></td><td>Path Parameter IDOR (paling sering ditemukan)</td></tr>
<tr><td>Query String</td><td><code>/akun?user_id=4</code></td><td>Query Parameter IDOR</td></tr>
<tr><td>Header HTTP</td><td><code>X-User-Id: 6</code></td><td>Header Trust IDOR (sering di API mobile/microservice)</td></tr>
<tr><td>Cookie</td><td><code>role=user</code> → <code>role=admin</code></td><td>Cookie / Session Tampering</td></tr>
<tr><td>Body JSON</td><td><code>{"order_id":1002,"items":[{"order_id":1004}]}</code></td><td>Nested Object IDOR</td></tr>
<tr><td>HTTP Method</td><td><code>GET</code> → <code>POST / PUT / DELETE</code></td><td>Method Tampering & Endpoint Bypass</td></tr>
</tbody></table>
<p>Bentuk request mentah (raw request) terlihat seperti di bawah ini:</p>
<pre><code>POST /api/v1/returns HTTP/1.1
Host: 10.0.2.15:8081
Cookie: session=ey...
Content-Type: application/json

{"order_id": 1002, "reason": "layar retak", "items": [{"order_id": 1004}]}</code></pre>
<p>Kode status HTTP (Status Code) penting yang wajib kamu pahami:</p>
<ul>
<li><b>200 OK</b> — Request berhasil diproses, periksa isi body respons untuk melihat data yang bocor.</li>
<li><b>302 Found / Redirect</b> — Pengalihan halaman (biasanya dialihkan ke form login jika belum autentikasi).</li>
<li><b>400 Bad Request</b> — Format data, parameter, atau header yang dikirim tidak sesuai / kurang.</li>
<li><b>401 Unauthorized</b> — Pengguna belum login atau token session tidak valid.</li>
<li><b>403 Forbidden</b> — Pengguna sudah login, namun akses ditolak oleh server (tanda adanya sistem otorisasi).</li>
<li><b>404 Not Found</b> — Objek atau endpoint yang dituju memang tidak ada di database.</li>
</ul>
</section>

<section id="konsep">
<h2>4. IDOR dan Broken Object Level Authorization (BOLA)</h2>
<p>Di dunia industri keamanan siber internasional (OWASP API Security Top 10), IDOR diklasifikasikan sebagai
<b>API1:2023 — Broken Object Level Authorization (BOLA)</b>. Ini menduduki peringkat #1 risiko keamanan API.</p>
<p>Bentuk referensi objek yang lazim dipakai aplikasi:</p>
<ul>
<li><b>Angka berurutan (Sequential Integer)</b>: <code>1001, 1002, 1003</code> — Sangat mudah ditebak dan dieksploitasi.</li>
<li><b>UUID / GUID</b>: <code>550e8400-e29b-41d4-a716-446655440000</code> — Sulit ditebak, tetapi <u>tetap rentan IDOR</u> jika UUID tersebut bocor di endpoint lain dan otorisasi di server tidak diterapkan.</li>
<li><b>Array / Objek Bersarang (Nested Objects)</b>: Objek utama dicek kepemilikannya, namun objek anak di dalam array lupa divalidasi.</li>
<li><b>Header Identitas Klien</b>: <code>X-User-Id</code> atau <code>X-Tenant-Id</code> yang dipercayai begitu saja oleh backend.</li>
</ul>
<div class="callout">
<b>Prinsip Berpikir Bug Hunter:</b> Setiap kali melihat ID atau referensi objek di URL, header, maupun JSON — tanyakan pada diri sendiri: <i>“Jika angka atau nilai ini saya ganti dengan milik orang lain, apakah server tetap melayani saya?”</i>
</div>
</section>

<section id="nyata">
<h2>5. Di Mana IDOR Sering Ditemukan di Dunia Nyata?</h2>
<ul>
<li><b>Unduhan Dokumen / PDF</b>: <code>/invoice/download/8812</code> atau struk transaksi yang memuat alamat dan nomor kontak pelanggan lain.</li>
<li><b>API Aplikasi Mobile</b>: Developer frontend mengirimkan header identitas buatan sendiri dan backend mempercayainya tanpa validasi session server.</li>
<li><b>Fitur Ekspor Laporan</b>: Fitur ekspor CSV / Excel di mana parameter filter user dapat dimanipulasi untuk mengunduh seluruh database.</li>
<li><b>Lampiran Tiket Support / Helpdesk</b>: URL lampiran file yang hanya memakai nomor urut (<code>/ticket/101/file/1</code>).</li>
<li><b>Operasi Pengembalian & Pembelian Kolektif</b>: Form input yang menerima banyak item sekaligus dalam satu transaksi.</li>
</ul>
</section>

<section id="tools">
<h2>6. Mengenal Tools: Mini Repeater</h2>
<p><b>Mini Repeater</b> adalah software reverse proxy lokal yang dilengkapi tampilan grafis (GUI) interaktif.
Fungsinya untuk menangkap, menginspeksi, mengedit, dan mengulang request HTTP tanpa memerlukan instalasi sertifikat HTTPS CA.</p>
<ol class="steps">
<li>Pastikan Mini Repeater berjalan di komputer lokal atau port 8081.</li>
<li>Isikan <b>Target URL</b> dengan alamat target lab (misal: <code>http://127.0.0.1:9000</code>), lalu klik <b>Connect</b>.</li>
<li>Buka browser ke alamat proxy: <code>http://IP-SERVER:8081</code>. Semua request akan otomatis tercatat di tab <b>History</b>.</li>
<li>Login ke target NusaMart menggunakan akun pengujian: <code>budi / nusa2026</code>.</li>
<li>Di tab <b>History</b>, klik kanan atau pilih request → klik <b>Kirim ke Repeater</b> → ubah path, header, atau body → klik <b>Send</b>. Amati perbedaannya pada panel response!</li>
<li>Kamu juga bisa mengaktifkan mode <b>Intercept</b> untuk menahan request secara langsung sebelum dikirimkan ke server.</li>
</ol>
<div class="callout">
<b>Alternatif:</b> Selain Mini Repeater, kamu juga dapat memanfaatkan fitur <i>Developer Tools (F12) → Network → Copy as cURL</i> pada browser untuk melakukan manipulasi request lewat terminal.
</div>
</section>

<section id="lab1">
<h2>7. LAB 1 — Audit Bersama: Invoice Toko (Praktik Bersama)</h2>
<p><b>Tingkat:</b> Pemula · <b>Poin Dasar:</b> 100 Poin · <b>Mode:</b> Praktik Bersama Mentor / Guru</p>
<p><b>Skenario:</b> Kita bertindak sebagai <b>Budi</b>, pengguna toko online NusaMart. Tim finance NusaMart menyimpan catatan rahasia internal pada dokumen invoice pembelian. Tugas kita bersama adalah membuktikan bahwa invoice milik pelanggan lain dapat diakses secara ilegal hanya dengan mengubah parameter pada URL.</p>
<ol class="steps">
<li>Login ke NusaMart dengan akun <code>budi / nusa2026</code>.</li>
<li>Buka menu <b>Pesanan</b> → klik <b>Detail</b> pada pesanan pertama milikmu → klik tombol <b>Lihat invoice</b>.</li>
<li>Perhatikan URL pada address bar: <code>/invoice/5001</code>. Catat bahwa pesanan #1001 memiliki invoice #5001.</li>
<li>Eksplorasi dengan menaikkan ID invoice (misal: ubah 5001 menjadi 5002, 5003, 5004) lewat address bar atau tab Repeater.</li>
<li>Temukan dokumen invoice milik Rina (ID <code>5004</code>). Perhatikan bagian catatan finance: terdapat teks flag rahasia <code>FLAG{...}</code>!</li>
<li>Salin flag tersebut dan submit di portal ini pada menu <b>Akun / Submit Flag</b> atau halaman LAB 1 untuk mendapatkan skor.</li>
</ol>
<div class="callout warn">
<b>Petunjuk Praktik Bersama:</b> Invoice <code>5004</code> bukan milik Budi. Kamu tidak perlu menebak password siapa pun, cukup ubah ID invoice pada URL!
</div>
<div class="callout">
<b>Tantangan Mandiri Berikutnya (LAB 2, 3, dan 4):</b><br>
Setelah memahami konsep dasar pada LAB 1 bersama mentor, silakan lanjutkan petualangan berburu celah secara mandiri melalui menu <b>Program &amp; Lab</b>. Kunci jawaban dan langkah POC resmi tersimpan dalam berkas teks di server instruktur.
</div>
</section>

<section id="mitigasi">
<h2>8. Cara Memperbaiki Kerentanan (Mitigasi)</h2>
<p>Sebagai pembela keamanan siber (defensive / developer), berikut langkah-langkah wajib untuk mencegah IDOR:</p>
<ul>
<li><b>Otorisasi Ketat di Tingkat Server:</b> Selalu validasi kepemilikan data pada setiap query database:<br>
<code>SELECT * FROM invoices WHERE id = ? AND user_id = current_user_id</code></li>
<li><b>Jangan Pernah Percayai Input Klien untuk Identitas:</b> Jangan mengambil data akun dari header kustom, query URL, atau body request yang dikirim browser/klien. Gunakan identitas yang tersimpan aman di session server atau token JWT yang tervalidasi.</li>
<li><b>Validasi Menyeluruh pada Array / Objek Bersarang:</b> Jika menerima array (seperti item retur atau item belanja), lakukan perulangan dan pastikan setiap ID anak di dalam array diverifikasi kepemilikannya.</li>
<li><b>Gunakan Indirect Reference Mapping:</b> Ganti ID asli database dengan token acak sementara per sesi pengguna (misal: ID 5001 dipetakan menjadi token acak <code>ref_8a7d</code> di memori server).</li>
<li><b>Automated Security Testing:</b> Buat unit test dan integration test otomatis yang menguji skenario negatif: “Pengguna A dilarang mengakses objek milik Pengguna B”.</li>
</ul>
</section>

<section id="laporan">
<h2>9. Format Laporan Temuan (Vulnerability Report)</h2>
<p>Hasil temuan bug hunter profesional dituangkan dalam laporan resmi yang rapi. Berikut contoh format standar industri:</p>
<pre><code>Judul     : IDOR pada GET /invoice/{id} Membocorkan Catatan Keuangan Pelanggan Lain
Severity  : High (Tinggi - Kebocoran Data Finansial & Privasi)
Endpoint  : http://target/invoice/5004
Langkah Reproduksi:
  1. Login ke aplikasi sebagai pembeli biasa (user: budi).
  2. Buka invoice milik sendiri pada URL /invoice/5001.
  3. Ubah nomor ID pada URL menjadi /invoice/5004.
  4. Server mengembalikan status 200 OK dan menampilkan invoice milik pengguna lain (Rina).
Dampak    : Setiap pengguna terdaftar dapat membaca dokumen transaksi dan catatan keuangan seluruh pembeli.
Bukti     : Teks flag FLAG{invoice_1004_bocor} berhasil ditemukan pada catatan internal.
Perbaikan : Tambahkan filter session user_id pada query database invoice di controller server.</code></pre>
</section>

<section id="etika">
<h2>10. Etika &amp; Hukum Keamanan Siber</h2>
<p>Kemampuan mengeksploitasi kerentanan adalah tanggung jawab besar. Mencoba teknik ini pada sistem milik instansi atau orang lain tanpa izin resmi adalah tindak pidana kejahatan siber yang diatur dalam <b>UU ITE Pasal 30 & 32</b> dengan ancaman pidana penjara dan denda miliaran rupiah.
Jadilah <i>White Hat Hacker</i> beretika: gunakan ilmu ini hanya untuk mengamankan sistem, mengikuti kompetisi resmi, atau program bug bounty yang legal.</p>
</section>

<section id="referensi">
<h2>11. Referensi Belajar Lanjutan</h2>
<ul>
<li><b>OWASP API Security Top 10</b> — Kategori API1:2023 Broken Object Level Authorization (BOLA).</li>
<li><b>PortSwigger Web Security Academy</b> — Lab gratis Insecure Direct Object References.</li>
<li><b>HackerOne Hacktivity</b> — Belajar dari ribuan laporan IDOR nyata yang telah diungkapkan ke publik.</li>
<li><b>Dokumentasi Mini Repeater</b> — Panduan lengkap penggunaan tool di folder <code>docs/</code>.</li>
</ul>
</section>

</article>"""
