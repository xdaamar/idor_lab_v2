#!/usr/bin/env python3
"""
IDOR LAB V2 — Script Setup Otomatis & Single-File Launcher
Menyiapkan seluruh kebutuhan lab IDOR v2 dalam 1 kali eksekusi:
- Memeriksa dependensi Python (Flask, requests, urllib3, sqlite3, tkinter)
- Menginisialisasi database target (NusaMart) & database platform (Scoreboard)
- Menjalankan Web Target (:9000), Portal Peserta (:5000), dan Mini Repeater (:8081)
- Menampilkan IP LAN & panduan akses untuk peserta dan instruktur
"""
import os
import signal
import socket
import subprocess
import sys
import time

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT_DIR)


def print_banner():
    banner = r"""
======================================================================
         ___ ____   ___  ____    _        _    ____   __   ______  
        |_ _|  _ \ / _ \|  _ \  | |      / \  | __ )  \ \ / /___ \ 
         | || | | | | | | |_) | | |     / _ \ |  _ \   \ V /  __) |
         | || |_| | |_| |  _ <  | |___ / ___ \| |_) |   | |  / __/ 
        |___|____/ \___/|_| \_\ |_____/_/   \_\____/    |_| |_____|
                                                     
            Lab Keamanan Siber: IDOR & Request Manipulation
                 (NusaMart E-Commerce & Bug Bounty)
======================================================================
"""
    print(banner)


def check_and_install_dependencies():
    print("[*] Memeriksa dependensi Python...")
    required = ["flask", "requests", "urllib3"]
    missing = []
    for pkg in required:
        try:
            __import__(pkg)
        except ImportError:
            missing.append(pkg)

    if missing:
        print(f"[!] Paket belum terpasang: {', '.join(missing)}")
        print("[*] Mengunduh dan memasang paket secara otomatis...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", *missing])
            print("[+] Seluruh dependensi berhasil dipasang!")
        except Exception as e:
            print(f"[-] Gagal memasang otomatis: {e}")
            print(f"    Silakan jalankan manual: pip install {' '.join(missing)}")
            sys.exit(1)
    else:
        print("[+] Semua library utama (Flask, Requests, Urllib3) siap digunakan.")

    # Cek tkinter
    try:
        import tkinter
        print("[+] GUI Tkinter terdeteksi (Dukungan Mini Repeater GUI aktif).")
    except ImportError:
        print("[!] Peringatan: python3-tk belum terpasang. Mini Repeater GUI mungkin membutuhkan:")
        print("    sudo apt install python3-tk (di Ubuntu/Debian/Kali)")


def get_lan_ip():
    """Mendapatkan alamat IP jaringan lokal komputer ini."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def init_databases():
    """Inisialisasi database platform dan database target NusaMart."""
    print("[*] Menyiapkan database lab...")
    os.makedirs(os.path.join(ROOT_DIR, "data"), exist_ok=True)
    os.makedirs(os.path.join(ROOT_DIR, "logs"), exist_ok=True)

    # 1. Init Platform DB
    try:
        import importlib.util
        db_spec = importlib.util.spec_from_file_location("platform_db", os.path.join(ROOT_DIR, "platform", "db.py"))
        platform_db = importlib.util.module_from_spec(db_spec)
        db_spec.loader.exec_module(platform_db)
        platform_db.init()
        print(f"[+] Database platform berhasil diinisialisasi ({platform_db.BACKEND}).")
    except Exception as e:
        print(f"[-] Gagal inisialisasi database platform: {e}")
        sys.exit(1)

    # 2. Init Target DB (NusaMart)
    try:
        target_spec = importlib.util.spec_from_file_location("target_app", os.path.join(ROOT_DIR, "target", "app.py"))
        target_app = importlib.util.module_from_spec(target_spec)
        target_spec.loader.exec_module(target_app)
        target_app.init_db()
        print("[+] Database NusaMart berhasil diinisialisasi & di-seed.")
    except Exception as e:
        print(f"[-] Gagal inisialisasi database target: {e}")
        sys.exit(1)


def is_port_in_use(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(("127.0.0.1", port)) == 0


def launch_services():
    processes = []
    ip = get_lan_ip()

    def kill_processes(_sig=None, _frame=None):
        print("\n[*] Menghentikan seluruh proses lab...")
        for p in processes:
            try:
                p.terminate()
                p.wait(timeout=2)
            except Exception:
                try:
                    p.kill()
                except Exception:
                    pass
        print("[+] Seluruh proses lab telah dihentikan. Sampai jumpa!")
        sys.exit(0)

    signal.signal(signal.SIGINT, kill_processes)
    signal.signal(signal.SIGTERM, kill_processes)

    # Cek ketersediaan port
    if is_port_in_use(5000) or is_port_in_use(9000):
        print("[!] Port 5000 atau 9000 sedang digunakan oleh proses lain!")
        print("    Periksa atau hentikan proses: fuser -k 5000/tcp 9000/tcp")
        choice = input("    Coba matikan proses di port tersebut sekarang? (y/N): ").strip().lower()
        if choice == "y":
            subprocess.run(["fuser", "-k", "5000/tcp", "9000/tcp"], capture_output=True)
            time.sleep(1)
        else:
            print("[-] Pembatalan: lab tidak dapat berjalan dengan port yang bentrok.")
            sys.exit(1)

    target_log = open(os.path.join(ROOT_DIR, "logs", "target.log"), "w", encoding="utf-8")
    platform_log = open(os.path.join(ROOT_DIR, "logs", "platform.log"), "w", encoding="utf-8")

    print("[*] Menjalankan Target NusaMart (:9000)...")
    p_target = subprocess.Popen(
        [sys.executable, os.path.join(ROOT_DIR, "target", "app.py")],
        stdout=target_log, stderr=subprocess.STREQUAL if hasattr(subprocess, "STREQUAL") else target_log
    )
    processes.append(p_target)

    print("[*] Menjalankan Portal Peserta & Scoreboard (:5000)...")
    p_platform = subprocess.Popen(
        [sys.executable, os.path.join(ROOT_DIR, "platform", "app.py")],
        stdout=platform_log, stderr=platform_log
    )
    processes.append(p_platform)

    # Jalankan Mini Repeater jika GUI tersedia dan tidak memakai parameter --no-proxy
    if "--no-proxy" not in sys.argv:
        if os.environ.get("DISPLAY") or sys.platform in ("win32", "darwin"):
            print("[*] Menjalankan Mini Repeater GUI (:8081)...")
            repeater_log = open(os.path.join(ROOT_DIR, "logs", "mini_repeater.log"), "w", encoding="utf-8")
            p_repeater = subprocess.Popen(
                [sys.executable, os.path.join(ROOT_DIR, "tools", "mini_repeater", "mini_repeater.py")],
                stdout=repeater_log, stderr=repeater_log
            )
            processes.append(p_repeater)
        else:
            print("[i] Sesi headless/tanpa desktop (DISPLAY kosong). Mini Repeater GUI tidak dijalankan.")
            print("    Peserta dapat menjalankan Mini Repeater secara mandiri di komputer masing-masing.")

    time.sleep(1.5)

    print("\n" + "=" * 68)
    print("  STATUS LAB IDOR V2: AKTIF & SIAP DIGUNAKAN")
    print("=" * 68)
    print(f"  1. Portal Peserta (Materi, Flag, Scoreboard) : http://{ip}:5000")
    print(f"  2. Toko Target NusaMart                      : http://{ip}:9000")
    print(f"  3. Mini Repeater (Reverse Proxy)             : http://{ip}:8081")
    print("-" * 68)
    print("  KREDENSIAL LOGIN TARGET NUSAMART:")
    print("  - Username: budi     | Password: nusa2026 (Akun Praktik Utama)")
    print("  - Username: rina     | Password: nusa2026 (Korban LAB 1 & 2)")
    print("  - Username: siti     | Password: nusa2026")
    print("  - Username: dewi     | Password: nusa2026")
    print("-" * 68)
    print("  AKUN PORTAL PESERTA:")
    print("  - Peserta langsung membuat akun sendiri melalui menu 'Daftar'")
    print("  - Pantau progres & submit flag melalui menu 'Akun Saya'")
    print("=" * 68)
    print("\nTekan [Ctrl + C] untuk mematikan seluruh layanan lab.\n")

    while True:
        time.sleep(1)


def main():
    print_banner()

    if "--reset" in sys.argv:
        import importlib.util
        print("[!] Melakukan reset total database platform & target...")
        db_spec = importlib.util.spec_from_file_location("platform_db", os.path.join(ROOT_DIR, "platform", "db.py"))
        platform_db = importlib.util.module_from_spec(db_spec)
        db_spec.loader.exec_module(platform_db)
        platform_db.reset()
        target_spec = importlib.util.spec_from_file_location("target_app", os.path.join(ROOT_DIR, "target", "app.py"))
        target_app = importlib.util.module_from_spec(target_spec)
        target_spec.loader.exec_module(target_app)
        target_app.init_db()
        print("[+] Reset selesai! Semua tabel dan data lab kembali ke awal.")
        sys.exit(0)

    check_and_install_dependencies()
    init_databases()

    if "--init-only" in sys.argv:
        print("[+] Setup selesai (--init-only aktif). Layanan tidak dijalankan.")
        sys.exit(0)

    launch_services()


if __name__ == "__main__":
    main()
