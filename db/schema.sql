-- Active: 1784446678644@@127.0.0.1@3306
-- =========================================================
-- Dhanalaxmi Logistics — MySQL Schema
-- Run with: mysql -u root -p < db/schema.sql
-- =========================================================

CREATE DATABASE IF NOT EXISTS dhanalaxmi_logistics;
USE dhanalaxmi_logistics;

-- ---------------------------------------------------------
-- users: everyone who can log in.
-- role = 'admin'  -> founder / CEO, can add staff + see the admin panel
-- role = 'staff'  -> regular staff, can only search trucks on /dashboard
-- ---------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    username        VARCHAR(50)  NOT NULL UNIQUE,
    password_hash   VARCHAR(255) NOT NULL,
    role            ENUM('admin', 'staff') NOT NULL DEFAULT 'staff',
    full_name       VARCHAR(100),
    job_title       VARCHAR(100),
    salary          DECIMAL(10, 2),
    photo_filename  VARCHAR(255),
    email           VARCHAR(100),
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ---------------------------------------------------------
-- trucks: driver + route info, only readable once logged in
-- ---------------------------------------------------------
CREATE TABLE IF NOT EXISTS trucks (
    truck_no       VARCHAR(20) PRIMARY KEY,
    driver_name    VARCHAR(100) NOT NULL,
    driver_phone   VARCHAR(15),
    route          VARCHAR(200),
    status         VARCHAR(50) DEFAULT 'ACTIVE'
);

-- ---------------------------------------------------------
-- Sample data so the search has something to find.
-- (Founder/CEO accounts are NOT created here — run
--  seed_admin.py after this, so their passwords get
--  hashed properly instead of sitting in this file as text.)
-- ---------------------------------------------------------
INSERT INTO trucks (truck_no, driver_name, driver_phone, route, status) VALUES
    ('WB33C1585', 'Ramesh Nayak', '9876543210', 'Bhubaneswar - Kolkata', 'IN TRANSIT'),
    ('WB33M5085', 'RAM Patra', '9123456780', 'Cuttack - Chennai', 'ON WAY'),
    ('WB33N5085', 'Suresh Patra', '9123456781', 'Cuttack - Chennai', 'IN QUEUE'),
    ('WB33D8385', 'Debashis Hati', '9123456782', 'Cuttack - Chennai', 'WAITING'),
    ('WB33F4185', 'Lalatendu Biswal', '8972434012', 'Cuttack - Chennai', 'WAITING');
    