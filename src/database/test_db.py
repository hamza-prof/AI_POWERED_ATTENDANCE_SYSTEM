"""
Test script to verify database connectivity and add dummy data.
"""

import os
import sys
from datetime import datetime, timedelta
import numpy as np
from pathlib import Path

# Add the project root directory to Python path
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

from src.database.db_manager import DatabaseManager

def view_students():
    """View all students in the database."""
    with DatabaseManager() as db:
        if not db.connect():
            print("Failed to connect to MySQL server")
            return
        
        try:
            db.cursor.execute("USE attendance_system")
            db.cursor.execute("SELECT student_id, first_name, last_name, email, enrollment_date FROM students")
            students = db.cursor.fetchall()
            
            if not students:
                print("\nNo students found in the database.")
                return
            
            print("\nStudents in the database:")
            print("-" * 80)
            print(f"{'ID':<10} {'First Name':<15} {'Last Name':<15} {'Email':<25} {'Enrollment Date'}")
            print("-" * 80)
            for student in students:
                print(f"{student['student_id']:<10} {student['first_name']:<15} {student['last_name']:<15} {student['email']:<25} {student['enrollment_date']}")
        
        except Exception as e:
            print(f"Error viewing students: {e}")

def create_dummy_data():
    """Create and insert dummy data into the database."""
    with DatabaseManager() as db:
        # Create database and tables
        if not db.connect():
            print("Failed to connect to MySQL server")
            return
        
        if not db.create_database():
            print("Failed to create database")
            return
        
        if not db.create_tables():
            print("Failed to create tables")
            return

        # Add dummy students
        students = [
            {
                'student_id': 'ST001',
                'first_name': 'John',
                'last_name': 'Doe',
                'email': 'john.doe@example.com',
                'enrollment_date': datetime.now().date(),
                'face_encoding': np.random.rand(128)  # Simulated face encoding
            },
            {
                'student_id': 'ST002',
                'first_name': 'Jane',
                'last_name': 'Smith',
                'email': 'jane.smith@example.com',
                'enrollment_date': datetime.now().date(),
                'face_encoding': np.random.rand(128)
            }
        ]

        for student in students:
            if db.add_student(student):
                print(f"Added student: {student['first_name']} {student['last_name']}")
            else:
                print(f"Failed to add student: {student['first_name']} {student['last_name']}")

if __name__ == "__main__":
    # Create dummy data if needed
    create_dummy_data()
    
    # View the data
    view_students()
