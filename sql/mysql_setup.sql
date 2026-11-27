-- =========================================================
-- Setup MySQL/MariaDB untuk IDOR LAB V2 (jalankan sebagai root)
--   sudo mysql < sql/mysql_setup.sql
-- =========================================================
CREATE DATABASE IF NOT EXISTS idor_lab_v2
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'idorlab'@'localhost' IDENTIFIED BY 'idorlab123';
CREATE USER IF NOT EXISTS 'idorlab'@'%' IDENTIFIED BY 'idorlab123';

GRANT ALL PRIVILEGES ON idor_lab_v2.* TO 'idorlab'@'localhost';
GRANT ALL PRIVILEGES ON idor_lab_v2.* TO 'idorlab'@'%';
FLUSH PRIVILEGES;

-- Kredensial dipakai platform/db.py (bisa dioverride via env LAB_DB_*)
-- Setelah ini cukup jalankan: python3 platform/app.py --initdb