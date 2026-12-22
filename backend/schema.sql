-- Skema Database MySQL untuk aplikasi Kala (siap dijalankan saat database disiapkan nanti)
CREATE DATABASE IF NOT EXISTS kala_planner CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE kala_planner;

CREATE TABLE IF NOT EXISTS users (
  id VARCHAR(64) PRIMARY KEY,
  username VARCHAR(80) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  avatar VARCHAR(32) NOT NULL DEFAULT 'ali-thinking',
  avatar_frame VARCHAR(32) NOT NULL DEFAULT 'default',
  xp INT NOT NULL DEFAULT 0,
  bloomed_plants INT NOT NULL DEFAULT 0,
  daily_target_hours DECIMAL(4,2) NOT NULL DEFAULT 6.50,
  active_vibe VARCHAR(80) NOT NULL DEFAULT 'Chill Focus',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS schedule_tasks (
  id VARCHAR(64) PRIMARY KEY,
  user_id VARCHAR(64) NOT NULL,
  title VARCHAR(160) NOT NULL,
  start_time CHAR(5) NOT NULL,
  end_time CHAR(5) NOT NULL,
  category VARCHAR(40) NOT NULL,
  priority VARCHAR(20) NOT NULL DEFAULT 'Sedang',
  completed TINYINT(1) NOT NULL DEFAULT 0,
  is_top_priority TINYINT(1) NOT NULL DEFAULT 0,
  day_key ENUM('Sen','Sel','Rab','Kam','Jum','Sab','Min') NOT NULL,
  notes TEXT NULL,
  reminder TINYINT(1) NOT NULL DEFAULT 1,
  end_alarm TINYINT(1) NOT NULL DEFAULT 0,
  alarm_sound VARCHAR(24) NOT NULL DEFAULT 'chime',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_tasks_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS habits (
  id VARCHAR(64) PRIMARY KEY,
  user_id VARCHAR(64) NOT NULL,
  title VARCHAR(160) NOT NULL,
  routine_group ENUM('Pagi','Siang','Malam') NOT NULL DEFAULT 'Pagi',
  target_time CHAR(5) NOT NULL,
  streak INT NOT NULL DEFAULT 0,
  completed_today TINYINT(1) NOT NULL DEFAULT 0,
  week_history JSON NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_habits_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS alarms (
  id VARCHAR(64) PRIMARY KEY,
  user_id VARCHAR(64) NOT NULL,
  label VARCHAR(160) NOT NULL,
  alarm_time CHAR(5) NOT NULL,
  days JSON NOT NULL,
  sound VARCHAR(24) NOT NULL DEFAULT 'aurora',
  category VARCHAR(40) NOT NULL DEFAULT 'Bangun Tidur',
  enabled TINYINT(1) NOT NULL DEFAULT 1,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_alarms_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS mood_journals (
  id VARCHAR(64) PRIMARY KEY,
  user_id VARCHAR(64) NOT NULL,
  day_key ENUM('Sen','Sel','Rab','Kam','Jum','Sab','Min') NOT NULL,
  date_key CHAR(10) NOT NULL,
  mood ENUM('amazing','happy','calm','tired','stressed') NOT NULL DEFAULT 'calm',
  note VARCHAR(180) NOT NULL DEFAULT '',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_mood_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
