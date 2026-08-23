-- schema.sql
-- Run this once to set up the database:
--   mysql -u root -p < schema.sql
-- (or paste into phpMyAdmin / MySQL Workbench / your MySQL client of choice)

CREATE DATABASE IF NOT EXISTS cardiorisk CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE cardiorisk;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS predictions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,

    -- the 13 model input features, unchanged from the existing form
    age FLOAT NOT NULL,
    sex INT NOT NULL,
    cp INT NOT NULL,
    trestbps FLOAT NOT NULL,
    chol FLOAT NOT NULL,
    fbs INT NOT NULL,
    restecg INT NOT NULL,
    thalach FLOAT NOT NULL,
    exang INT NOT NULL,
    oldpeak FLOAT NOT NULL,
    slope INT NOT NULL,
    ca INT NOT NULL,
    thal INT NOT NULL,

    prediction VARCHAR(20) NOT NULL,     -- "Higher Risk" / "Lower Risk"
    probability FLOAT NOT NULL,          -- 0-100
    model_name VARCHAR(100) NOT NULL,    -- e.g. "RandomForestClassifier"
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_predictions_user
        FOREIGN KEY (user_id) REFERENCES users(id)
        ON DELETE CASCADE,

    INDEX idx_predictions_user_id (user_id)
) ENGINE=InnoDB;