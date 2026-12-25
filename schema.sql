CREATE DATABASE IF NOT EXISTS reviewsentry;
USE reviewsentry;
CREATE TABLE users(user_id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(100) NOT NULL,
 email VARCHAR(150) UNIQUE NOT NULL, password_hash VARCHAR(255) NOT NULL,
 role ENUM('customer','admin') DEFAULT 'customer', created_at DATETIME DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE products(product_id INT AUTO_INCREMENT PRIMARY KEY, product_name VARCHAR(150) NOT NULL, category VARCHAR(80));
CREATE TABLE reviews(review_id INT AUTO_INCREMENT PRIMARY KEY, user_id INT NOT NULL, product_id INT NOT NULL,
 rating TINYINT NOT NULL CHECK (rating BETWEEN 1 AND 5), review_text TEXT NOT NULL, ip_address VARCHAR(45),
 status ENUM('pending','genuine','suspicious','fake') DEFAULT 'pending', created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(user_id) REFERENCES users(user_id), FOREIGN KEY(product_id) REFERENCES products(product_id));
CREATE TABLE detection_results(result_id INT AUTO_INCREMENT PRIMARY KEY, review_id INT NOT NULL,
 fake_probability DECIMAL(5,4), predicted_label ENUM('genuine','fake'), model_version VARCHAR(30),
 analyzed_at DATETIME DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(review_id) REFERENCES reviews(review_id));
CREATE TABLE manipulation_alerts(alert_id INT AUTO_INCREMENT PRIMARY KEY, product_id INT NOT NULL,
 alert_type ENUM('review_burst','duplicate_text','rating_spike'), description VARCHAR(255),
 severity ENUM('low','medium','high'), detected_at DATETIME DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(product_id) REFERENCES products(product_id));
CREATE TABLE alert_reviews(alert_id INT, review_id INT, PRIMARY KEY(alert_id,review_id),
 FOREIGN KEY(alert_id) REFERENCES manipulation_alerts(alert_id), FOREIGN KEY(review_id) REFERENCES reviews(review_id));
CREATE TABLE admin_actions(action_id INT AUTO_INCREMENT PRIMARY KEY, admin_id INT, review_id INT,
 decision ENUM('approve','reject'), remarks VARCHAR(255), action_date DATETIME DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(admin_id) REFERENCES users(user_id), FOREIGN KEY(review_id) REFERENCES reviews(review_id));
INSERT INTO products(product_name,category) VALUES ('Wireless Earbuds','Electronics'),('Steel Water Bottle','Home'),('Running Shoes','Fashion');
