CREATE DATABASE IF NOT EXISTS agrovision_db;
USE agrovision_db;
CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  full_name VARCHAR(100) NOT NULL,
  email VARCHAR(150) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  created_at DATETIME
);
CREATE TABLE IF NOT EXISTS predictions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  image_path VARCHAR(255),
  plant_name VARCHAR(80),
  disease_name VARCHAR(120),
  confidence FLOAT,
  prediction_status VARCHAR(30),
  created_at DATETIME,
  INDEX (user_id),
  FOREIGN KEY (user_id) REFERENCES users(id)
);
