-- SmartMed MySQL schema + sample doctors.
-- Run:  mysql -u root -p < sql/schema.sql
-- (The backend can also create the tables itself on start-up; this file is for manual setup.)
CREATE DATABASE IF NOT EXISTS smartmed CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'smartmed_user'@'localhost' IDENTIFIED BY 'smartmed_pass';
GRANT ALL PRIVILEGES ON smartmed.* TO 'smartmed_user'@'localhost';
USE smartmed;

CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  email VARCHAR(120) UNIQUE,
  mobile VARCHAR(20) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS patient_details (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL UNIQUE,
  full_name VARCHAR(100) NOT NULL, age INT NOT NULL, gender VARCHAR(10) NOT NULL,
  blood_group VARCHAR(5), mobile VARCHAR(20) NOT NULL, language VARCHAR(2) NOT NULL DEFAULT 'en',
  voice_enabled BOOLEAN NOT NULL DEFAULT TRUE, alarm_enabled BOOLEAN NOT NULL DEFAULT TRUE,
  family_alerts BOOLEAN NOT NULL DEFAULT TRUE,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS guardian_details (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL UNIQUE,
  name VARCHAR(100) NOT NULL, relationship VARCHAR(50) NOT NULL, mobile VARCHAR(20) NOT NULL,
  email VARCHAR(120), notify_enabled BOOLEAN NOT NULL DEFAULT TRUE,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS medicines (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  name VARCHAR(100) NOT NULL, dosage VARCHAR(50) NOT NULL, food_timing VARCHAR(10) NOT NULL DEFAULT 'none',
  notes VARCHAR(300), active BOOLEAN NOT NULL DEFAULT TRUE,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS medicine_schedules (
  id INT AUTO_INCREMENT PRIMARY KEY,
  medicine_id INT NOT NULL,
  time_of_day VARCHAR(5) NOT NULL, repeat_type VARCHAR(10) NOT NULL DEFAULT 'daily',
  weekdays VARCHAR(20) NOT NULL DEFAULT '', created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (medicine_id) REFERENCES medicines(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS medicine_confirmations (
  id INT AUTO_INCREMENT PRIMARY KEY,
  schedule_id INT NOT NULL, user_id INT NOT NULL,
  due_at DATETIME NOT NULL, deadline_at DATETIME NOT NULL,
  status VARCHAR(20) NOT NULL DEFAULT 'pending',   -- pending | snoozed | confirmed | not_confirmed
  snoozed_until DATETIME, confirmed_at DATETIME, guardian_notified BOOLEAN NOT NULL DEFAULT FALSE,
  FOREIGN KEY (schedule_id) REFERENCES medicine_schedules(id) ON DELETE CASCADE,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS notifications (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL, confirmation_id INT NULL,
  channel VARCHAR(10) NOT NULL, recipient VARCHAR(120) NOT NULL, message TEXT NOT NULL,
  status VARCHAR(20) NOT NULL, created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  FOREIGN KEY (confirmation_id) REFERENCES medicine_confirmations(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS doctors (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL, specialization VARCHAR(100) NOT NULL, rating FLOAT NOT NULL DEFAULT 4.5,
  available_days VARCHAR(20) NOT NULL, slots VARCHAR(200) NOT NULL, is_demo BOOLEAN NOT NULL DEFAULT TRUE
);
CREATE TABLE IF NOT EXISTS appointments (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL, doctor_id INT NOT NULL, appt_date DATE NOT NULL, slot VARCHAR(5) NOT NULL,
  status VARCHAR(10) NOT NULL DEFAULT 'booked',
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  FOREIGN KEY (doctor_id) REFERENCES doctors(id)
);
CREATE TABLE IF NOT EXISTS emergency_contacts (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL, name VARCHAR(100) NOT NULL, mobile VARCHAR(20) NOT NULL, relationship VARCHAR(50),
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Sample (DEMO) doctors. Days: 0=Monday ... 5=Saturday
INSERT INTO doctors (name, specialization, rating, available_days, slots, is_demo)
SELECT * FROM (
  SELECT 'Dr. Suresh Kumar' AS n, 'General Physician' AS s, 4.8 AS r, '0,1,2,3,4,5' AS d, '09:00,09:30,10:00,10:30,11:00,11:30,14:00,14:30,15:00,16:00' AS sl, TRUE AS demo UNION ALL
  SELECT 'Dr. Lakshmi Devi','Cardiologist',4.7,'0,1,2,3,4,5','09:00,09:30,10:00,10:30,11:00,11:30,14:00,14:30,15:00,16:00',TRUE UNION ALL
  SELECT 'Dr. Ramesh Babu','Diabetologist',4.6,'0,1,2,3,4,5','09:00,09:30,10:00,10:30,11:00,11:30,14:00,14:30,15:00,16:00',TRUE UNION ALL
  SELECT 'Dr. Anitha Reddy','Pediatrician',4.9,'0,1,2,3,4,5','09:00,09:30,10:00,10:30,11:00,11:30,14:00,14:30,15:00,16:00',TRUE UNION ALL
  SELECT 'Dr. Venkat Rao','Orthopedic',4.5,'0,1,2,3,4,5','09:00,09:30,10:00,10:30,11:00,11:30,14:00,14:30,15:00,16:00',TRUE UNION ALL
  SELECT 'Dr. Padma Priya','Dermatologist',4.4,'0,1,2,3,4,5','09:00,09:30,10:00,10:30,11:00,11:30,14:00,14:30,15:00,16:00',TRUE
) AS sample WHERE NOT EXISTS (SELECT 1 FROM doctors);
-- The demo patient (password must be hashed) is created by:  python seed.py
