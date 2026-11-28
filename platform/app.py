#!/usr/bin/env python3
"""
Portal IDOR LAB V2 — registrasi peserta, materi, 4 lab, submit flag, leaderboard realtime.

Jalankan:  python3 platform/app.py --initdb   (sekali, buat tabel + seed lab)
           python3 platform/app.py            (http://0.0.0.0:5000)
           python3 platform/app.py --reset    (hapus peserta & solve, lalu init ulang)

Database: MySQL bila tersedia (user idorlab/idorlab123, db idor_lab_v2),
fallback otomatis ke data/platform.db (SQLite).
Halaman guru (/poc dan /guru/nilai) hanya bisa dibuka dari localhost.
"""
import csv
import hmac
import html
import io
import math
import os
import re
import sys
from datetime import datetime, timezone, timedelta
from functools import wraps
from zoneinfo import ZoneInfo

from flask import (Flask, Response, abort, flash, get_flashed_messages, jsonify,
                   redirect, render_template_string, request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "platform"))

import db  # noqa: E402
from flags import FLAGS  # noqa: E402
from materi import MATERI_HTML  # noqa: E402

app = Flask(__name__)
app.secret_key = os.environ.get("LAB_SECRET", "portal_idor_v2_kelas_smk_2026")
app.config.update(
    SESSION_COOKIE_NAME="idor_portal_session",
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=False,
    PERMANENT_SESSION_LIFETIME=timedelta(days=30),
)

WIB = ZoneInfo("Asia/Jakarta")
TARGET_PORT = os.environ.get("TARGET_PORT", "9000")
REPEATER_PORT = os.environ.get("REPEATER_PORT", "8081")

USER_RE = re.compile(r"^[a-z0-9._]{3,20}$")
NAME_RE = re.compile(r"^[A-Za-zÀ-ÿ0-9 .,'\-]{3,60}$")

LABS = {
    "LAB1": dict(
        no="01", title="Audit Bersama: Invoice Toko", mode="Praktik bersama mentor",
        topic="IDOR path parameter", difficulty="Pemula", base=100,
        target="/invoice/&lt;id&gt;",
        brief="Kamu login sebagai Budi, pembeli biasa. Tim finance menyimpan catatan internal "
              "di setiap invoice. Buktikan invoice pembeli lain bisa dibaca dengan mengganti ID.",
        steps=["Login NusaMart: <code>budi / nusa2026</code>.",
               "Buka Pesanan → Detail, lalu klik tombol invoice milikmu.",
               "Perhatikan pola ID invoice (5001, 5002, ...).",
               "Lewat Mini Repeater atau address bar, ganti ID invoice ke milik pembeli lain.",
               "Temukan baris <code>FLAG{...}</code> pada catatan internal finance."],
        hints=["Invoice <code>5004</code> bukan milik Budi.",
               "Tidak perlu password siapa pun — cukup ubah angka di path."]),
    "LAB2": dict(
        no="02", title="Ulasan + IDOR Dasar", mode="Praktik mandiri",
        topic="Query parameter & profil", difficulty="Menengah", base=200,
        target="/akun?user_id=...",
        brief="Aplikasi toko online menampilkan identitas pelanggan berdasarkan parameter pada URL. "
              "Namun beberapa entitas akun memiliki catatan penyesuaian dan jebakan pengalihan. "
              "Telusuri dan temukan profil yang meninggalkan catatan audit tersembunyi.",
        steps=["Buka halaman Akun setelah login dan perhatikan bagaimana URL mereferensikan profil pengguna.",
               "Analisis struktur parameter identitas yang dikirimkan ke server.",
               "Eksplorasi referensi entitas pengguna lain dan cermati respons yang muncul (waspadai akun pengalih/jebakan).",
               "Temukan profil pelanggan yang menyimpan catatan audit internal penting."],
        hints=["ID pada sistem ini berupa penomoran berurutan kecil. Jangan terpaku pada asumsi bahwa data sensitif selalu ada di akun admin; sering kali celah data justru tercecer pada akun pelanggan biasa yang memiliki catatan khusus."]),
    "LAB3": dict(
        no="03", title="Manipulasi Request API", mode="Praktik mandiri",
        topic="Header trust & API", difficulty="Menengah", base=300,
        target="Endpoint API Transaksi (/api/v1/...)",
        brief="NusaMart menggunakan komunikasi backend API untuk memuat riwayat transaksi. "
              "Terdapat kelemahan arsitektur di mana backend tidak mengambil kepemilikan dari sesi server, "
              "melainkan mempercayai header HTTP kustom dari klien. Temukan endpoint dan header yang dipercayai oleh backend.",
        steps=["Gunakan Mini Repeater untuk menganalisis lalu lintas jaringan saat membuka menu Pesanan di NusaMart.",
               "Temukan pemanggilan endpoint API backend yang menyajikan daftar pesanan berformat JSON.",
               "Kirim request tersebut ke Repeater, lalu amati syarat header apa yang diminta oleh server.",
               "Uji berbagai variasi identitas hingga menemukan transaksi khusus yang memiliki catatan pengiriman VIP."],
        hints=["Backend API ini membutuhkan header kustom klien untuk menentukan data siapa yang disajikan. Periksa respons error yang muncul ketika header tidak lengkap, dan gunakan konvensi header HTTP (umumnya diawali 'X-...') untuk mengarahkan ke akun pemilik transaksi VIP."]),
    "LAB4": dict(
        no="04", title="Rantai Logika: Nested Object", mode="Praktik mandiri",
        topic="Body JSON & bulk", difficulty="Sulit", base=500,
        target="POST /api/v1/returns",
        brief="Validasi retur hanya memeriksa <code>order_id</code> utama, bukan item di dalam "
              "array <code>items[]</code>. Ini kesalahan otorisasi paling sering lolos code review.",
        steps=["Buka Pengembalian, pilih pesananmu, isi alasan, lalu kirim.",
               "Periksa body JSON di Mini Repeater: ada objek induk dan array <code>items[]</code>.",
               "Ubah <code>order_id</code> di dalam <code>items[]</code> — biarkan objek induk tetap milikmu.",
               "Response memperkaya setiap item dengan <code>catatan_gudang</code> → flag di sana."],
        hints=["Server memeriksa objek induk, bukan objek anak.",
               "Kamu tetap butuh satu pesanan sah milikmu agar lolos validasi awal."]),
}

BASE_TOTAL = sum(l["base"] for l in LABS.values())

CSS = """
:root{--bg:#0a0e13;--panel:#10161d;--panel2:#0d1319;--line:#1e2a36;--txt:#e6edf3;
--muted:#8b9bab;--acc:#58a6ff;--ok:#3fb950;--warn:#d29922;--bad:#f85149}
*{box-sizing:border-box}html,body{margin:0}
body{background:var(--bg);color:var(--txt);font:14px/1.6 -apple-system,"Segoe UI",Roboto,Arial,sans-serif}
a{color:inherit;text-decoration:none}
code{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:.92em;background:#0c141c;
border:1px solid #1c2936;border-radius:4px;padding:1px 5px;color:#b9d4ea}
pre{background:#0b131a;border:1px solid var(--line);border-radius:8px;padding:14px;overflow:auto;font-size:12.5px;line-height:1.5}
pre code{background:none;border:0;padding:0;color:#c7d7e6}
.mono{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
.wrap{max-width:1080px;margin:0 auto;padding:0 20px}
header{background:var(--panel);border-bottom:1px solid var(--line);position:sticky;top:0;z-index:30}
.hin{display:flex;align-items:center;gap:26px;padding:12px 0}
.brand{display:flex;align-items:center;gap:10px;font-weight:700}
.brand .m{width:28px;height:28px;border-radius:7px;background:var(--acc);color:#04121f;display:grid;place-items:center;font-weight:800}
nav a{color:var(--muted);font-size:13px;margin-right:20px;padding:4px 0;border-bottom:2px solid transparent}
nav a:hover{color:var(--txt)}
nav a.on{color:var(--txt);border-color:var(--acc)}
.hright{margin-left:auto;display:flex;align-items:center;gap:12px;font-size:13px}
.avatar{width:26px;height:26px;border-radius:50%;background:#1b2b3a;color:#9cc7ee;display:grid;place-items:center;font-size:11px;font-weight:700}
main{padding:26px 0 60px;min-height:76vh}
.page-h{display:flex;justify-content:space-between;align-items:end;gap:18px;flex-wrap:wrap;margin-bottom:20px}
.page-h h1{font-size:23px;margin:0 0 4px;letter-spacing:-.4px}
.page-h p{margin:0;color:var(--muted);font-size:13px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:20px}
.grid{display:grid;gap:14px}
.g2{grid-template-columns:1fr 1fr}.g4{grid-template-columns:repeat(4,1fr)}
.btn{display:inline-block;background:var(--panel2);border:1px solid var(--line);color:var(--txt);
border-radius:7px;padding:8px 14px;font-size:13px;font-weight:600;cursor:pointer}
.btn:hover{border-color:#33566a}
.btn.pri{background:var(--acc);border-color:var(--acc);color:#04121f}
.btn.pri:hover{background:#79b8ff}
.btn.sm{padding:5px 10px;font-size:12px}
.btn.ghost{background:transparent}
.badge{display:inline-block;font-size:11px;padding:2px 8px;border-radius:999px;border:1px solid #2a3a48;
color:#a9bccb;background:#141d26;letter-spacing:.2px}
.badge.ok{background:#0f2418;border-color:#1e4b2f;color:#7fd39a}
.badge.warn{background:#2b2410;border-color:#4b3d1e;color:#e0c48f}
.badge.acc{background:#0f2338;border-color:#1e3f63;color:#9cc7ee}
.badge.bad{background:#2b1214;border-color:#4b1e22;color:#ff9b9b}
.muted{color:var(--muted)}.small{font-size:12px}
.prog{border:1px solid var(--line);border-radius:10px;background:linear-gradient(140deg,#111a22,#0d1419 60%);padding:24px;margin-bottom:22px}
.prog h1{font-size:24px;margin:8px 0 6px}
.prog p{margin:0;max-width:640px;color:#b7c6d2}
.stats{display:flex;gap:26px;flex-wrap:wrap;margin-top:18px;border-top:1px solid var(--line);padding-top:14px}
.stats div{font-size:11px;color:var(--muted);text-transform:uppercase;letter-spacing:.5px}
.stats b{display:block;font-size:18px;color:var(--txt);letter-spacing:0;text-transform:none}
.lab{display:flex;flex-direction:column;gap:10px;background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:18px;position:relative}
.lab:hover{border-color:#2c4457}
.lab .no{font-size:11px;color:var(--muted);letter-spacing:1px}
.lab h3{margin:0;font-size:16px;letter-spacing:-.2px}
.lab p{margin:0;color:var(--muted);font-size:12.5px;flex:1}
.lab .foot{display:flex;align-items:center;justify-content:space-between;gap:10px;border-top:1px solid #17222c;padding-top:10px}
.points{font-size:12px;color:var(--warn);font-weight:700}
table{width:100%;border-collapse:collapse;font-size:13px}
th{text-align:left;font-size:11px;text-transform:uppercase;letter-spacing:.5px;color:var(--muted);
padding:10px 12px;border-bottom:1px solid var(--line)}
td{padding:11px 12px;border-bottom:1px solid #17222c}
tr:last-child td{border-bottom:0}
.tblcode td.mono{font-size:12px;color:#b9d4ea}
input,select,textarea{width:100%;background:var(--panel2);border:1px solid var(--line);border-radius:7px;
color:var(--txt);padding:9px 11px;font-size:13px;outline:0}
input:focus,textarea:focus{border-color:#2f5d7f}
label{display:block;font-size:12px;color:var(--muted);margin:12px 0 5px}
.flash{padding:10px 13px;border-radius:8px;margin-bottom:16px;font-size:13px;border:1px solid}
.flash.ok{background:#0f2418;border-color:#1e4b2f;color:#9fe0bd}
.flash.err{background:#2b1214;border-color:#4b1e22;color:#ffb3b3}
.steps{margin:10px 0 0;padding-left:22px;color:#c3d0da}
.steps li{margin-bottom:8px}
.callout{border:1px solid #23405c;background:#0d1b27;border-radius:8px;padding:12px 14px;margin:14px 0;font-size:13px}
.callout.warn{border-color:#4b3d1e;background:#241d0f;color:#e6d3a8}
.doc{max-width:780px}
.doc h2{font-size:18px;margin:34px 0 8px;padding-top:8px;letter-spacing:-.2px}
.doc h3{font-size:14px;margin:18px 0 6px}
.doc p,.doc li{color:#c3d0da;font-size:13.5px}
.doc ul{padding-left:20px}
.tbl th,.tbl td{border:1px solid #1c2936}
.sidenav{position:sticky;top:76px;align-self:start;font-size:12.5px;line-height:2}
.sidenav a{display:block;color:var(--muted)}
.sidenav a:hover{color:var(--acc)}
.docwrap{display:grid;grid-template-columns:200px 1fr;gap:32px}
.flagform{display:flex;gap:10px;flex-wrap:wrap}
.flagform input{flex:1;min-width:220px;font-family:ui-monospace,monospace}
.auth{max-width:460px;margin:52px auto}
.hero-cta{display:flex;gap:10px;margin-top:18px;flex-wrap:wrap}
.solved{border-left:3px solid var(--ok);padding-left:12px}
.live{display:inline-flex;align-items:center;gap:6px;font-size:11px;color:var(--ok)}
.live i{width:6px;height:6px;border-radius:50%;background:var(--ok);display:inline-block;animation:pulse 2s infinite}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.35}}
.grade{font-family:ui-monospace,monospace;font-weight:700}
footer{border-top:1px solid var(--line);color:var(--muted);font-size:12px;padding:20px 0;background:var(--panel2)}
@media(max-width:860px){.g4{grid-template-columns:1fr 1fr}.docwrap{grid-template-columns:1fr}.sidenav{display:none}.g2{grid-template-columns:1fr}
.hin{flex-wrap:wrap;gap:10px}nav{order:3;width:100%}nav a{margin-right:14px}.hright{margin-left:auto}}
"""


# ------------------------------------------------------------------ helpers
def e(text):
    return html.escape(str(text or ""), quote=True)


def rp(n):
    return f"{int(n):,}".replace(",", ".")


def now_wib():
    return datetime.now(WIB)


def nice_time(value):
    if not value:
        return "-"
    try:
        if isinstance(value, datetime):
            dt = value
        else:
            dt = datetime.strptime(str(value).replace("T", " ")[:19], "%Y-%m-%d %H:%M:%S")
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(WIB).strftime("%d %b %Y %H:%M WIB")
    except Exception:
        return str(value)


def me():
    uid = session.get("pid")
    if not uid:
        return None
    rows = db.q("SELECT * FROM participants WHERE id = ?", (uid,))
    return rows[0] if rows else None


def total_points(pid):
    rows = db.q("SELECT COALESCE(SUM(points),0) AS s FROM solves WHERE participant_id = ?", (pid,))
    return int(rows[0]["s"] or 0)


def points_for(code, n_before):
    base = LABS[code]["base"]
    return max(int(base * 0.3), int(base * (0.8 ** n_before)))


def lab_state(code, participant_id=None):
    pid = participant_id or session.get("pid")
    solves = db.q(
        "SELECT s.*, p.username, p.full_name FROM solves s "
        "JOIN participants p ON p.id = s.participant_id "
        "WHERE s.lab_code = ? ORDER BY s.id", (code,))
    mine = [s for s in solves if s["participant_id"] == pid] if pid else []
    n = len(solves)
    current = points_for(code, n)
    return dict(solves=solves, count=n, mine=mine[0] if mine else None, current=current)


def solves_by_participant():
    rows = db.q("SELECT participant_id, lab_code, points, created_at FROM solves")
    out = {}
    for r in rows:
        out.setdefault(r["participant_id"], {})[r["lab_code"]] = r
    return out


def leaderboard_rows():
    rows = db.q(
        "SELECT p.id, p.username, p.full_name, p.kelas, p.created_at, "
        "COALESCE(SUM(s.points),0) AS total, COUNT(s.id) AS solved, MAX(s.created_at) AS last_solve "
        "FROM participants p LEFT JOIN solves s ON s.participant_id = p.id "
        "GROUP BY p.id, p.username, p.full_name, p.kelas, p.created_at "
        "ORDER BY total DESC, solved DESC, p.created_at ASC, p.id ASC")
    per = solves_by_participant()
    out = []
    for r in rows:
        r = dict(r)
        labs = per.get(r["id"], {})
        r["total"] = int(r["total"] or 0)
        r["solved"] = int(r["solved"] or 0)
        r["nilai"] = min(100, round(r["total"] * 100 / BASE_TOTAL)) if BASE_TOTAL else 0
        r["lab_points"] = {code: (labs.get(code) or {}).get("points", 0) for code in LABS}
        r["last_solve"] = nice_time(r["last_solve"])
        out.append(r)
    return out


def local_only(fn):
    """Halaman guru: hanya boleh dibuka dari komputer server (localhost)."""
    @wraps(fn)
    def wrapper(*a, **kw):
        if request.remote_addr not in ("127.0.0.1", "::1", "::ffff:127.0.0.1"):
            abort(404)
        return fn(*a, **kw)
    return wrapper


def render(title, body, active=""):
    u = me()
    nav = ""
    right = ""
    if u:
        nav = f"""<nav>
          <a href="/labs" class="{'on' if active=='labs' else ''}">Program &amp; Lab</a>
          <a href="/materi" class="{'on' if active=='materi' else ''}">Materi</a>
          <a href="/leaderboard" class="{'on' if active=='lb' else ''}">Leaderboard</a>
          <a href="/akun" class="{'on' if active=='akun' else ''}">Akun Saya</a>
        </nav>"""
        initials = e((u.get("full_name") or u["username"])[:2].upper())
        right = f"""<div class="hright">
          <span class="badge acc mono">{rp(total_points(u['id']))} pts</span>
          <a href="/akun" style="display:flex;align-items:center;gap:6px" title="Buka Akun & Submit Flag">
            <span class="avatar">{initials}</span>
            <span class="small muted">{e(u['username'])}</span>
          </a>
          <a class="btn sm ghost" href="/keluar">Keluar</a></div>"""
    else:
        nav = '<nav><a href="/materi">Materi</a><a href="/leaderboard">Leaderboard</a></nav>'
        right = '<div class="hright"><a class="btn sm pri" href="/masuk">Masuk</a></div>'

    return f"""<!doctype html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} — NusaMart Bug Bounty</title><style>{CSS}</style></head>
<body><header><div class="wrap hin">
<a class="brand" href="/"><span class="m">N</span> NusaMart <span class="muted" style="font-weight:400">/ Security</span></a>
{nav}{right}
</div></header>
<main><div class="wrap">
{''.join(f'<div class="flash {c}">{m}</div>' for c, m in get_flashed_messages(with_categories=True))}
{body}
</div></main>
<footer><div class="wrap small">NusaMart Bug Bounty Program · Lab pembelajaran IDOR v2 ·
Mini Repeater · target hanya di jaringan kelas · data fiktif.</div></footer></body></html>"""


@app.after_request
def no_cache(resp):
    resp.headers["Cache-Control"] = "no-store, max-age=0"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "SAMEORIGIN"
    return resp


# ------------------------------------------------------------------ auth
@app.route("/masuk", methods=["GET", "POST"])
def masuk():
    if me():
        return redirect(url_for("labs"))
    err = ""
    uname_value = request.args.get("u", "").strip().lower()
    if request.method == "POST":
        uname = request.form.get("username", "").strip().lower()
        pwd = request.form.get("password", "")
        uname_value = uname
        rows = db.q("SELECT * FROM participants WHERE username = ?", (uname,))
        if rows and check_password_hash(rows[0]["pass_hash"], pwd):
            session.clear()
            session["pid"] = rows[0]["id"]
            flash(f"Selamat datang, {rows[0]['full_name'] or rows[0]['username']}. Selamat berburu!", "ok")
            return redirect(url_for("labs"))
        err = "Username atau password salah."
    body = f"""
    <div class="auth card">
      <h1 style="font-size:20px;margin:0 0 4px">Masuk ke portal</h1>
      <p class="muted small" style="margin:0 0 10px">Gunakan akun yang kamu daftarkan di kelas.</p>
      {f'<div class="flash err">{err}</div>' if err else ''}
      <form method="post">
        <label>Username</label><input name="username" value="{e(uname_value)}" required autofocus autocomplete="username">
        <label>Password</label><input type="password" name="password" required autocomplete="current-password">
        <button class="btn pri" style="width:100%;margin-top:16px;padding:10px">Masuk</button>
      </form>
      <p class="muted small" style="margin-top:14px">Belum punya akun?
        <a href="/daftar" style="color:var(--acc)">Daftar peserta</a></p>
    </div>"""
    return render("Masuk", body)


@app.route("/daftar", methods=["GET", "POST"])
def daftar():
    if me():
        return redirect(url_for("labs"))
    err = ""
    form = {"full_name": "", "username": "", "kelas": ""}
    if request.method == "POST":
        full_name = " ".join(request.form.get("full_name", "").split())
        uname = request.form.get("username", "").strip().lower()
        kelas = " ".join(request.form.get("kelas", "").split())[:30]
        pwd = request.form.get("password", "")
        pwd2 = request.form.get("password2", "")
        form = {"full_name": full_name, "username": uname, "kelas": kelas}

        if not NAME_RE.match(full_name):
            err = "Nama lengkap 3–60 karakter, hanya huruf, angka, spasi, titik, koma, dan tanda hubung."
        elif not USER_RE.match(uname):
            err = "Username 3–20 karakter: huruf kecil, angka, titik, atau garis bawah."
        elif len(pwd) < 4:
            err = "Password minimal 4 karakter."
        elif pwd != pwd2:
            err = "Konfirmasi password tidak sama."
        elif db.q("SELECT id FROM participants WHERE username = ?", (uname,)):
            err = "Username sudah dipakai. Pilih yang lain."
        else:
            try:
                db.x("INSERT INTO participants (username, full_name, kelas, pass_hash) VALUES (?,?,?,?)",
                     (uname, full_name, kelas, generate_password_hash(pwd)))
            except Exception as exc:
                low = str(exc).lower()
                if "unique" in low or "duplicate" in low:
                    err = "Username sudah dipakai. Pilih yang lain."
                else:
                    err = "Pendaftaran gagal. Coba lagi atau hubungi mentor."
            else:
                session.clear()
                flash("Pendaftaran berhasil. Silakan masuk dengan akun barumu.", "ok")
                return redirect(url_for("masuk", u=uname))
    body = f"""
    <div class="auth card">
      <h1 style="font-size:20px;margin:0 0 4px">Daftar peserta</h1>
      <p class="muted small" style="margin:0 0 10px">Nama lengkap dan username dipakai untuk menilai hasil labmu di leaderboard.</p>
      {f'<div class="flash err">{err}</div>' if err else ''}
      <form method="post">
        <label>Nama lengkap</label><input name="full_name" value="{e(form['full_name'])}" required autofocus maxlength="60" placeholder="Contoh: Rafi Pratama">
        <label>Username</label><input name="username" value="{e(form['username'])}" required minlength="3" maxlength="20" placeholder="Contoh: rafi_rpl1" autocomplete="username">
        <label>Kelas <span class="muted">(opsional)</span></label><input name="kelas" value="{e(form['kelas'])}" maxlength="30" placeholder="Contoh: XI RPL 1">
        <label>Password</label><input type="password" name="password" required minlength="4" autocomplete="new-password">
        <label>Ulangi password</label><input type="password" name="password2" required minlength="4" autocomplete="new-password">
        <button class="btn pri" style="width:100%;margin-top:16px;padding:10px">Buat akun</button>
      </form>
      <p class="muted small" style="margin-top:14px">Sudah punya akun?
        <a href="/masuk" style="color:var(--acc)">Masuk</a></p>
    </div>"""
    return render("Daftar", body)


@app.route("/keluar")
def keluar():
    session.clear()
    return redirect(url_for("index"))


# ------------------------------------------------------------------ pages
@app.route("/")
def index():
    host = request.host.split(":")[0]
    u = me()
    pl = db.q("SELECT COUNT(*) AS c FROM participants")[0]["c"]
    sv = db.q("SELECT COUNT(*) AS c FROM solves")[0]["c"]
    solved_by_me = db.q("SELECT COUNT(*) AS c FROM solves WHERE participant_id = ?",
                        (u["id"],))[0]["c"] if u else 0
    cta = (f'<a class="btn pri" href="/labs">Masuk ke program →</a>'
           if u else '<a class="btn pri" href="/daftar">Daftar sebagai hunter</a>')
    body = f"""
    <div class="prog">
      <span class="badge acc">PROGRAM PUBLIK · IDOR LAB V2</span>
      <h1>NusaMart Bug Bounty Program</h1>
      <p>Toko gadget NusaMart membuka program pengujian keamanan untuk kelas.
      Fokus program: <b>Insecure Direct Object Reference</b> pada invoice, profil, API pesanan,
      dan fitur pengembalian. Semua data adalah simulasi.</p>
      <div class="stats">
        <div>Hunter terdaftar<b>{pl}</b></div>
        <div>Temuan tervalidasi<b>{sv}</b></div>
        <div>Total hadiah<b>{rp(BASE_TOTAL)} pts</b></div>
        <div>Lab aktif<b>4</b></div>
      </div>
      <div class="hero-cta">{cta}<a class="btn" href="/materi">Baca materi</a></div>
    </div>

    <div class="grid g2">
      <div class="card">
        <h3 style="margin:0 0 8px;font-size:13px;text-transform:uppercase;letter-spacing:.5px;color:var(--muted)">Scope program</h3>
        <table class="tblcode">
          <thead><tr><th>Aset</th><th>Keterangan</th></tr></thead>
          <tbody>
            <tr><td class="mono">http://{host}:{TARGET_PORT}</td><td>NusaMart storefront &amp; akun</td></tr>
            <tr><td class="mono">/invoice/&lt;id&gt;</td><td>Dokumen invoice (LAB 1)</td></tr>
            <tr><td class="mono">/akun?user_id=</td><td>Profil pengguna (LAB 2)</td></tr>
            <tr><td class="mono">/api/v1/*</td><td>API pesanan &amp; retur (LAB 3, 4)</td></tr>
          </tbody>
        </table>
        <p class="small muted" style="margin-top:10px">Di luar scope: serangan DoS, phishing,
        dan pengujian ke sistem lain di jaringan sekolah.</p>
      </div>
      <div class="card">
        <h3 style="margin:0 0 8px;font-size:13px;text-transform:uppercase;letter-spacing:.5px;color:var(--muted)">Cara mulai</h3>
        <ol class="steps">
          <li>Daftar akun portal dengan nama lengkapmu (poin tersimpan per akun).</li>
          <li>Baca <a href="/materi" style="color:var(--acc)">materi</a> bagian 3–6.</li>
          <li>Buka target <span class="mono">http://{host}:{TARGET_PORT}</span>, login <span class="mono">budi / nusa2026</span>.</li>
          <li>Tangkap &amp; edit request lewat Mini Repeater: <span class="mono">http://{host}:{REPEATER_PORT}</span>.</li>
          <li>Submit flag di halaman lab. Yang pertama submit dapat poin penuh.</li>
        </ol>
        {f'<p class="small" style="color:var(--ok);margin-top:10px">Progresmu: {solved_by_me}/4 lab selesai · {rp(total_points(u["id"]))} pts</p>' if u else ''}
      </div>
    </div>"""
    return render("Program", body, "labs")


@app.route("/labs")
def labs():
    u = me()
    if not u:
        return redirect(url_for("masuk"))
    cards = []
    for code, l in LABS.items():
        st = lab_state(code)
        solved = bool(st["mine"])
        badge = ('<span class="badge ok">✓ Selesai</span>' if solved
                 else f'<span class="badge">{l["difficulty"]}</span>')
        pts = (f'<span class="points">+{st["mine"]["points"]} pts didapat</span>' if solved
               else f'<span class="points">hingga {st["current"]} pts</span>')
        mode_badge = ('<span class="badge acc">Bersama mentor</span>' if code == "LAB1"
                      else '<span class="badge">Mandiri</span>')
        cards.append(f"""
        <div class="lab">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px">
            <span class="no">LAB {l['no']}</span>{mode_badge}
          </div>
          <h3>{l['title']}</h3>
          <p>{l['topic']} — target <span class="mono" style="font-size:11.5px">{l['target']}</span></p>
          <div class="foot">{pts}
            <a class="btn sm {'pri' if not solved else ''}" href="/lab/{code}">{'Buka' if solved else 'Kerjakan'} →</a>
          </div>
        </div>""")
    body = f"""
    <div class="page-h">
      <div><h1>Program &amp; Lab</h1>
        <p>LAB 1 dikerjakan bersama mentor. LAB 2–4 praktik mandiri. Poin menurun setiap ada hunter lain yang solve.</p></div>
      <div class="card" style="padding:12px 16px"><span class="muted small">Poin kamu</span>
        <div class="mono" style="font-size:20px;font-weight:700">{rp(total_points(u['id']))}</div></div>
    </div>
    <div class="grid g2">{''.join(cards)}</div>
    <div class="card" style="margin-top:18px">
      <h3 style="margin:0 0 6px;font-size:13px">Aturan penilaian</h3>
      <ul class="steps" style="margin-top:0">
        <li>Flag unik per lab, format <code>FLAG{'{'}...{'}'}</code>.</li>
        <li>Solver pertama mendapat poin dasar penuh (100/200/300/500).</li>
        <li>Solver berikutnya mendapat 80% dari solver sebelumnya, minimal 30% poin dasar.</li>
        <li>Satu akun hanya bisa solve satu lab sekali; submit salah tetap dicatat untuk audit.</li>
        <li>Nilai akhir = total poinmu dibagi 1.100, dikali 100.</li>
      </ul>
    </div>"""
    return render("Program & Lab", body, "labs")


@app.route("/lab/<code>")
def lab(code):
    u = me()
    if not u:
        return redirect(url_for("masuk"))
    if code not in LABS:
        abort(404)
    l = LABS[code]
    st = lab_state(code)
    steps = "".join(f"<li>{s}</li>" for s in l["steps"])
    hints = "".join(f"""
      <details style="border:1px solid var(--line);border-radius:7px;padding:9px 12px;margin-bottom:8px;background:var(--panel2)">
        <summary style="cursor:pointer;font-size:12.5px;color:var(--warn)">Hint {i+1}</summary>
        <p class="small" style="margin:8px 0 0">{h}</p>
      </details>""" for i, h in enumerate(l["hints"]))

    if st["mine"]:
        status = f"""
        <div class="card solved" style="margin-bottom:14px">
          <b style="color:var(--ok)">Lab selesai.</b> Kamu mendapat <b>{st['mine']['points']} poin</b>
          pada {nice_time(st['mine']['created_at'])}. Total solve lab ini: {st['count']} hunter.
        </div>"""
        form = f"""<div class="card"><h3 style="margin-top:0">Flag</h3>
          <p class="mono" style="color:var(--ok)">{e(FLAGS[code])}</p>
          <p class="small muted">Sudah tercatat. Lanjut ke lab berikutnya.</p>
          <a class="btn" href="/labs">Kembali ke daftar lab</a></div>"""
    else:
        status = ""
        form = f"""
        <div class="card">
          <h3 style="margin-top:0">Submit flag</h3>
          <p class="small muted">Format <code>FLAG{'{'}...{'}'}</code>. Poin saat ini bila kamu solver ke-{st['count']+1}:
            <b style="color:var(--warn)">{st['current']} pts</b>.</p>
          <form method="post" action="/submit" class="flagform">
            <input type="hidden" name="code" value="{code}">
            <input name="flag" placeholder="FLAG{'{'}...{'}'}" required autocomplete="off">
            <button class="btn pri" type="submit">Submit</button>
          </form>
          <p class="small muted" style="margin:10px 0 0">{st['count']} hunter sudah menyelesaikan lab ini.</p>
        </div>"""

    poc_note = ""
    if code != "LAB1":
        poc_note = """<div class="callout warn">Langkah rinci (POC) lab ini tidak ditampilkan di portal.
        POC hanya bisa dibuka mentor dari komputer server.</div>"""

    body = f"""
    <div class="page-h">
      <div><h1>LAB {l['no']} — {l['title']}</h1>
        <p>{l['topic']} · {l['difficulty']} · {l['mode']}</p></div>
      <a class="btn" href="/labs">← Semua lab</a>
    </div>
    {status}
    <div class="grid g2">
      <div>
        <div class="card">
          <h3 style="margin-top:0;font-size:13px;text-transform:uppercase;letter-spacing:.5px;color:var(--muted)">Konteks</h3>
          <p style="margin:0 0 8px">{l['brief']}</p>
          <p class="small muted">Target: <span class="mono">{l['target']}</span></p>
        </div>
        <div class="card" style="margin-top:14px">
          <h3 style="margin-top:0;font-size:13px;text-transform:uppercase;letter-spacing:.5px;color:var(--muted)">Langkah</h3>
          <ol class="steps">{steps}</ol>
          {poc_note}
        </div>
        <div class="card" style="margin-top:14px">
          <h3 style="margin-top:0;font-size:13px;text-transform:uppercase;letter-spacing:.5px;color:var(--muted)">Hint (buka jika buntu)</h3>
          {hints}
        </div>
      </div>
      <div>
        {form}
        <div class="card" style="margin-top:14px">
          <h3 style="margin-top:0;font-size:13px;text-transform:uppercase;letter-spacing:.5px;color:var(--muted)">Alat</h3>
          <p class="small muted" style="margin:0 0 8px">Mini Repeater: buka <span class="mono">http://{request.host.split(':')[0]}:{REPEATER_PORT}</span></p>
          <a class="btn sm" href="/materi#tools">Cara pakai Mini Repeater</a>
          <a class="btn sm" href="/materi#laporan" style="margin-left:6px">Format laporan</a>
        </div>
        <div class="card" style="margin-top:14px">
          <h3 style="margin-top:0;font-size:13px;text-transform:uppercase;letter-spacing:.5px;color:var(--muted)">Papan lab</h3>
          <table><thead><tr><th>#</th><th>Hunter</th><th style="text-align:right">Poin</th></tr></thead>
          <tbody>{''.join(f'<tr><td class="mono">{i+1}</td><td>{e(s["full_name"] or s["username"])} <span class="muted small">@{e(s["username"])}</span></td><td style="text-align:right" class="mono">{s["points"]}</td></tr>' for i, s in enumerate(st['solves'])) or '<tr><td colspan="3" class="muted small">Belum ada yang solve.</td></tr>'}</tbody></table>
        </div>
      </div>
    </div>"""
    return render(f"LAB {l['no']}", body, "labs")


@app.route("/submit", methods=["POST"])
def submit():
    u = me()
    if not u:
        return redirect(url_for("masuk"))
    code = request.form.get("code", "")
    flag = request.form.get("flag", "").strip()
    next_url = request.form.get("next") or url_for("lab", code=code)
    if code not in LABS:
        abort(404)
    if not flag:
        flash("Flag tidak boleh kosong.", "err")
        return redirect(next_url)

    if debounce_recent(u["id"], code):
        flash("Terlalu banyak percobaan. Tunggu beberapa detik.", "err")
        return redirect(next_url)

    correct = hmac.compare_digest(flag, FLAGS[code])
    db.x("INSERT INTO submissions (participant_id, lab_code, submitted_flag, correct) VALUES (?,?,?,?)",
         (u["id"], code, flag[:190], 1 if correct else 0))

    if not correct:
        flash("Flag salah. Periksa lagi endpoint dan objek yang kamu akses.", "err")
        return redirect(next_url)

    with db.LOCK:
        if db.q("SELECT id FROM solves WHERE lab_code = ? AND participant_id = ?", (code, u["id"])):
            flash("Kamu sudah menyelesaikan lab ini.", "err")
            return redirect(next_url)
        n_before = db.q("SELECT COUNT(*) AS c FROM solves WHERE lab_code = ?", (code,))[0]["c"]
        pts = points_for(code, n_before)
        try:
            db.x("INSERT INTO solves (lab_code, participant_id, points) VALUES (?,?,?)", (code, u["id"], pts))
        except Exception:
            flash("Kamu sudah menyelesaikan lab ini.", "err")
            return redirect(next_url)
    flash(f"Benar! +{pts} poin untuk {code}. Kamu solver ke-{n_before + 1} untuk lab ini.", "ok")
    return redirect(next_url)


@app.route("/akun")
def akun():
    u = me()
    if not u:
        return redirect(url_for("masuk"))
    
    solves_raw = db.q("SELECT * FROM solves WHERE participant_id = ?", (u["id"],))
    solved_map = {s["lab_code"]: s for s in solves_raw}
    pts_total = sum(s["points"] for s in solves_raw)
    nilai = min(100, round(pts_total * 100 / BASE_TOTAL)) if BASE_TOTAL else 0
    subs = db.q("SELECT * FROM submissions WHERE participant_id = ? ORDER BY id DESC LIMIT 10", (u["id"],))
    
    lab_rows = []
    lab_options = []
    for code, l in LABS.items():
        st = lab_state(code)
        if code in solved_map:
            s = solved_map[code]
            lab_rows.append(f"""<tr>
              <td class="mono"><b>{code}</b></td>
              <td><b>{l['title']}</b><div class="muted small">{l['topic']} · {l['difficulty']}</div></td>
              <td class="mono">{l['base']}</td>
              <td><span class="badge ok">✓ Selesai (+{s['points']} pts)</span><div class="muted small">{nice_time(s['created_at'])}</div></td>
              <td><a class="btn sm" href="/lab/{code}">Lihat</a></td>
            </tr>""")
            lab_options.append(f'<option value="{code}" disabled>{code} — {l["title"]} (Sudah Selesai ✓)</option>')
        else:
            lab_rows.append(f"""<tr>
              <td class="mono"><b>{code}</b></td>
              <td><b>{l['title']}</b><div class="muted small">{l['topic']} · {l['difficulty']}</div></td>
              <td class="mono">{l['base']}</td>
              <td><span class="badge">Belum Selesai (tersedia {st['current']} pts)</span></td>
              <td><a class="btn sm pri" href="/lab/{code}">Kerjakan</a></td>
            </tr>""")
            lab_options.append(f'<option value="{code}">{code} — {l["title"]} (hingga {st["current"]} pts)</option>')
    
    sub_rows = []
    for s in subs:
        c_badge = '<span class="badge ok">Benar ✓</span>' if s["correct"] else '<span class="badge bad">Salah ✗</span>'
        flag_val = e(s["submitted_flag"][:35] + ("..." if len(s["submitted_flag"]) > 35 else ""))
        sub_rows.append(f"""<tr>
          <td class="small muted">{nice_time(s['created_at'])}</td>
          <td class="mono"><b>{s['lab_code']}</b></td>
          <td class="mono small">{flag_val}</td>
          <td>{c_badge}</td>
        </tr>""")
    
    body = f"""
    <div class="page-h">
      <div>
        <h1>Akun Peserta &amp; Menu Submit Flag</h1>
        <p>Pantau progres, perolehan nilai, dan submit flag lab langsung ke scoreboard real-time.</p>
      </div>
      <a class="btn" href="/leaderboard">Lihat Leaderboard Kelas →</a>
    </div>

    <div class="grid g2" style="margin-bottom:20px">
      <div class="card">
        <h3 style="margin:0 0 12px;font-size:14px;text-transform:uppercase;letter-spacing:.5px;color:var(--muted)">Data Profil Hunter</h3>
        <dl class="kv" style="display:grid;grid-template-columns:130px 1fr;gap:8px 14px;font-size:13.5px">
          <dt class="muted">Nama Lengkap</dt><dd><b>{e(u['full_name'] or '-')}</b></dd>
          <dt class="muted">Username</dt><dd class="mono">@{e(u['username'])}</dd>
          <dt class="muted">Kelas</dt><dd>{e(u['kelas'] or 'Umum / Kelas Reguler')}</dd>
          <dt class="muted">Terdaftar Pada</dt><dd class="small muted">{nice_time(u['created_at'])}</dd>
          <dt class="muted">Total Poin</dt><dd><span class="badge acc mono" style="font-size:13px;font-weight:700">{rp(pts_total)} pts</span></dd>
          <dt class="muted">Nilai Akhir</dt><dd><span class="mono" style="font-size:16px;font-weight:800;color:var(--ok)">{nilai} / 100</span></dd>
        </dl>
      </div>

      <div class="card" style="border-color:#2a4f6e;background:linear-gradient(145deg, #101a24, #0b131a)">
        <h3 style="margin:0 0 6px;font-size:15px;color:var(--acc)">🚩 Menu Submit Flag Terpusat</h3>
        <p class="small muted" style="margin:0 0 14px">Pilih lab target dan masukkan flag yang kamu temukan. Skor terhitung otomatis sesuai konfigurasi dan langsung masuk ke leaderboard.</p>
        <form method="post" action="/submit" class="grid" style="gap:10px">
          <input type="hidden" name="next" value="/akun">
          <div>
            <label style="margin:0 0 4px">Pilih Lab Target:</label>
            <select name="code" required style="padding:9px">
              {''.join(lab_options)}
            </select>
          </div>
          <div>
            <label style="margin:6px 0 4px">Kode Flag (format: <code>FLAG{{...}}</code>):</label>
            <input name="flag" placeholder="FLAG{{...}}" required autocomplete="off">
          </div>
          <button class="btn pri" type="submit" style="margin-top:6px;padding:9px">Kirim Flag &amp; Catat Skor</button>
        </form>
      </div>
    </div>

    <div class="card" style="margin-bottom:20px">
      <h3 style="margin:0 0 10px;font-size:14px;text-transform:uppercase;letter-spacing:.5px;color:var(--muted)">Status Pengerjaan 4 Lab</h3>
      <table class="tblcode">
        <thead>
          <tr>
            <th>Kode</th>
            <th>Judul Lab &amp; Topik</th>
            <th>Poin Dasar</th>
            <th>Status Pengerjaan</th>
            <th>Aksi</th>
          </tr>
        </thead>
        <tbody>
          {''.join(lab_rows)}
        </tbody>
      </table>
    </div>

    <div class="card">
      <h3 style="margin:0 0 10px;font-size:14px;text-transform:uppercase;letter-spacing:.5px;color:var(--muted)">Riwayat Pengiriman Flag Terakhir</h3>
      <table>
        <thead>
          <tr>
            <th>Waktu Submit</th>
            <th>Target Lab</th>
            <th>Flag yang Dikirim</th>
            <th>Status Verifikasi</th>
          </tr>
        </thead>
        <tbody>
          {''.join(sub_rows) or '<tr><td colspan="4" class="muted small" style="padding:16px">Belum ada percobaan pengiriman flag.</td></tr>'}
        </tbody>
      </table>
    </div>
    """
    return render("Akun Saya & Submit Flag", body, "akun")


LAST_SUBMIT = {}


def debounce_recent(pid, code):
    key = (pid, code)
    now = datetime.now().timestamp()
    prev = LAST_SUBMIT.get(key)
    LAST_SUBMIT[key] = now
    return bool(prev and now - prev < 2)


def lb_row_html(i, r, my_id):
    is_me = r["id"] == my_id
    name = e(r["full_name"] or r["username"])
    uname = e(r["username"])
    kelas = f'<span class="muted small"> · {e(r["kelas"])}</span>' if r.get("kelas") else ""
    badge = ' <span class="badge ok">kamu</span>' if is_me else ""
    style = ' style="background:#0f1a24"' if is_me else ""
    return (f'<tr{style}><td class="mono" style="width:50px">{i}</td>'
            f'<td><b>{name}</b>{badge}<div class="muted small">@{uname}{kelas}</div></td>'
            f'<td class="mono">{r["solved"]}</td>'
            f'<td class="mono" style="text-align:right;color:var(--warn);font-weight:700">{rp(r["total"])}</td>'
            f'<td class="mono" style="text-align:right">{r["nilai"]}</td></tr>')


LB_JS = """
<script>
(function(){
  var body = document.getElementById('lb-body');
  var stamp = document.getElementById('lb-updated');
  function cell(tr, text, cls, align){
    var td = document.createElement('td');
    td.textContent = text;
    if (cls) td.className = cls;
    if (align) td.style.textAlign = align;
    tr.appendChild(td);
    return td;
  }
  function render(rows){
    body.innerHTML = '';
    if (!rows.length) {
      var tr = document.createElement('tr');
      var td = cell(tr, 'Belum ada peserta.', 'muted');
      td.colSpan = 5; td.style.padding = '20px';
      body.appendChild(tr); return;
    }
    rows.forEach(function(r, i){
      var tr = document.createElement('tr');
      if (r.me) tr.style.background = '#0f1a24';
      cell(tr, String(i + 1), 'mono');
      var name = cell(tr, '');
      var b = document.createElement('b'); b.textContent = r.name; name.appendChild(b);
      if (r.me) {
        var badge = document.createElement('span');
        badge.className = 'badge ok'; badge.textContent = 'kamu';
        badge.style.marginLeft = '6px'; name.appendChild(badge);
      }
      var sub = document.createElement('div');
      sub.className = 'muted small'; sub.textContent = '@' + r.username + (r.kelas ? ' · ' + r.kelas : '');
      name.appendChild(sub);
      cell(tr, String(r.solved), 'mono');
      cell(tr, r.total_fmt, 'mono', 'right').style.color = 'var(--warn)';
      cell(tr, String(r.nilai), 'mono', 'right');
      body.appendChild(tr);
    });
  }
  function refresh(){
    fetch('/api/leaderboard', {cache:'no-store'})
      .then(function(r){ return r.json(); })
      .then(function(d){ render(d.rows); if (stamp) stamp.textContent = 'diperbarui ' + d.updated; })
      .catch(function(){});
  }
  refresh();
  setInterval(refresh, 4000);
})();
</script>
"""


@app.route("/leaderboard")
def leaderboard():
    rows = leaderboard_rows()
    u = me()
    my_id = u["id"] if u else -1
    trs = "".join(lb_row_html(i + 1, r, my_id) for i, r in enumerate(rows))
    body = f"""
    <div class="page-h"><div><h1>Leaderboard kelas</h1>
      <p>Poin dihitung dari solve lab. Semakin cepat, semakin besar. <span class="live"><i></i>real-time</span>
      · <span class="muted small" id="lb-updated">memuat…</span></p></div>
      <a class="btn" href="/labs">Ke lab</a></div>
    <div class="card" style="padding:6px 0">
      <table><thead><tr><th>#</th><th>Hunter</th><th>Lab selesai</th><th style="text-align:right">Total poin</th><th style="text-align:right">Nilai</th></tr></thead>
      <tbody id="lb-body">{trs or '<tr><td colspan="5" class="muted" style="padding:20px">Belum ada peserta.</td></tr>'}</tbody></table>
    </div>
    <p class="small muted" style="margin-top:12px">Nilai = total poin ÷ 1.100 × 100. Semua akun yang sudah register tampil di sini.</p>
    {LB_JS}"""
    return render("Leaderboard", body, "lb")


@app.route("/api/leaderboard")
def api_leaderboard():
    u = me()
    my_id = u["id"] if u else -1
    rows = [{
        "name": r["full_name"] or r["username"],
        "username": r["username"],
        "kelas": r.get("kelas") or "",
        "solved": r["solved"],
        "total": r["total"],
        "total_fmt": rp(r["total"]),
        "nilai": r["nilai"],
        "me": r["id"] == my_id,
    } for r in leaderboard_rows()]
    return jsonify(updated=now_wib().strftime("%H:%M:%S WIB"), count=len(rows), rows=rows)


@app.route("/materi")
def materi():
    nav = [(s, t) for s, t in [
        ("tujuan", "1. Tujuan"), ("ulasan", "2. Ulasan"), ("anatomi", "3. Anatomi request"),
        ("konsep", "4. IDOR & BOLA"), ("nyata", "5. Kasus nyata"), ("tools", "6. Mini Repeater"),
        ("lab1", "7. Lab 1 (Praktik Bersama)"),
        ("mitigasi", "8. Mitigasi"), ("laporan", "9. Format Laporan"),
        ("etika", "10. Etika & Hukum"), ("referensi", "11. Referensi")]]
    side = "".join(f'<a href="#{s}">{t}</a>' for s, t in nav)
    body = f"""
    <div class="page-h"><div><h1>Materi IDOR v2</h1>
      <p>Dari manipulasi parameter hingga nested object. LAB 1 dipandu bersama; LAB 2–4 praktik mandiri.</p></div>
      <a class="btn" href="/labs">Kerjakan lab →</a></div>
    <div class="docwrap">
      <aside class="sidenav">{side}</aside>
      <div class="card">{MATERI_HTML}</div>
    </div>"""
    return render("Materi", body, "materi")


# ------------------------------------------------------------------ guru (localhost only)
@app.route("/poc")
@local_only
def poc_page():
    body = """
    <div class="page-h"><div><h1>POC Praktik Lab (Instruktur)</h1>
      <p>Dokumentasi teknis POC disimpan dalam berkas teks lokal di server demi keamanan kelas.</p></div>
      <a class="btn" href="/guru/nilai">Rekap nilai →</a></div>
    <div class="card">
      <h3 style="margin-top:0">Berkas POC Tersimpan Offline (Tidak Dapat Diakses via IP)</h3>
      <p>Sesuai protokol keamanan praktik, langkah eksploitasi (POC) LAB 2, 3, dan 4 tidak ditampilkan di web portal dan tidak dapat diakses dari IP jaringan peserta. File teks POC tersedia di folder lokal server:</p>
      <ul>
        <li><code>poc/poc_lab2.txt</code> — Query Parameter IDOR (/akun?user_id=4)</li>
        <li><code>poc/poc_lab3.txt</code> — Header Trust API IDOR (X-User-Id: 6)</li>
        <li><code>poc/poc_lab4.txt</code> — Nested Object JSON IDOR (/api/v1/returns)</li>
      </ul>
      <p class="small muted">Instruktur dapat membaca berkas di atas secara langsung melalui terminal server (misal: <code>cat poc/poc_lab2.txt</code>).</p>
    </div>"""
    return render("POC Praktik Lab", body)


@app.route("/guru/nilai")
@local_only
def guru_nilai():
    rows = leaderboard_rows()
    trs = []
    for i, r in enumerate(rows):
        labs = "".join(
            f'<td class="mono" style="text-align:center">{r["lab_points"][c] or "–"}</td>' for c in LABS)
        trs.append(f"""<tr><td class="mono">{i+1}</td><td>{e(r['full_name'] or '-')}</td>
          <td class="mono">@{e(r['username'])}</td><td class="small">{e(r.get('kelas') or '-')}</td>
          {labs}<td class="mono" style="text-align:right">{rp(r['total'])}</td>
          <td class="mono grade" style="text-align:right">{r['nilai']}</td></tr>""")
    body = f"""
    <div class="page-h"><div><h1>Rekap Nilai Kelas</h1>
      <p>Hanya dari localhost · {len(rows)} peserta terdaftar · nilai = total poin ÷ 1.100 × 100.</p></div>
      <a class="btn" href="/guru/nilai.csv">Unduh CSV</a></div>
    <div class="card" style="padding:6px 0;overflow-x:auto">
      <table><thead><tr><th>#</th><th>Nama lengkap</th><th>Username</th><th>Kelas</th>
      <th style="text-align:center">L1</th><th style="text-align:center">L2</th>
      <th style="text-align:center">L3</th><th style="text-align:center">L4</th>
      <th style="text-align:right">Poin</th><th style="text-align:right">Nilai</th></tr></thead>
      <tbody>{''.join(trs) or '<tr><td colspan="10" class="muted" style="padding:20px">Belum ada peserta.</td></tr>'}</tbody></table>
    </div>
    <p class="small muted" style="margin-top:12px">Akun muncul otomatis setelah siswa register, walau belum solve lab.</p>"""
    return render("Rekap Nilai", body)


@app.route("/guru/nilai.csv")
@local_only
def guru_nilai_csv():
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["No", "Nama Lengkap", "Username", "Kelas", "LAB1", "LAB2", "LAB3", "LAB4",
                "Total Poin", "Lab Selesai", "Nilai", "Terakhir Solve"])
    for i, r in enumerate(leaderboard_rows()):
        w.writerow([i + 1, r["full_name"], r["username"], r.get("kelas") or "",
                    r["lab_points"]["LAB1"], r["lab_points"]["LAB2"],
                    r["lab_points"]["LAB3"], r["lab_points"]["LAB4"],
                    r["total"], r["solved"], r["nilai"], r["last_solve"]])
    return Response("\ufeff" + out.getvalue(), mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=nilai-idor-v2.csv"})


@app.errorhandler(404)
def nf(_e):
    return render("404", '<div class="card" style="max-width:480px;margin:40px auto;text-align:center">'
                         '<h2>404 — tidak ditemukan</h2><p class="muted small">Halaman atau lab tidak ada.</p>'
                         '<a class="btn pri" href="/labs">Ke daftar lab</a></div>'), 404


if __name__ == "__main__":
    if "--initdb" in sys.argv:
        db.init()
        print(f"Database siap ({db.BACKEND}).")
        sys.exit(0)
    if "--reset" in sys.argv:
        db.reset()
        print(f"Database direset ({db.BACKEND}). Semua peserta & solve dihapus.")
        sys.exit(0)
    db.init()
    port = int(os.environ.get("PORT", "5000"))
    print(f"Portal berjalan di http://0.0.0.0:{port} (DB: {db.BACKEND})")
    app.run(host="0.0.0.0", port=port, debug=False, threaded=True)
