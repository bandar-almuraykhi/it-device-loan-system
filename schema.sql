-- Create the Database
CREATE DATABASE IF NOT EXISTS it_device_loan_db;

-- Select the Database
USE it_device_loan_db;

-- Drop Existing Tables in Reverse Dependency Order
DROP TABLE IF EXISTS signatures;
DROP TABLE IF EXISTS movements;
DROP TABLE IF EXISTS request_history;
DROP TABLE IF EXISTS requests;
DROP TABLE IF EXISTS devices;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS departments;
DROP TABLE IF EXISTS roles;

-- Create Roles Table
CREATE TABLE IF NOT EXISTS roles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(30) NOT NULL UNIQUE
);

-- Create Departments Table
CREATE TABLE IF NOT EXISTS departments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE
);

-- Create Users Table
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role_id INT NOT NULL,
    department_id INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (role_id) REFERENCES roles(id),
    FOREIGN KEY (department_id) REFERENCES departments(id)
);

-- Create Devices Table
CREATE TABLE IF NOT EXISTS devices (
    id INT AUTO_INCREMENT PRIMARY KEY,
    model VARCHAR(150) NOT NULL,
    category VARCHAR(100) NOT NULL,
    minimum_spare_level INT NOT NULL DEFAULT 0,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CHECK (minimum_spare_level >= 0)
);

-- Create Requests Table
CREATE TABLE IF NOT EXISTS requests (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    department_id INT NOT NULL,
    device_id INT NOT NULL,

    request_type ENUM(
        'NEW_DEVICE',
        'FAULT_REPORT',
        'HANDBACK'
    ) NOT NULL,

    quantity INT NOT NULL DEFAULT 1,
    description TEXT,

    status ENUM(
        'PENDING',
        'APPROVED',
        'REJECTED',
        'COMPLETED',
        'CANCELLED'
    ) NOT NULL DEFAULT 'PENDING',

    rejection_reason TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (department_id) REFERENCES departments(id),
    FOREIGN KEY (device_id) REFERENCES devices(id),

    CHECK (quantity BETWEEN 1 AND 10)
);

-- Create Request History Table
CREATE TABLE IF NOT EXISTS request_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    request_id INT NOT NULL,
    changed_by INT NOT NULL,

    old_status ENUM(
        'PENDING',
        'APPROVED',
        'REJECTED',
        'COMPLETED',
        'CANCELLED'
    ),

    new_status ENUM(
        'PENDING',
        'APPROVED',
        'REJECTED',
        'COMPLETED',
        'CANCELLED'
    ) NOT NULL,

    notes TEXT,
    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (request_id) REFERENCES requests(id),
    FOREIGN KEY (changed_by) REFERENCES users(id)
);

-- Create Movements Table
CREATE TABLE IF NOT EXISTS movements (
    id INT AUTO_INCREMENT PRIMARY KEY,
    device_id INT NOT NULL,
    department_id INT,
    request_id INT UNIQUE,
    created_by INT NOT NULL,

    movement_type ENUM(
        'RECEIPT',
        'ISSUE',
        'HANDBACK',
        'WRITE_OFF'
    ) NOT NULL,

    quantity INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (device_id) REFERENCES devices(id),
    FOREIGN KEY (department_id) REFERENCES departments(id),
    FOREIGN KEY (request_id) REFERENCES requests(id),
    FOREIGN KEY (created_by) REFERENCES users(id),

    CHECK (quantity > 0)
);

-- Create Signatures Table
CREATE TABLE IF NOT EXISTS signatures (
    id INT AUTO_INCREMENT PRIMARY KEY,
    request_id INT NOT NULL UNIQUE,
    signed_by INT NOT NULL,
    file_path VARCHAR(255) NOT NULL,
    file_size INT NOT NULL,
    checksum CHAR(64) NOT NULL,
    signed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (request_id) REFERENCES requests(id),
    FOREIGN KEY (signed_by) REFERENCES users(id),

    CHECK (file_size BETWEEN 1 AND 307200)
);

-- Insert Initial Roles
INSERT IGNORE INTO roles (name)
VALUES
    ('DEPARTMENT_USER'),
    ('IT_OFFICER');


-- Insert Initial Departments
INSERT IGNORE INTO departments (name)
VALUES
    ('Human Resources'),
    ('Finance'),
    ('Marketing'),
    ('Operations');