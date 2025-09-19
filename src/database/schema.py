"""
Database schema for the Smart Classroom Attendance System.
This module contains the SQL statements for creating the database tables.
"""

CREATE_DATABASE = """
CREATE DATABASE IF NOT EXISTS attendance_system
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
"""

CREATE_STUDENTS_TABLE = """
CREATE TABLE IF NOT EXISTS students (
    student_id VARCHAR(20) PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    enrollment_date DATE NOT NULL,
    face_encoding JSON,  -- Store face encoding features as JSON
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);
"""

CREATE_COURSES_TABLE = """
CREATE TABLE IF NOT EXISTS courses (
    course_id VARCHAR(20) PRIMARY KEY,
    course_name VARCHAR(100) NOT NULL,
    instructor_name VARCHAR(100) NOT NULL,
    semester VARCHAR(20) NOT NULL,
    academic_year VARCHAR(9) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""

CREATE_CLASS_SESSIONS_TABLE = """
CREATE TABLE IF NOT EXISTS class_sessions (
    session_id INT AUTO_INCREMENT PRIMARY KEY,
    course_id VARCHAR(20) NOT NULL,
    session_date DATE NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    total_checkpoints INT DEFAULT 0,  -- Number of attendance checks in the session
    status ENUM('scheduled', 'ongoing', 'completed') DEFAULT 'scheduled',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (course_id) REFERENCES courses(course_id) ON DELETE CASCADE
);
"""

CREATE_STUDENT_COURSES_TABLE = """
CREATE TABLE IF NOT EXISTS student_courses (
    student_id VARCHAR(20),
    course_id VARCHAR(20),
    enrollment_date DATE NOT NULL,
    PRIMARY KEY (student_id, course_id),
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
    FOREIGN KEY (course_id) REFERENCES courses(course_id) ON DELETE CASCADE
);
"""

CREATE_ATTENDANCE_RECORDS_TABLE = """
CREATE TABLE IF NOT EXISTS attendance_records (
    record_id INT AUTO_INCREMENT PRIMARY KEY,
    session_id INT NOT NULL,
    student_id VARCHAR(20) NOT NULL,
    checkpoint_time TIMESTAMP NOT NULL,
    checkpoint_type ENUM('entry', 'random', 'exit') NOT NULL,
    verification_method ENUM('face', 'liveness') NOT NULL,
    confidence_score FLOAT NOT NULL,  -- Recognition confidence
    attendance_status ENUM('present', 'absent', 'late') NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES class_sessions(session_id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
);
"""

CREATE_PRESENCE_VERIFICATION_TABLE = """
CREATE TABLE IF NOT EXISTS presence_verifications (
    verification_id INT AUTO_INCREMENT PRIMARY KEY,
    session_id INT NOT NULL,
    student_id VARCHAR(20) NOT NULL,
    checkpoint_time TIMESTAMP NOT NULL,
    checkpoint_type ENUM('fixed', 'random') NOT NULL,
    is_present BOOLEAN NOT NULL,
    confidence_score FLOAT,
    liveness_verified BOOLEAN,
    consecutive_absences INT NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES class_sessions(session_id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
);
"""

CREATE_EARLY_DEPARTURE_TABLE = """
CREATE TABLE IF NOT EXISTS early_departures (
    departure_id INT AUTO_INCREMENT PRIMARY KEY,
    session_id INT NOT NULL,
    student_id VARCHAR(20) NOT NULL,
    first_absence_time TIMESTAMP NOT NULL,
    confirmation_time TIMESTAMP NOT NULL,
    consecutive_misses INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES class_sessions(session_id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
);
"""

CREATE_ATTENDANCE_SUMMARY_TABLE = """
CREATE TABLE IF NOT EXISTS attendance_summary (
    summary_id INT AUTO_INCREMENT PRIMARY KEY,
    session_id INT NOT NULL,
    student_id VARCHAR(20) NOT NULL,
    checkpoints_present INT NOT NULL,  -- Number of successful verifications
    total_checkpoints INT NOT NULL,    -- Total number of verification attempts
    attendance_score FLOAT NOT NULL,   -- Weighted attendance score (0-100)
    final_status ENUM('present', 'partial', 'absent', 'early_departure') NOT NULL,
    last_seen_time TIMESTAMP,
    early_departure_time TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_session_student (session_id, student_id),
    FOREIGN KEY (session_id) REFERENCES class_sessions(session_id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
);
"""
