"""
Script to collect Hamza's face data and add to the database.
"""

import sys
from pathlib import Path
from datetime import datetime

# Add project root to Python path
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

from src.data_collection.student_collector import StudentDataCollector

def collect_hamza_data():
    """Collect and register Hamza's face data."""
    # Student data
    student = {
        'student_id': 'HAMZA001',  # Unique ID for Hamza
        'first_name': 'Hamza',
        'last_name': 'Student',
        'email': 'hamza@example.com',
        'enrollment_date': datetime.now().date()
    }
    
    print(f"\nStarting face data collection for {student['first_name']}")
    print("Please look at the camera and make slight head movements:")
    print("1. Look straight at the camera")
    print("2. Turn slightly left and right")
    print("3. Tilt your head up and down slightly")
    print("\nPress SPACE to capture each pose (10 images needed)")
    print("Press ESC to cancel the process")
    
    with StudentDataCollector() as collector:
        success = collector.register_student(student)
        
        if success:
            print(f"\nSuccessfully registered {student['first_name']}!")
            print("Face data has been saved to the database")
        else:
            print(f"\nFailed to register {student['first_name']}")
            print("Please try again")

if __name__ == "__main__":
    collect_hamza_data()
