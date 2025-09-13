"""
Script to insert dummy data into the database for testing purposes.
"""
import sys
from pathlib import Path
import mysql.connector
from datetime import datetime, timedelta
import random
from dotenv import load_dotenv
import os

# Add project root to Python path
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

# Load environment variables
load_dotenv()

# Database configuration
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
    'database': os.getenv('DB_NAME', 'attendance_system'),
    'port': int(os.getenv('DB_PORT', 3306))
}

# Dummy course data
COURSES = [
    ('CV101', 'Computer Vision Fundamentals', 'Dr. Sarah Chen', 'Fall', '2025-2026'),
    ('CV201', 'Advanced Computer Vision', 'Dr. James Wilson', 'Fall', '2025-2026'),
    ('AI150', 'Artificial Intelligence Basics', 'Dr. Michael Brown', 'Fall', '2025-2026'),
    ('ML202', 'Machine Learning Applications', 'Dr. Emily Johnson', 'Fall', '2025-2026'),
    ('DL301', 'Deep Learning Systems', 'Dr. Robert Taylor', 'Fall', '2025-2026'),
    ('CS401', 'Computer Science Capstone', 'Dr. David Anderson', 'Fall', '2025-2026')
]

def connect_to_database():
    """Connect to MySQL database."""
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        print("Successfully connected to database")
        return connection
    except mysql.connector.Error as err:
        print(f"Error connecting to database: {err}")
        return None

def insert_courses(connection):
    """Insert dummy courses into the database."""
    try:
        cursor = connection.cursor()
        
        # First, check which courses don't exist yet
        check_query = "SELECT course_id FROM courses WHERE course_id = %s"
        new_courses = []
        
        for course in COURSES:
            cursor.execute(check_query, (course[0],))
            if not cursor.fetchone():  # Course doesn't exist
                new_courses.append(course)
        
        if new_courses:
            # Insert only new courses
            insert_course_query = """
            INSERT INTO courses (course_id, course_name, instructor_name, semester, academic_year)
            VALUES (%s, %s, %s, %s, %s)
            """
            
            cursor.executemany(insert_course_query, new_courses)
            connection.commit()
            print(f"Successfully inserted {len(new_courses)} new courses")
        else:
            print("No new courses to insert - all courses already exist")
        
    except mysql.connector.Error as err:
        print(f"Error inserting courses: {err}")
        connection.rollback()
    finally:
        cursor.close()

def insert_class_sessions(connection):
    """Insert dummy class sessions for each course."""
    try:
        cursor = connection.cursor()
        
        # Get all course IDs
        cursor.execute("SELECT course_id FROM courses")
        course_ids = [row[0] for row in cursor.fetchall()]
        
        # Generate sessions for each course
        sessions = []
        base_date = datetime.now().date()
        
        for course_id in course_ids:
            # Create 5 sessions for each course
            for i in range(5):
                session_date = base_date + timedelta(days=i*7)  # Weekly sessions
                start_time = "09:00:00" if i % 2 == 0 else "14:00:00"
                end_time = "10:30:00" if i % 2 == 0 else "15:30:00"
                
                # First two sessions are completed, next one ongoing, rest scheduled
                if i < 2:
                    status = 'completed'
                    total_checkpoints = random.randint(3, 5)
                elif i == 2:
                    status = 'ongoing'
                    total_checkpoints = random.randint(1, 3)
                else:
                    status = 'scheduled'
                    total_checkpoints = 0
                
                sessions.append((
                    course_id,
                    session_date,
                    start_time,
                    end_time,
                    total_checkpoints,
                    status
                ))
        
        # Insert sessions
        insert_session_query = """
        INSERT INTO class_sessions 
        (course_id, session_date, start_time, end_time, total_checkpoints, status)
        VALUES (%s, %s, %s, %s, %s, %s)
        """
        
        cursor.executemany(insert_session_query, sessions)
        connection.commit()
        print(f"Successfully inserted {len(sessions)} class sessions")
        
    except mysql.connector.Error as err:
        print(f"Error inserting class sessions: {err}")
        connection.rollback()
    finally:
        cursor.close()

def main():
    """Main function to insert all dummy data."""
    connection = connect_to_database()
    if not connection:
        return
    
    try:
        print("\nInserting dummy data...")
        insert_courses(connection)
        insert_class_sessions(connection)
        print("\nDummy data insertion completed successfully!")
        
    except Exception as e:
        print(f"Error during data insertion: {e}")
    finally:
        connection.close()

if __name__ == "__main__":
    main()
