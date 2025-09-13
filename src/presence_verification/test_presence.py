"""
Test script for presence verification in attendance system.
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent.parent))

from src.face_recognition.attendance_pipeline import AttendanceSystem
from datetime import datetime

def main():
    # Initialize attendance system with custom intervals for testing
    system = AttendanceSystem(
        presence_check_interval=60,  # 1 minute for testing
        random_check_range=(30, 90)  # 30-90 seconds for testing
    )
    
    # Generate a test session ID
    session_id = f"TEST_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    print("\nStarting Attendance System with Continuous Presence Verification")
    print("==============================================================")
    print("Features:")
    print("1. Fixed checkpoints every 1 minute")
    print("2. Random checkpoints every 30-90 seconds")
    print("3. Early departure detection after 2 consecutive misses")
    print("4. Real-time status display")
    print("5. Automatic log generation\n")
    print("Press 'q' to exit")
    
    # Run the system
    system.run_attendance(session_id=session_id, camera_index=0, display=True)

if __name__ == "__main__":
    main()
