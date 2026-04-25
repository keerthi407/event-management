-- Create database
CREATE DATABASE IF NOT EXISTS campus_event_db;
USE campus_event_db;

-- Students table
CREATE TABLE students (
    id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100),
    department VARCHAR(50),
    year VARCHAR(20),
    interests TEXT,
    points INT DEFAULT 0,
    badge VARCHAR(20) DEFAULT 'beginner',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Events table
CREATE TABLE events (
    id INT PRIMARY KEY AUTO_INCREMENT,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    category VARCHAR(50),
    date DATE NOT NULL,
    time TIME NOT NULL,
    end_time TIME,
    location VARCHAR(200),
    organizer VARCHAR(100),
    capacity INT,
    registered_count INT DEFAULT 0,
    points_awarded INT DEFAULT 10,
    created_by INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by) REFERENCES students(id) ON DELETE SET NULL
);

-- Timetable table
CREATE TABLE timetable (
    id INT PRIMARY KEY AUTO_INCREMENT,
    student_id INT NOT NULL,
    day VARCHAR(20) NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    subject VARCHAR(100),
    activity_type VARCHAR(50) DEFAULT 'class',
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
);

-- Registrations table
CREATE TABLE registrations (
    id INT PRIMARY KEY AUTO_INCREMENT,
    student_id INT NOT NULL,
    event_id INT NOT NULL,
    status VARCHAR(20) DEFAULT 'registered', -- registered, attended, cancelled
    registration_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    attended BOOLEAN DEFAULT FALSE,
    points_awarded BOOLEAN DEFAULT FALSE,
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE,
    UNIQUE KEY unique_registration (student_id, event_id)
);

-- Notifications table
CREATE TABLE notifications (
    id INT PRIMARY KEY AUTO_INCREMENT,
    student_id INT NOT NULL,
    event_id INT,
    message TEXT,
    type VARCHAR(50), -- reminder, suggestion, alert
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE
);

-- Sample data for testing
INSERT INTO students (username, email, password_hash, full_name, department, year, interests, points, badge) VALUES
('admin', 'admin@campus.edu', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj2c7r7zW6e', 'Admin User', 'Administration', 'Staff', 'management,events', 0, 'admin'),
('john_doe', 'john@example.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj2c7r7zW6e', 'John Doe', 'Computer Science', '3rd Year', 'AI,programming,hackathons', 45, 'bronze'),
('jane_smith', 'jane@example.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj2c7r7zW6e', 'Jane Smith', 'Electronics', '2nd Year', 'robotics,workshops', 85, 'silver');

INSERT INTO events (title, description, category, date, time, end_time, location, organizer, capacity, points_awarded) VALUES
('AI Workshop', 'Hands-on workshop on Artificial Intelligence and Machine Learning', 'Workshop', '2024-04-15', '14:00:00', '17:00:00', 'Lab 101', 'CS Department', 50, 20),
('Coding Hackathon', '24-hour coding competition', 'Hackathon', '2024-04-20', '09:00:00', '2024-04-21 09:00:00', 'Main Auditorium', 'Coding Club', 100, 50),
('Tech Seminar', 'Latest trends in Web Development', 'Seminar', '2024-04-18', '11:00:00', '13:00:00', 'Seminar Hall', 'IEEE Chapter', 80, 15),
('Cultural Fest', 'Annual cultural celebration', 'Cultural', '2024-04-25', '10:00:00', '18:00:00', 'College Ground', 'Cultural Committee', 500, 30),
('Placement Talk', 'Guidance for campus placements', 'Placement', '2024-04-12', '15:00:00', '17:00:00', 'Conference Room', 'Placement Cell', 200, 10);