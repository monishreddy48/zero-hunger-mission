CREATE DATABASE zero_hunger;
USE zero_hunger;
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    email VARCHAR(100) UNIQUE,
    password VARCHAR(255),
    role ENUM('donor','ngo','admin') DEFAULT 'donor',
    status ENUM('pending','approved','rejected') DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE donations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    donor_id INT,
    food VARCHAR(255),
    quantity VARCHAR(50),
    address VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (donor_id) REFERENCES users(id) ON DELETE SET NULL
);
CREATE TABLE requests (
    id INT AUTO_INCREMENT PRIMARY KEY,
    ngo_id INT,
    donation_id INT,
    status ENUM('requested','approved','proof_submitted','completed','rejected') DEFAULT 'requested',
    proof_medium VARCHAR(255),
    proof_data LONGTEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (ngo_id) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (donation_id) REFERENCES donations(id) ON DELETE SET NULL
);
CREATE TABLE complaints (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    target_email VARCHAR(100),
    type VARCHAR(50),
    text TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);
ALTER TABLE donations MODIFY donor_id INT NULL;
ALTER TABLE requests MODIFY ngo_id INT NULL, MODIFY donation_id INT NULL;
ALTER TABLE complaints MODIFY user_id INT NULL;
CREATE TABLE admins (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    email VARCHAR(100) UNIQUE,
    password VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert initial admin
INSERT INTO admins (name, email, password)
VALUES ('Super Admin', 'admin@zero.com', 'admin123');
CREATE TABLE IF NOT EXISTS ngos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    email VARCHAR(100) UNIQUE,
    password VARCHAR(100),
    experience VARCHAR(200),
    area VARCHAR(100),
    idfile VARCHAR(200),
    status VARCHAR(50)
);
CREATE TABLE IF NOT EXISTS donors (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    email VARCHAR(100) UNIQUE,
    password VARCHAR(100),
    address VARCHAR(200)
);
select * from users;
-- Add new fields to users (if not already present)
ALTER TABLE users
  ADD COLUMN experience VARCHAR(200) NULL,
  ADD COLUMN area VARCHAR(200) NULL,
  ADD COLUMN idfile_b64 LONGTEXT NULL,
  MODIFY COLUMN status ENUM('pending','approved','rejected','blocked') DEFAULT 'pending';
-- Sanity: if donors table exists but you won't use it, you can DROP it later.
-- DROP TABLE IF EXISTS donors;
-- DROP TABLE IF EXISTS ngos;
ALTER TABLE donations MODIFY quantity INT;
ALTER TABLE complaints
ADD COLUMN action ENUM('pending','blocked','ignored') DEFAULT 'pending';
