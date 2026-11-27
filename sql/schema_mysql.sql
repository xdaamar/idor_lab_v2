-- Skema platform IDOR LAB V2 (MySQL / MariaDB)
CREATE TABLE IF NOT EXISTS participants (
  id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(40) NOT NULL UNIQUE,
  full_name VARCHAR(80) NOT NULL DEFAULT '',
  kelas VARCHAR(40) NOT NULL DEFAULT '',
  pass_hash VARCHAR(255) NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS labs (
  code VARCHAR(10) PRIMARY KEY,
  title VARCHAR(120) NOT NULL,
  topic VARCHAR(60) NOT NULL,
  difficulty VARCHAR(20) NOT NULL,
  base_points INT NOT NULL,
  min_points INT NOT NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS solves (
  id INT AUTO_INCREMENT PRIMARY KEY,
  lab_code VARCHAR(10) NOT NULL,
  participant_id INT NOT NULL,
  points INT NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uniq_solve (lab_code, participant_id),
  CONSTRAINT fk_solves_lab FOREIGN KEY (lab_code) REFERENCES labs(code),
  CONSTRAINT fk_solves_part FOREIGN KEY (participant_id) REFERENCES participants(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS submissions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  participant_id INT NOT NULL,
  lab_code VARCHAR(10) NOT NULL,
  submitted_flag VARCHAR(200) NOT NULL,
  correct TINYINT NOT NULL DEFAULT 0,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

INSERT IGNORE INTO labs (code,title,topic,difficulty,base_points,min_points) VALUES
 ('LAB1','Audit Bersama: Invoice Toko','IDOR path parameter','Pemula',100,30),
 ('LAB2','Ulasan + IDOR Dasar','Query parameter & profil','Mudah',200,60),
 ('LAB3','Manipulasi Request API','Header trust & API','Menengah',300,90),
 ('LAB4','Rantai Logika: Nested Object','Body JSON & bulk','Sulit',500,150);