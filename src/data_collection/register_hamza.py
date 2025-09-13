"""
Script to register Hamza with a unique ID.
"""
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent.parent))

from src.data_collection.student_collector import StudentDataCollector

def main():
    from datetime import datetime
    
    student_data = {
        'student_id': 'HAMZA004',  # New unique ID
        'first_name': 'Hamza',
        'last_name': 'Student',
        'email': 'hamza004@example.com',
        'course_id': 'CS101',
        'enrollment_date': datetime.now().strftime('%Y-%m-%d')
    }
    
    collector = StudentDataCollector()
    success = collector.register_student(student_data)
    
    if success:
        print("\nRegistration successful! The recognition system should now work correctly.")
    else:
        print("\nRegistration failed. Please try again.")

if __name__ == "__main__":
    main()
