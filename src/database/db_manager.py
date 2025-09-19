"""
Database manager for handling MySQL connections and operations.
"""

import os
import json
from typing import Any, List, Dict, Optional
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv
from datetime import datetime, date

# Load environment variables
load_dotenv()

class DatabaseManager:
    def __init__(self):
        """Initialize database connection parameters from environment variables."""
        self.host = os.getenv('DB_HOST', 'localhost')
        self.port = int(os.getenv('DB_PORT', '3306'))
        self.user = os.getenv('DB_USER', 'root')
        self.password = os.getenv('DB_PASSWORD', '')
        self.database = os.getenv('DB_NAME', 'attendance_system')
        self.connection = None
        self.cursor = None

    def connect(self) -> bool:
        """Establish connection to the database."""
        try:
            # First connect without database
            self.connection = mysql.connector.connect(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password
            )
            self.cursor = self.connection.cursor(dictionary=True)
            
            # Create database if it doesn't exist
            self.create_database()
            
            # Connect with database selected
            self.connection = mysql.connector.connect(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
                database=self.database
            )
            self.cursor = self.connection.cursor(dictionary=True)
            
            # Create tables if they don't exist
            self.create_tables()
            
            return True
        except Error as e:
            print(f"Error connecting to MySQL: {e}")
            return False

    def create_database(self) -> bool:
        """Create the database if it doesn't exist."""
        try:
            from .schema import CREATE_DATABASE
            self.cursor.execute(CREATE_DATABASE)
            self.connection.database = self.database
            return True
        except Error as e:
            print(f"Error creating database: {e}")
            return False

    def create_tables(self) -> bool:
        """Create all required tables if they don't exist."""
        try:
            from .schema import (
                CREATE_STUDENTS_TABLE,
                CREATE_COURSES_TABLE,
                CREATE_CLASS_SESSIONS_TABLE,
                CREATE_STUDENT_COURSES_TABLE,
                CREATE_ATTENDANCE_RECORDS_TABLE,
                CREATE_ATTENDANCE_SUMMARY_TABLE,
                CREATE_PRESENCE_VERIFICATION_TABLE,
                CREATE_EARLY_DEPARTURE_TABLE
            )

            tables = [
                CREATE_STUDENTS_TABLE,
                CREATE_COURSES_TABLE,
                CREATE_CLASS_SESSIONS_TABLE,
                CREATE_STUDENT_COURSES_TABLE,
                CREATE_ATTENDANCE_RECORDS_TABLE,
                CREATE_ATTENDANCE_SUMMARY_TABLE,
                CREATE_PRESENCE_VERIFICATION_TABLE,
                CREATE_EARLY_DEPARTURE_TABLE
            ]

            for table in tables:
                self.cursor.execute(table)
            
            self.connection.commit()
            return True
        except Error as e:
            print(f"Error creating tables: {e}")
            return False

    def add_student(self, student_data: Dict[str, Any]) -> bool:
        """Add a new student to the database."""
        try:
            query = """
            INSERT INTO students (student_id, first_name, last_name, email, 
                                enrollment_date, face_encoding)
            VALUES (%(student_id)s, %(first_name)s, %(last_name)s, %(email)s, 
                    %(enrollment_date)s, %(face_encoding)s)
            """
            
            # Convert face_encoding numpy array to JSON string if present
            if 'face_encoding' in student_data:
                student_data['face_encoding'] = json.dumps(
                    student_data['face_encoding'].tolist()
                )

            self.cursor.execute(query, student_data)
            self.connection.commit()
            return True
        except Error as e:
            print(f"Error adding student: {e}")
            return False

    def enroll_student_in_course(self, student_id: str, course_id: str, enrollment_date: Any) -> bool:
        """Enroll a student into a course."""
        try:
            query = """
            INSERT INTO student_courses (student_id, course_id, enrollment_date)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE enrollment_date = VALUES(enrollment_date)
            """
            self.cursor.execute(query, (student_id, course_id, enrollment_date))
            self.connection.commit()
            return True
        except Error as e:
            print(f"Error enrolling student in course: {e}")
            return False

    def close(self):
        """Close database connection."""
        if self.cursor:
            self.cursor.close()
        if self.connection:
            self.connection.close()

    def create_session(self, session_data: Dict[str, Any]) -> Optional[int]:
        """Create a new class session and return its ID."""
        try:
            query = """
            INSERT INTO class_sessions (course_id, session_date, start_time, end_time, status)
            VALUES (%(course_id)s, %(session_date)s, %(start_time)s, %(end_time)s, %(status)s)
            """
            self.cursor.execute(query, session_data)
            self.connection.commit()
            return self.cursor.lastrowid
        except Error as e:
            print(f"Error creating session: {e}")
            return None

    def update_session_status(self, session_id: int, status: str) -> bool:
        """Update the status of a class session."""
        try:
            query = """
            UPDATE class_sessions SET status = %s WHERE session_id = %s
            """
            self.cursor.execute(query, (status, session_id))
            self.connection.commit()
            return True
        except Error as e:
            print(f"Error updating session status: {e}")
            return False

    def record_attendance(self, attendance_data: Dict[str, Any]) -> bool:
        """Record attendance for a student."""
        try:
            query = """
            INSERT INTO attendance_records (
                session_id, student_id, checkpoint_time, checkpoint_type,
                verification_method, confidence_score, attendance_status
            )
            VALUES (
                %(session_id)s, %(student_id)s, %(timestamp)s, 'entry',
                %(method)s, %(confidence)s, 'present'
            )
            """
            self.cursor.execute(query, attendance_data)
            self.connection.commit()
            return True
        except Error as e:
            print(f"Error recording attendance: {e}")
            return False

    def fetch_all(self, query: str, params: Optional[List[Any]] = None) -> List[Dict[str, Any]]:
        """Execute a SELECT and return all rows as list of dicts."""
        try:
            self.cursor.execute(query, params or [])
            return self.cursor.fetchall()
        except Error as e:
            print(f"Error fetching records: {e}")
            return []

    def fetch_one(self, query: str, params: Optional[List[Any]] = None) -> Optional[Dict[str, Any]]:
        """Execute a SELECT and return a single row as dict."""
        try:
            self.cursor.execute(query, params or [])
            return self.cursor.fetchone()
        except Error as e:
            print(f"Error fetching record: {e}")
            return None

    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
