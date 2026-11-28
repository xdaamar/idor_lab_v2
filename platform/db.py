"""Koneksi database platform. MySQL kalau tersedia, fallback SQLite otomatis."""
import os
import sqlite3
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MYSQL = dict(
    host=os.environ.get("LAB_DB_HOST", "127.0.0.1"),
    user=os.environ.get("LAB_DB_USER", "idorlab"),
    password=os.environ.get("LAB_DB_PASS", "idorlab123"),
    database=os.environ.get("LAB_DB_NAME", "idor_lab_v2"),
    port=int(os.environ.get("LAB_DB_PORT", "3306")),
)
SQLITE_PATH = os.path.abspath(os.path.join(ROOT, "data", "platform.db"))
BACKEND = "sqlite"
LOCK = threading.RLock()


def _try_mysql():
    try:
        import pymysql
        conn = pymysql.connect(connect_timeout=2, **MYSQL)
        return conn
    except Exception:
        return None


_conn = _try_mysql()
if _conn is not None:
    BACKEND = "mysql"


_local = threading.local()


def _sqlite():
    if not hasattr(_local, "conn") or _local.conn is None:
        os.makedirs(os.path.dirname(SQLITE_PATH), exist_ok=True)
        c = sqlite3.connect(SQLITE_PATH, timeout=15)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys = ON")
        c.execute("PRAGMA busy_timeout = 10000")
        c.execute("PRAGMA journal_mode = WAL")
        _local.conn = c
    return _local.conn


def conn():
    global _conn, BACKEND
    if BACKEND == "mysql":
        try:
            _conn.ping(reconnect=True)
            return _conn
        except Exception:
            pass
    if BACKEND == "sqlite":
        return _sqlite()
    if _conn is None:
        _conn = _sqlite()
    return _conn


def q(sql, args=()):
    """SELECT -> list[dict]. Placeholder ? dinormalisasi ke %s untuk MySQL."""
    with LOCK:
        c = conn()
        if BACKEND == "mysql":
            sql = sql.replace("?", "%s")
        cur = c.cursor()
        try:
            cur.execute(sql, args)
            rows = cur.fetchall()
            if BACKEND == "mysql":
                cols = [d[0] for d in cur.description] if cur.description else []
                return [dict(zip(cols, r)) for r in rows]
            return [dict(r) for r in rows]
        finally:
            cur.close()


def x(sql, args=()):
    """INSERT/UPDATE/DELETE + commit. Return lastrowid."""
    with LOCK:
        c = conn()
        if BACKEND == "mysql":
            sql = sql.replace("?", "%s")
        cur = c.cursor()
        try:
            cur.execute(sql, args)
            c.commit()
            return cur.lastrowid
        finally:
            cur.close()


def _columns(table):
    if BACKEND == "mysql":
        rows = q(f"SHOW COLUMNS FROM {table}")
        return {r["Field"] for r in rows}
    rows = q(f"PRAGMA table_info({table})")
    return {r["name"] for r in rows}


def migrate():
    """Tambahkan kolom baru tanpa menghapus akun yang sudah terdaftar."""
    cols = _columns("participants")
    if BACKEND == "mysql":
        if "full_name" not in cols:
            x("ALTER TABLE participants ADD COLUMN full_name VARCHAR(80) NOT NULL DEFAULT ''")
        if "kelas" not in cols:
            x("ALTER TABLE participants ADD COLUMN kelas VARCHAR(40) NOT NULL DEFAULT ''")
    else:
        if "full_name" not in cols:
            x("ALTER TABLE participants ADD COLUMN full_name TEXT NOT NULL DEFAULT ''")
        if "kelas" not in cols:
            x("ALTER TABLE participants ADD COLUMN kelas TEXT NOT NULL DEFAULT ''")


def init():
    path = os.path.join(ROOT, "sql", f"schema_{BACKEND}.sql")
    with open(path, "r", encoding="utf-8") as f:
        script = f.read()
    c = conn()
    if BACKEND == "mysql":
        cur = c.cursor()
        for chunk in script.split(";"):
            if chunk.strip():
                cur.execute(chunk)
        c.commit()
    else:
        c.executescript(script)
        c.commit()
    migrate()


def reset():
    """Hapus semua tabel platform lalu buat ulang dari seed."""
    c = conn()
    with LOCK:
        if BACKEND == "mysql":
            cur = c.cursor()
            for table in ("submissions", "solves", "labs", "participants"):
                cur.execute(f"DROP TABLE IF EXISTS {table}")
            c.commit()
        else:
            c.executescript(
                "DROP TABLE IF EXISTS submissions; DROP TABLE IF EXISTS solves;"
                "DROP TABLE IF EXISTS labs; DROP TABLE IF EXISTS participants;"
            )
            c.commit()
    init()
