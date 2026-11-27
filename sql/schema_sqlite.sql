-- Skema platform IDOR LAB V2 (SQLite fallback, sama persis strukturnya)
CREATE TABLE IF NOT EXISTS participants (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  username TEXT NOT NULL UNIQUE,
  full_name TEXT NOT NULL DEFAULT '',
  kelas TEXT NOT NULL DEFAULT '',
  pass_hash TEXT NOT NULL,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS labs (
  code TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  topic TEXT NOT NULL,
  difficulty TEXT NOT NULL,
  base_points INTEGER NOT NULL,
  min_points INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS solves (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  lab_code TEXT NOT NULL REFERENCES labs(code),
  participant_id INTEGER NOT NULL REFERENCES participants(id),
  points INTEGER NOT NULL,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (lab_code, participant_id)
);
CREATE TABLE IF NOT EXISTS submissions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  participant_id INTEGER NOT NULL,
  lab_code TEXT NOT NULL,
  submitted_flag TEXT NOT NULL,
  correct INTEGER NOT NULL DEFAULT 0,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
INSERT OR IGNORE INTO labs (code,title,topic,difficulty,base_points,min_points) VALUES
 ('LAB1','Audit Bersama: Invoice Toko','IDOR path parameter','Pemula',100,30),
 ('LAB2','Ulasan + IDOR Dasar','Query parameter & profil','Mudah',200,60),
 ('LAB3','Manipulasi Request API','Header trust & API','Menengah',300,90),
 ('LAB4','Rantai Logika: Nested Object','Body JSON & bulk','Sulit',500,150);