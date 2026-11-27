#!/usr/bin/env python3
"""
NusaMart — target lab IDOR v2 (e-commerce simulasi).
Jalankan:  python3 target/app.py          (default http://0.0.0.0:9000)
Opsional:  PORT=9000 PLATFORM_URL=http://127.0.0.1:5000 python3 target/app.py

Semua data lab disimpan di data/nusamart.db (SQLite, dibuat otomatis).
Flag diambil dari flags.py di root folder idor_lab_v2.
"""
import os
import sqlite3
import sys
from datetime import datetime

from flask import (Flask, g, redirect, request, session, url_for, abort,
                   Response, jsonify)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from flags import FLAGS  # noqa: E402

DB_PATH = os.path.join(ROOT, "data", "nusamart.db")
PLATFORM_URL = os.environ.get("PLATFORM_URL", "http://127.0.0.1:5000")

app = Flask(__name__)
app.secret_key = "nusamart_lab_v2_rahasia_kelas"


# ---------------------------------------------------------------- database
def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT,
  full_name TEXT, email TEXT, phone TEXT, role TEXT, kota TEXT,
  catatan_internal TEXT
);
CREATE TABLE IF NOT EXISTS orders (
  id INTEGER PRIMARY KEY, kode TEXT, user_id INTEGER, store_id INTEGER,
  total INTEGER, status TEXT, item_name TEXT, qty INTEGER, address TEXT,
  gift_note TEXT, gudang_note TEXT, created_at TEXT
);
CREATE TABLE IF NOT EXISTS invoices (
  id INTEGER PRIMARY KEY, order_id INTEGER, number TEXT, issued_at TEXT,
  internal_note TEXT
);
CREATE TABLE IF NOT EXISTS shipments (
  id INTEGER PRIMARY KEY, order_id INTEGER, tracking TEXT, courier TEXT,
  status TEXT, catatan_kurir TEXT
);
CREATE TABLE IF NOT EXISTS returns (
  id INTEGER PRIMARY KEY AUTOINCREMENT, order_id INTEGER, user_id INTEGER,
  reason TEXT, status TEXT, created_at TEXT
);
"""

USERS = [
    (1, "admin_nusa", "nusa2026", "Admin NusaMart", "admin@nusamart.id", "021-555-0100", "admin", "Jakarta", ""),
    (2, "budi", "nusa2026", "Budi Santoso", "budi.santoso@mail.id", "0812-1111-2222", "pembeli", "Bandung", ""),
    (3, "siti", "nusa2026", "Siti Rahmawati", "siti.r@mail.id", "0813-3333-4444", "pembeli", "Yogyakarta", ""),
    (4, "rina", "nusa2026", "Rina Kartika", "rina.k@mail.id", "0857-7777-8888", "pembeli", "Surabaya",
     FLAGS["LAB2"]),
    (5, "agus", "nusa2026", "Agus Pratama", "agus.p@mail.id", "0878-9999-0000", "pembeli", "Semarang", ""),
    (6, "dewi", "nusa2026", "Dewi Lestari", "dewi.l@mail.id", "0821-2222-3333", "pembeli", "Denpasar", ""),
]

ORDERS = [
    (1001, "NM-2026-1001", 2, 1, 2499000, "Dikirim", "NusaPhone X2 128GB", 1,
     "Jl. Cihampelas No. 12, Bandung", "Tolong bubble wrap tambahan", "", "2026-11-18 09:12"),
    (1002, "NM-2026-1002", 2, 2, 349000, "Selesai", "TWS NusaBuds Air", 1,
     "Jl. Cihampelas No. 12, Bandung", "", "", "2026-11-10 14:40"),
    (1003, "NM-2026-1003", 3, 1, 5999000, "Dikirim", "NusaBook 14 Pro", 1,
     "Jl. Kaliurang KM 5, Yogyakarta", "Titip di pos satpam", "", "2026-11-19 10:05"),
    (1004, "NM-2026-1004", 4, 1, 1299000, "Diproses", "NusaWatch S2", 1,
     "Jl. Darmo Permai III, Surabaya", "", FLAGS["LAB4"], "2026-11-20 16:22"),
    (1005, "NM-2026-1005", 5, 2, 899000, "Selesai", "NusaCam Mini", 1,
     "Jl. Pandanaran No. 8, Semarang", "", "", "2026-11-15 11:30"),
    (1006, "NM-2026-1006", 6, 1, 7499000, "Dikirim", "NusaCam Vlog Kit", 1,
     "Jl. Sunset Road No. 99, Denpasar", FLAGS["LAB3"], "", "2026-11-21 08:15"),
]

INVOICES = [
    (5001, 1001, "INV/2026/11/5001", "2026-11-18", "Pembayaran lunas via VA BCA."),
    (5002, 1002, "INV/2026/11/5002", "2026-11-10", "Garansi resmi 12 bulan."),
    (5003, 1003, "INV/2026/11/5003", "2026-11-19", "Pengiriman diasuransikan."),
    (5004, 1004, "INV/2026/11/5004", "2026-11-20", FLAGS["LAB1"]),
    (5005, 1005, "INV/2026/11/5005", "2026-11-15", "Retur ditutup."),
    (5006, 1006, "INV/2026/11/5006", "2026-11-21", "Permintaan faktur pajak."),
]

SHIPMENTS = [
    (1, 1001, "NMG1234567890", "NusaExpress", "Dalam perjalanan", "Sudah sampai hub Bandung."),
    (2, 1002, "NMG1234567891", "NusaExpress", "Terkirim", "Diterima Budi."),
    (3, 1003, "NMG1234567892", "JNE Reguler", "Dalam perjalanan", "Menunggu kurir."),
    (4, 1004, "NMG1234567893", "NusaExpress", "Belum diserahkan", "Barang di gudang Cikarang."),
    (5, 1005, "NMG1234567894", "SiCepat", "Terkirim", "Diterima Agus."),
    (6, 1006, "NMG1234567895", "NusaExpress", "Dalam perjalanan", "Paket oversized, handling khusus."),
]

PRODUCTS = [
    ("NusaPhone X2 128GB", "Smartphone 6.5\" AMOLED, baterai 5.000 mAh", 2499000, 2899000, "📱", "Terlaris"),
    ("NusaBook 14 Pro", "Laptop 14\" IPS, RAM 16GB, SSD 512GB", 5999000, 6499000, "💻", "Baru"),
    ("NusaWatch S2", "Smartwatch AMOLED, GPS, tahan air 5ATM", 1299000, 1599000, "⌚", ""),
    ("TWS NusaBuds Air", "TWS ANC 32dB, baterai 30 jam", 349000, 499000, "🎧", "Diskon"),
    ("NusaCam Mini", "Kamera mirrorless 24MP + lensa kit", 899000, 1099000, "📷", ""),
    ("NusaCam Vlog Kit", "Kamera + gimbal + mic shotgun", 7499000, 8299000, "🎥", "Bundle"),
    ("PowerBank Nusa 20K", "20.000 mAh, fast charge 65W", 259000, 329000, "🔋", ""),
    ("NusaHub 7in1", "USB-C hub HDMI 4K, SD, PD 100W", 189000, 249000, "🔌", "Diskon"),
]

CSS = """
:root{
  --bg:#0b0f13; --panel:#111820; --panel2:#0e141a; --line:#1e2a35;
  --txt:#e6edf3; --muted:#8b9bab; --accent:#35b06f; --accent2:#1f8a57;
  --warn:#e0a44a; --danger:#e06c75;
}
*{box-sizing:border-box}
html,body{margin:0}
body{background:var(--bg);color:var(--txt);font:14px/1.55 -apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif}
a{color:inherit;text-decoration:none}
.mono{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
.wrap{max-width:1180px;margin:0 auto;padding:0 18px}
.promo{background:#0f2a1d;border-bottom:1px solid #1b3d2b;color:#a7d9bd;font-size:12px;text-align:center;padding:7px 10px}
header.top{background:var(--panel);border-bottom:1px solid var(--line);position:sticky;top:0;z-index:20}
.top-in{display:flex;align-items:center;gap:18px;padding:12px 0}
.logo{display:flex;align-items:center;gap:9px;font-weight:800;font-size:19px;letter-spacing:-.3px}
.logo .mark{width:30px;height:30px;border-radius:8px;background:var(--accent);color:#062014;display:grid;place-items:center;font-weight:900;font-size:15px}
.search{flex:1;display:flex;background:var(--panel2);border:1px solid var(--line);border-radius:8px;overflow:hidden;max-width:560px}
.search input{flex:1;background:transparent;border:0;outline:0;color:var(--txt);padding:10px 14px;font-size:13px}
.search button{background:var(--accent);border:0;color:#062014;font-weight:700;padding:0 18px;cursor:pointer}
.icons{display:flex;align-items:center;gap:14px;margin-left:auto;font-size:13px;color:var(--muted)}
.icons a:hover{color:var(--txt)}
.cart{position:relative}
.cart b{position:absolute;top:-7px;right:-10px;background:var(--accent);color:#062014;font-size:10px;border-radius:9px;padding:1px 5px}
nav.cat{border-bottom:1px solid var(--line);background:var(--panel2)}
nav.cat ul{display:flex;gap:22px;list-style:none;margin:0;padding:9px 0;overflow-x:auto;font-size:13px;color:var(--muted);white-space:nowrap}
nav.cat a:hover{color:var(--accent)}
main{padding:26px 0 60px;min-height:70vh}
.hero{background:linear-gradient(120deg,#10251b 0%,#0f1720 65%);border:1px solid var(--line);border-radius:12px;padding:28px;display:flex;justify-content:space-between;gap:22px;align-items:center;margin-bottom:26px}
.hero h1{margin:0 0 8px;font-size:26px;letter-spacing:-.5px}
.hero p{margin:0;color:var(--muted);max-width:520px}
.hero .tag{display:inline-block;background:#123326;color:#8fe0b5;border:1px solid #1e4b36;font-size:11px;padding:3px 9px;border-radius:999px;margin-bottom:12px;letter-spacing:.3px}
.hgrid{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;min-width:280px}
.hgrid div{background:rgba(255,255,255,.03);border:1px solid var(--line);border-radius:8px;padding:12px;text-align:center;font-size:11px;color:var(--muted)}
.hgrid b{display:block;color:var(--txt);font-size:14px;margin-top:2px}
.sect{display:flex;justify-content:space-between;align-items:baseline;margin:0 0 14px}
.sect h2{font-size:17px;margin:0;letter-spacing:-.2px}
.sect a{font-size:12px;color:var(--accent)}
.products{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:14px}
.prod{background:var(--panel);border:1px solid var(--line);border-radius:10px;overflow:hidden;display:flex;flex-direction:column}
.prod:hover{border-color:#2c4a3a}
.thumb{height:120px;display:grid;place-items:center;font-size:44px;background:radial-gradient(circle at 50% 100%,#16241c,#0f151b);border-bottom:1px solid var(--line);position:relative}
.thumb span.flag{position:absolute;top:8px;left:8px;font-size:10px;background:#153225;color:#8fe0b5;border-radius:4px;padding:2px 6px}
.pbody{padding:11px 12px;display:flex;flex-direction:column;flex:1}
.pbody h3{font-size:13px;margin:0 0 4px;font-weight:600}
.pbody .desc{font-size:11px;color:var(--muted);margin-bottom:8px;line-height:1.4}
.price{font-weight:700;font-size:14px}
.strike{color:var(--muted);font-size:11px;text-decoration:line-through;margin-left:6px;font-weight:400}
.btn{display:inline-block;border:1px solid var(--line);background:var(--panel2);color:var(--txt);border-radius:7px;padding:8px 13px;font-size:12.5px;cursor:pointer;font-weight:600}
.btn:hover{border-color:#33566a}
.btn.primary{background:var(--accent);border-color:var(--accent);color:#062014}
.btn.primary:hover{background:#3ec47d}
.btn.danger{background:transparent;border-color:#4a2b2e;color:#e08a90}
.btn.sm{padding:5px 10px;font-size:11.5px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:20px}
.card h2{margin:0 0 4px;font-size:16px}
.card h3{margin:14px 0 6px;font-size:13px;color:var(--muted);text-transform:uppercase;letter-spacing:.5px}
.crumb{font-size:12px;color:var(--muted);margin-bottom:14px}
.crumb a:hover{color:var(--accent)}
.muted{color:var(--muted)}
.small{font-size:12px}
.row{display:flex;gap:20px;flex-wrap:wrap}
.col{flex:1;min-width:280px}
table{width:100%;border-collapse:collapse;font-size:13px}
th{text-align:left;color:var(--muted);font-size:11px;text-transform:uppercase;letter-spacing:.5px;padding:10px 12px;border-bottom:1px solid var(--line);font-weight:600}
td{padding:12px;border-bottom:1px solid #17222c;vertical-align:top}
tr:last-child td{border-bottom:0}
.badge{display:inline-block;font-size:11px;padding:2px 8px;border-radius:999px;border:1px solid #2a3a48;color:#a9bccb;background:#141d26}
.badge.green{background:#123326;border-color:#1e4b36;color:#8fe0b5}
.badge.amber{background:#332a12;border-color:#4b3d1e;color:#e0c48f}
.badge.red{background:#331218;border-color:#4b1e26;color:#e08f9a}
.kv{display:grid;grid-template-columns:150px 1fr;gap:8px 14px;font-size:13px}
.kv dt{color:var(--muted)}
.kv dd{margin:0}
.input,textarea,select{width:100%;background:var(--panel2);border:1px solid var(--line);border-radius:7px;color:var(--txt);padding:9px 11px;font-size:13px;outline:0}
.input:focus,textarea:focus{border-color:#2f6b4e}
label{display:block;font-size:12px;color:var(--muted);margin:12px 0 5px}
.auth{max-width:940px;margin:36px auto;display:grid;grid-template-columns:1.1fr .9fr;gap:22px}
.auth .brand{background:linear-gradient(150deg,#10251b,#0d141b 60%);border:1px solid var(--line);border-radius:12px;padding:30px;display:flex;flex-direction:column;justify-content:center}
.auth h1{font-size:25px;margin:10px 0 10px;letter-spacing:-.4px}
.auth p{color:var(--muted);margin:0 0 18px}
.demo{border:1px dashed #2b3d4c;border-radius:8px;padding:10px 12px;font-size:11.5px;color:var(--muted)}
.demo b{color:#cfe0ea}
.alert{padding:10px 13px;border-radius:8px;font-size:12.5px;margin-bottom:14px;border:1px solid #4b3d1e;background:#2b2410;color:#e6cf9b}
.alert.ok{border-color:#1e4b36;background:#10251b;color:#9fe0bd}
footer{border-top:1px solid var(--line);background:var(--panel2);padding:24px 0;color:var(--muted);font-size:12px}
.fgrid{display:grid;grid-template-columns:2fr 1fr 1fr 1fr;gap:22px}
.fgrid h4{color:var(--txt);font-size:12px;margin:0 0 8px;text-transform:uppercase;letter-spacing:.5px}
.fgrid ul{list-style:none;margin:0;padding:0;line-height:1.9}
.flagbox{background:#0d1a14;border:1px solid #234b37;border-radius:8px;padding:12px;font-size:13px;margin-top:12px}
.flagbox code{color:#8fe0b5;font-size:14px;font-weight:700}
.tabs{display:flex;gap:18px;border-bottom:1px solid var(--line);margin-bottom:18px;font-size:13px}
.tabs a{padding:8px 0;color:var(--muted);border-bottom:2px solid transparent}
.tabs a.on{color:var(--txt);border-color:var(--accent)}
.inv-head{display:flex;justify-content:space-between;gap:20px;flex-wrap:wrap;border-bottom:1px solid var(--line);padding-bottom:16px;margin-bottom:16px}
.inv-head h1{margin:0;font-size:20px}
.inv-total{display:flex;justify-content:space-between;font-weight:700;font-size:15px;border-top:1px solid var(--line);padding-top:12px;margin-top:12px}
@media(max-width:820px){
  .auth,.fgrid{grid-template-columns:1fr}
  .hero{flex-direction:column;align-items:flex-start}
  .hgrid{width:100%;grid-template-columns:repeat(3,1fr)}
  .top-in{flex-wrap:wrap}
  .search{order:3;flex-basis:100%;max-width:none}
}
"""


# ---------------------------------------------------------------- helpers
def rupiah(n):
    return "Rp " + f"{int(n):,}".replace(",", ".")


def current_user():
    uid = session.get("uid")
    if not uid:
        return None
    return db().execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()


def render(title, body, active=""):
    u = current_user()
    userbox = ""
    if u:
        userbox = f"""
        <div class="icons">
          <a href="/bantuan">Bantuan</a>
          <a class="cart" href="/pesanan">Pesanan</a>
          <a href="/akun" style="display:flex;align-items:center;gap:7px;color:var(--txt)">
            <span style="width:26px;height:26px;border-radius:50%;background:#1d3a2b;color:#8fe0b5;display:grid;place-items:center;font-size:11px;font-weight:700">{u['username'][:2].upper()}</span>
            {u['username']}
          </a>
          <a href="/keluar" class="small muted">Keluar</a>
        </div>"""
    else:
        userbox = """<div class="icons"><a href="/bantuan">Bantuan</a><a class="btn primary sm" href="/masuk">Masuk</a></div>"""

    return f"""<!doctype html>
<html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} — NusaMart</title>
<style>{CSS}</style></head>
<body>
<div class="promo">Gratis ongkir min. Rp 300.000 · Garansi resmi 12 bulan · <span class="mono">nusamart.id</span></div>
<header class="top"><div class="wrap top-in">
  <a href="/" class="logo"><span class="mark">N</span> nusamart</a>
  <form class="search" action="/" method="get">
    <input name="q" placeholder="Cari iPhone, laptop, kamera..." value="">
    <button type="submit">Cari</button>
  </form>
  {userbox}
</div></header>
<nav class="cat"><div class="wrap"><ul>
  <li><a href="/">Semua Kategori</a></li>
  <li><a href="/?k=hp">Handphone</a></li>
  <li><a href="/?k=laptop">Laptop</a></li>
  <li><a href="/?k=kamera">Kamera</a></li>
  <li><a href="/?k=audio">Audio</a></li>
  <li><a href="/?k=aksesoris">Aksesoris</a></li>
  <li><a href="/pesanan">Pesanan Saya</a></li>
  <li><a href="/bantuan">Pusat Bantuan</a></li>
</ul></div></nav>
<main><div class="wrap">{body}</div></main>
<footer><div class="wrap fgrid">
  <div><div class="logo" style="margin-bottom:8px"><span class="mark">N</span> nusamart</div>
    <p class="small" style="margin:0">Marketplace gadget &amp; aksesoris.<br>Demo lab keamanan web — data fiktif.</p></div>
  <div><h4>Belanja</h4><ul><li>Handphone</li><li>Laptop</li><li>Kamera</li></ul></div>
  <div><h4>Bantuan</h4><ul><li>Lacak Pesanan</li><li>Pengembalian</li><li>Hubungi Kami</li></ul></div>
  <div><h4>Perusahaan</h4><ul><li>Tentang Kami</li><li>Karier</li><li>Kebijakan Privasi</li></ul></div>
</div></footer></body></html>"""


def product_card(name, desc, price, old, icon, tag, idx):
    tag_html = f'<span class="flag">{tag}</span>' if tag else ""
    return f"""
    <a class="prod" href="/produk/{idx}">
      <div class="thumb">{tag_html}{icon}</div>
      <div class="pbody">
        <h3>{name}</h3>
        <div class="desc">{desc}</div>
        <div style="margin-top:auto"><span class="price">{rupiah(price)}</span>
        <span class="strike">{rupiah(old)}</span></div>
      </div>
    </a>"""


# ---------------------------------------------------------------- routes
@app.route("/")
def home():
    q = (request.args.get("q") or "").strip().lower()
    items = PRODUCTS
    if q:
        items = [p for p in PRODUCTS if q in p[0].lower() or q in p[1].lower()]
    cards = "".join(product_card(*p, i + 1) for i, p in enumerate(items))
    body = f"""
    <div class="hero">
      <div>
        <span class="tag">PROMO 11.11 · BERAKHIR 3 HARI</span>
        <h1>Gadget baru, harga masuk akal.</h1>
        <p>NusaPhone X2, NusaBook 14 Pro, dan kamera vlog pilihan. Garansi resmi,
           pengiriman 1–2 hari kerja ke seluruh Indonesia.</p>
        <div style="margin-top:16px"><a class="btn primary" href="/produk/1">Lihat promo</a>
        <a class="btn" href="/pesanan" style="margin-left:8px">Lacak pesanan</a></div>
      </div>
      <div class="hgrid">
        <div>Pengiriman<b>1–2 hari</b></div>
        <div>Garansi<b>12 bulan</b></div>
        <div>Cicilan<b>0%</b></div>
      </div>
    </div>
    <div class="sect"><h2>{'Hasil pencarian: ' + q if q else 'Rekomendasi untukmu'}</h2><a href="/">{len(items)} produk</a></div>
    <div class="products">{cards if cards else '<p class="muted">Produk tidak ditemukan.</p>'}</div>
    """
    return render("Belanja Gadget", body)


@app.route("/produk/<int:pid>")
def produk(pid):
    if not (1 <= pid <= len(PRODUCTS)):
        abort(404)
    name, desc, price, old, icon, tag = PRODUCTS[pid - 1]
    body = f"""
    <div class="crumb"><a href="/">Beranda</a> / Handphone &amp; Gadget / {name}</div>
    <div class="row">
      <div class="col card" style="display:grid;place-items:center;min-height:280px;font-size:96px;background:radial-gradient(circle at 50% 80%,#16241c,#0f151b)">{icon}</div>
      <div class="col card">
        <span class="badge green">{tag or 'Ready stock'}</span>
        <h1 style="font-size:22px;margin:10px 0 6px">{name}</h1>
        <div class="muted small">Terjual 1.2rb · Rating 4.9/5 · NusaMart Official Store</div>
        <div style="margin:16px 0"><span style="font-size:26px;font-weight:800">{rupiah(price)}</span>
          <span class="strike">{rupiah(old)}</span></div>
        <p class="muted small">{desc}. Dikirim dari gudang Cikarang, dikemas aman, dan
           didukung garansi resmi NusaMart.</p>
        <div style="margin-top:18px"><a class="btn primary" href="/pesanan">Beli sekarang</a>
          <a class="btn" href="/bantuan" style="margin-left:8px">Tanya penjual</a></div>
      </div>
    </div>"""
    return render(name, body)


@app.route("/masuk", methods=["GET", "POST"])
def masuk():
    err = ""
    if request.method == "POST":
        uname = request.form.get("username", "").strip()
        pwd = request.form.get("password", "")
        row = db().execute("SELECT * FROM users WHERE username=? AND password=?", (uname, pwd)).fetchone()
        if row:
            session["uid"] = row["id"]
            return redirect(url_for("home"))
        err = '<div class="alert">Username atau password salah.</div>'
    body = f"""
    <div class="auth">
      <div class="brand">
        <span class="tag">NUSAMART ID</span>
        <h1>Satu akun untuk semua gadget-mu.</h1>
        <p>Pantau pesanan, unduh invoice, dan ajukan pengembalian langsung dari akun NusaMart.</p>
        <div class="demo"><b>Akun demo kelas:</b><br>
          budi / nusa2026 · siti / nusa2026 · rina / nusa2026 · dewi / nusa2026<br>
          <span style="opacity:.8">Gunakan akun <b>budi</b> untuk praktik.</span></div>
      </div>
      <div class="card">
        <h2>Masuk ke akun</h2>
        <p class="muted small">Belum punya akun? Registrasi dinonaktifkan pada demo ini.</p>
        {err}
        <form method="post">
          <label>Username</label><input class="input" name="username" required autocomplete="username">
          <label>Password</label><input class="input" type="password" name="password" required autocomplete="current-password">
          <button class="btn primary" style="width:100%;margin-top:16px;padding:10px">Masuk</button>
        </form>
      </div>
    </div>"""
    return render("Masuk", body)


@app.route("/keluar")
def keluar():
    session.clear()
    return redirect(url_for("home"))


@app.route("/akun")
def akun():
    u = current_user()
    if not u:
        return redirect(url_for("masuk"))
    # VULN LAB2: id dari query string dipercaya apa adanya (mirip ?uid= di pertemuan 1)
    target_id = request.args.get("user_id", u["id"])
    target = db().execute("SELECT * FROM users WHERE id=?", (target_id,)).fetchone()
    if not target:
        body = '<div class="card"><h2>Pengguna tidak ditemukan</h2><p class="muted">ID akun tidak terdaftar.</p><a class="btn" href="/akun">Kembali</a></div>'
        return render("Akun", body)
    own = str(target["id"]) == str(u["id"])
    catatan = ""
    if target["catatan_internal"]:
        catatan = f'<div class="flagbox"><div class="small muted">Catatan internal akun:</div><code>{target["catatan_internal"]}</code></div>'
    body = f"""
    <div class="crumb"><a href="/">Beranda</a> / Akun</div>
    <div class="row">
      <div class="col card" style="flex:1.4">
        <div style="display:flex;align-items:center;gap:14px">
          <div style="width:56px;height:56px;border-radius:50%;background:#1d3a2b;color:#8fe0b5;display:grid;place-items:center;font-weight:800">{target['username'][:2].upper()}</div>
          <div><h2 style="margin:0">{target['full_name']}</h2>
          <div class="muted small">@{target['username']} · ID akun #{target['id']}</div></div>
        </div>
        <h3>Data akun</h3>
        <dl class="kv">
          <dt>Email</dt><dd>{target['email']}</dd>
          <dt>Telepon</dt><dd>{target['phone']}</dd>
          <dt>Kota</dt><dd>{target['kota']}</dd>
          <dt>Peran</dt><dd>{target['role']}</dd>
        </dl>
        {'<h3>Catatan</h3>' + catatan if catatan else ''}
      </div>
      <div class="col card">
        <h3 style="margin-top:0">Aktivitas</h3>
        <a class="btn" href="/pesanan" style="width:100%;text-align:center">Pesanan saya</a>
        <a class="btn" href="/pengembalian" style="width:100%;text-align:center;margin-top:8px">Ajukan pengembalian</a>
        <a class="btn" href="/bantuan" style="width:100%;text-align:center;margin-top:8px">Pusat bantuan</a>
        <div style="margin-top:14px;padding:10px;background:#0d1e15;border:1px solid #1f4a33;border-radius:6px">
          <div class="small" style="color:#8fe0b5;font-weight:700">🚩 Temukan Flag IDOR?</div>
          <div class="small muted" style="margin:4px 0 8px">Kirim flag ke portal peserta untuk mencatat skor ke scoreboard.</div>
          <a class="btn primary" href="http://{request.host.split(':')[0]}:5000/akun" target="_blank" style="width:100%;text-align:center;font-size:12px;padding:6px">Menu Submit Flag (Portal) →</a>
        </div>
        <p class="muted small" style="margin-top:16px;border-top:1px solid var(--line);padding-top:12px">
          Halaman ini menampilkan profil berdasarkan parameter <span class="mono">user_id</span>.
        </p>
      </div>
    </div>"""
    return render("Akun", body)


@app.route("/pesanan")
def pesanan():
    u = current_user()
    if not u:
        return redirect(url_for("masuk"))
    rows = db().execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC", (u["id"],)).fetchall()
    trs = "".join(f"""
      <tr>
        <td class="mono">{o['kode']}</td>
        <td>{o['item_name']}<div class="muted small">{o['qty']} barang · {rupiah(o['total'])}</div></td>
        <td><span class="badge {'green' if o['status']=='Selesai' else 'amber'}">{o['status']}</span></td>
        <td class="small muted">{o['created_at']}</td>
        <td><a class="btn sm" href="/pesanan/{o['id']}">Detail</a></td>
      </tr>""" for o in rows)
    body = f"""
    <div class="crumb"><a href="/">Beranda</a> / Pesanan saya</div>
    <div class="card">
      <h2>Pesanan saya</h2>
      <p class="muted small">{len(rows)} transaksi tercatat untuk akun @{u['username']}.</p>
      <table><thead><tr><th>No. pesanan</th><th>Produk</th><th>Status</th><th>Tanggal</th><th></th></tr></thead>
      <tbody>{trs or '<tr><td colspan="5" class="muted">Belum ada pesanan.</td></tr>'}</tbody></table>
    </div>"""
    return render("Pesanan", body)


@app.route("/pesanan/<int:oid>")
def pesanan_detail(oid):
    u = current_user()
    if not u:
        return redirect(url_for("masuk"))
    o = db().execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
    if not o:
        abort(404)
    # VULN (read-only): tidak ada pengecekan pemilik, dipakai sebagai batu loncatan LAB1
    inv = db().execute("SELECT * FROM invoices WHERE order_id=?", (oid,)).fetchone()
    ship = db().execute("SELECT * FROM shipments WHERE order_id=?", (oid,)).fetchone()
    inv_btn = f'<a class="btn" href="/invoice/{inv["id"]}">Lihat invoice {inv["number"]}</a>' if inv else ""
    body = f"""
    <div class="crumb"><a href="/">Beranda</a> / <a href="/pesanan">Pesanan</a> / {o['kode']}</div>
    <div class="row">
      <div class="col card" style="flex:1.5">
        <div style="display:flex;justify-content:space-between;align-items:start">
          <div><h2 style="margin:0">{o['item_name']}</h2>
          <div class="muted small mono">Order #{o['id']} · {o['kode']}</div></div>
          <span class="badge amber">{o['status']}</span>
        </div>
        <h3>Pengiriman</h3>
        <dl class="kv">
          <dt>Penerima</dt><dd>ID pengguna #{o['user_id']}</dd>
          <dt>Alamat</dt><dd>{o['address']}</dd>
          <dt>Kurir</dt><dd>{ship['courier'] if ship else '-'}</dd>
          <dt>No. resi</dt><dd class="mono">{ship['tracking'] if ship else '-'}</dd>
        </dl>
        <h3>Catatan pembeli</h3>
        <p class="small muted">{o['gift_note'] or 'Tidak ada catatan.'}</p>
        {f'<div class="flagbox"><div class="small muted">Catatan gudang:</div><code>{o["gudang_note"]}</code></div>' if o['gudang_note'] else ''}
      </div>
      <div class="col card">
        <h3 style="margin-top:0">Ringkasan</h3>
        <div class="inv-total"><span>Total</span><span>{rupiah(o['total'])}</span></div>
        <p class="muted small">Pembayaran terverifikasi. Invoice tersedia pada tombol di bawah.</p>
        {inv_btn}
      </div>
    </div>"""
    return render("Detail Pesanan", body)


@app.route("/invoice/<int:iid>")
def invoice(iid):
    u = current_user()
    if not u:
        return redirect(url_for("masuk"))
    inv = db().execute("SELECT * FROM invoices WHERE id=?", (iid,)).fetchone()
    if not inv:
        abort(404)
    o = db().execute("SELECT * FROM orders WHERE id=?", (inv["order_id"],)).fetchone()
    # VULN LAB1: IDOR pada path parameter invoice, tidak ada cek kepemilikan
    body = f"""
    <div class="crumb"><a href="/">Beranda</a> / <a href="/pesanan">Pesanan</a> / Invoice</div>
    <div class="card" style="max-width:760px;margin:0 auto">
      <div class="inv-head">
        <div>
          <div class="logo" style="margin-bottom:6px"><span class="mark">N</span> nusamart</div>
          <div class="small muted">PT Nusa Dagang Digital · Jakarta Selatan</div>
        </div>
        <div style="text-align:right">
          <h1>INVOICE</h1>
          <div class="mono small">{inv['number']}</div>
          <div class="small muted">Tanggal: {inv['issued_at']}</div>
        </div>
      </div>
      <div class="row">
        <div class="col"><h3>Ditagihkan kepada</h3>
          <div class="small">ID pengguna #{o['user_id']}<br>{o['address']}</div></div>
        <div class="col"><h3>Detail pesanan</h3>
          <div class="small mono">#{o['id']} · {o['kode']}</div>
          <div class="small muted">{o['item_name']} × {o['qty']}</div></div>
      </div>
      <table style="margin-top:16px"><thead><tr><th>Item</th><th>Qty</th><th style="text-align:right">Harga</th></tr></thead>
      <tbody><tr><td>{o['item_name']}</td><td>{o['qty']}</td><td style="text-align:right">{rupiah(o['total'])}</td></tr></tbody></table>
      <div class="inv-total"><span>Total dibayar</span><span>{rupiah(o['total'])}</span></div>
      {f'<div class="flagbox"><div class="small muted">Catatan internal finance:</div><code>{inv["internal_note"]}</code></div>' if 'FLAG{' in (inv['internal_note'] or '') else f'<p class="small muted" style="margin-top:14px">Catatan: {inv["internal_note"]}</p>'}
      <p class="small muted" style="margin-top:18px">Invoice elektronik sah tanpa tanda tangan basah.</p>
    </div>"""
    return render("Invoice", body)


@app.route("/pengembalian")
def pengembalian_page():
    u = current_user()
    if not u:
        return redirect(url_for("masuk"))
    orders = db().execute("SELECT id, kode, item_name FROM orders WHERE user_id=?", (u["id"],)).fetchall()
    opts = "".join(f'<option value="{o["id"]}">{o["kode"]} — {o["item_name"]}</option>' for o in orders)
    body = f"""
    <div class="crumb"><a href="/">Beranda</a> / Pengembalian</div>
    <div class="card" style="max-width:720px;margin:0 auto">
      <h2>Ajukan pengembalian barang</h2>
      <p class="muted small">Pilih pesanan, tulis alasan, lalu kirim. Tim gudang akan memeriksa dalam 1×24 jam.</p>
      <label>Pesanan</label>
      <select id="order">{opts}</select>
      <label>Alasan</label>
      <textarea id="reason" rows="3" placeholder="Contoh: layar retak saat diterima"></textarea>
      <button class="btn primary" style="margin-top:14px" onclick="kirim()">Kirim pengajuan</button>
      <pre id="out" class="mono small" style="margin-top:14px;color:var(--muted);white-space:pre-wrap"></pre>
      <script>
      async function kirim(){{
        const oid = Number(document.getElementById('order').value);
        const body = {{order_id: oid, reason: document.getElementById('reason').value,
                       items: [{{order_id: oid, sku: 'default'}}]}};
        const r = await fetch('/api/v1/returns', {{method:'POST', headers:{{'Content-Type':'application/json'}},
          body: JSON.stringify(body)}});
        document.getElementById('out').textContent = JSON.stringify(await r.json(), null, 2);
      }}
      </script>
    </div>"""
    return render("Pengembalian", body)


@app.route("/bantuan")
def bantuan():
    body = """
    <div class="crumb"><a href="/">Beranda</a> / Pusat bantuan</div>
    <div class="card" style="max-width:760px;margin:0 auto">
      <h2>Pusat bantuan</h2>
      <p class="muted small">Pertanyaan umum seputar pesanan, invoice, dan pengembalian.</p>
      <h3>Di mana saya melihat invoice?</h3>
      <p class="small muted">Buka menu Pesanan → Detail → tombol “Lihat invoice”.</p>
      <h3>Bisa minta faktur pajak?</h3>
      <p class="small muted">Hubungi tim finance melalui email finance@nusamart.id.</p>
      <h3>Pengembalian barang</h3>
      <p class="small muted">Buka halaman <a href="/pengembalian" style="color:var(--accent)">Pengembalian</a>
         dan pilih pesanan yang ingin dikembalikan.</p>
    </div>"""
    return render("Bantuan", body)


# ---------------------------------------------------------------- API
@app.route("/api/v1/orders")
def api_orders():
    u = current_user()
    if not u:
        return jsonify(error="login_required", message="Silakan masuk terlebih dahulu."), 401
    # VULN LAB3: identitas diambil dari header X-User-Id yang dikirim klien
    uid = request.headers.get("X-User-Id")
    if not uid:
        return jsonify(error="missing_header", message="Header X-User-Id wajib dikirim oleh frontend."), 400
    rows = db().execute("SELECT id, kode, user_id, item_name, total, status, gift_note FROM orders WHERE user_id=?",
                        (uid,)).fetchall()
    return jsonify(user_id=int(uid), count=len(rows), orders=[dict(r) for r in rows])


@app.route("/api/v1/returns", methods=["POST"])
def api_returns():
    u = current_user()
    if not u:
        return jsonify(error="login_required"), 401
    data = request.get_json(silent=True) or {}
    oid = data.get("order_id")
    own = db().execute("SELECT * FROM orders WHERE id=? AND user_id=?", (oid, u["id"])).fetchone()
    if not own:
        return jsonify(error="invalid_order", message="Pesanan tidak ditemukan pada akun ini."), 403

    items_out = []
    for it in data.get("items", []):
        # VULN LAB4: item bersarang tidak dicek kepemilikannya, langsung diperkaya data gudang
        row = db().execute("SELECT id, kode, user_id, item_name, gudang_note FROM orders WHERE id=?",
                           (it.get("order_id"),)).fetchone()
        if row:
            items_out.append({"order_id": row["id"], "kode": row["kode"], "pemilik": row["user_id"],
                              "item": row["item_name"], "catatan_gudang": row["gudang_note"]})

    db().execute("INSERT INTO returns (order_id, user_id, reason, status, created_at) VALUES (?,?,?,?,?)",
                 (oid, u["id"], str(data.get("reason", ""))[:300], "menunggu_review",
                  datetime.now().strftime("%Y-%m-%d %H:%M")))
    db().commit()
    return jsonify(status="submitted", return_order=oid, items=items_out)


@app.route("/robots.txt")
def robots():
    return Response("User-agent: *\nDisallow: /invoice/\nDisallow: /api/\nDisallow: /akun\n",
                    mimetype="text/plain")


@app.route("/materi")
def materi():
    host = request.host.split(":")[0]
    return redirect(f"http://{host}:{os.environ.get('PLATFORM_PORT', '5000')}/materi")


@app.errorhandler(404)
def nf(_e):
    return render("Tidak ditemukan", """
    <div class="card" style="max-width:520px;margin:40px auto;text-align:center">
      <h2>404 — Halaman tidak ditemukan</h2>
      <p class="muted small">Periksa kembali URL atau kembali ke beranda.</p>
      <a class="btn primary" href="/">Ke beranda</a>
    </div>"""), 404


# ---------------------------------------------------------------- init
def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    c = sqlite3.connect(DB_PATH)
    c.executescript(SCHEMA)
    if c.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        c.executemany("INSERT INTO users VALUES (?,?,?,?,?,?,?,?,?)", USERS)
        c.executemany("INSERT INTO orders VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", ORDERS)
        c.executemany("INSERT INTO invoices VALUES (?,?,?,?,?)", INVOICES)
        c.executemany("INSERT INTO shipments VALUES (?,?,?,?,?,?)", SHIPMENTS)
    c.commit()
    c.close()


if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", "9000"))
    print(f"NusaMart target berjalan di http://127.0.0.1:{port}")
    app.run(host="0.0.0.0", port=port, debug=False)