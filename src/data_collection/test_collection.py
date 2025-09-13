"""
Test script for student data collection system.
"""

import sys
from pathlib import Path
from datetime import datetime

# Add project root to Python path
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

from src.data_collection.student_collector import StudentDataCollector

def test_student_registration():
    """Test the student registration process."""
    # Test student data
    student = {
        'student_id': 'ST003',
        'first_name': 'Test',
        'last_name': 'Student',
        'email': 'test.student@example.com',
        'enrollment_date': datetime.now().date()
    }
    
    print(f"Starting registration for student: {student['first_name']} {student['last_name']}")
    print("Please look at the camera and press SPACE to capture images (10 images needed)")
    print("Press ESC to cancel the process")
    
    print("\nDebug: Checking camera initialization...")
    
    with StudentDataCollector() as collector:
        success = collector.register_student(student)
        
        if success:
            print(f"Successfully registered student {student['student_id']}")
        else:
            print(f"Failed to register student {student['student_id']}")

if __name__ == "__main__":
    test_student_registration()
