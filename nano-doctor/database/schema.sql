-- Nano-Doctor Dashboard Database Schema
-- Execute this file in phpMyAdmin or via MySQL command line to set up the database

CREATE DATABASE IF NOT EXISTS nano_doctor;
USE nano_doctor;

-- 1. users
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    date_of_birth DATE NOT NULL,
    gender ENUM('Male', 'Female', 'Other', 'Prefer not to say') NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. user_profiles
CREATE TABLE IF NOT EXISTS user_profiles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    weight DECIMAL(5,2) DEFAULT NULL, -- Weight in kg
    activity_level ENUM('Sedentary', 'Lightly Active', 'Moderately Active', 'Very Active', 'Super Active') DEFAULT 'Sedentary',
    dietary_preferences VARCHAR(255) DEFAULT NULL,
    sleep_target DECIMAL(4,2) DEFAULT 8.0, -- Target sleep hours
    daily_routine TEXT DEFAULT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 3. daily_health_records
CREATE TABLE IF NOT EXISTS daily_health_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    record_date DATE NOT NULL,
    water_intake DECIMAL(4,2) DEFAULT 0.0, -- Water in Liters
    sleep_duration DECIMAL(4,2) DEFAULT 0.0, -- Hours
    sleep_quality ENUM('Poor', 'Fair', 'Good', 'Excellent') DEFAULT 'Good',
    steps INT DEFAULT 0,
    exercise_duration INT DEFAULT 0, -- Minutes
    exercise_type VARCHAR(100) DEFAULT NULL,
    exercise_intensity ENUM('Low', 'Medium', 'High') DEFAULT 'Low',
    mood ENUM('Very Bad', 'Bad', 'Neutral', 'Good', 'Excellent') DEFAULT 'Neutral',
    stress ENUM('Low', 'Medium', 'High') DEFAULT 'Low',
    heart_rate INT DEFAULT NULL, -- Optional (bpm)
    body_temperature DECIMAL(4,1) DEFAULT NULL, -- Optional (Celsius or F)
    notes TEXT DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, record_date),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 4. symptoms (Reference table)
CREATE TABLE IF NOT EXISTS symptoms (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    description TEXT DEFAULT NULL
);

-- Insert common symptoms
INSERT IGNORE INTO symptoms (name) VALUES 
('Headache'), ('Fatigue'), ('Cough'), ('Fever'), 
('Nausea'), ('Dizziness'), ('Muscle pain'), 
('Sore throat'), ('Stomach discomfort');

-- 5. symptom_records
CREATE TABLE IF NOT EXISTS symptom_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    symptom_id INT NOT NULL,
    severity ENUM('Mild', 'Moderate', 'Severe') NOT NULL,
    duration VARCHAR(100) DEFAULT NULL,
    frequency ENUM('Rarely', 'Sometimes', 'Often', 'Constant') DEFAULT 'Sometimes',
    record_date DATE NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (symptom_id) REFERENCES symptoms(id) ON DELETE CASCADE
);

-- 6. food_logs
CREATE TABLE IF NOT EXISTS food_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    meal_type ENUM('Breakfast', 'Lunch', 'Dinner', 'Snacks') NOT NULL,
    food_name VARCHAR(255) NOT NULL,
    quantity VARCHAR(100) DEFAULT NULL,
    record_date DATE NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 7. nutrition_records (Daily aggregated nutrition estimation)
CREATE TABLE IF NOT EXISTS nutrition_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    protein ENUM('Low', 'Adequate', 'High') DEFAULT 'Adequate',
    fiber ENUM('Low', 'Adequate', 'High') DEFAULT 'Adequate',
    calcium ENUM('Low', 'Adequate', 'High') DEFAULT 'Adequate',
    iron ENUM('Low', 'Adequate', 'High') DEFAULT 'Adequate',
    vitamin_c ENUM('Low', 'Adequate', 'High') DEFAULT 'Adequate',
    vitamin_d ENUM('Low', 'Adequate', 'High') DEFAULT 'Adequate',
    vitamin_b12 ENUM('Low', 'Adequate', 'High') DEFAULT 'Adequate',
    record_date DATE NOT NULL,
    UNIQUE(user_id, record_date),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 8. health_insights
CREATE TABLE IF NOT EXISTS health_insights (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    insight_type ENUM('Hydration', 'Sleep', 'Activity', 'Nutrition', 'Symptoms', 'General') NOT NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    severity ENUM('Good', 'Info', 'Warning', 'Alert') DEFAULT 'Info',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 9. notifications
CREATE TABLE IF NOT EXISTS notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    title VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    type ENUM('Info', 'Warning', 'Alert') DEFAULT 'Info',
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 10. reports
CREATE TABLE IF NOT EXISTS reports (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    report_date DATE NOT NULL,
    report_path VARCHAR(255) NOT NULL, -- Path to generated PDF
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 11. admin_users
CREATE TABLE IF NOT EXISTS admin_users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL
);

-- Insert default admin (Password: admin123 - ensure to hash this in production, but for setup we'll need to generate a real hash in Python)
-- We will handle admin creation via a python script later to ensure correct hashing.
