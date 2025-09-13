"""
Test script for the integrated face recognition system with backend integration.
"""

import sys
from pathlib import Path
import cv2
import numpy as np
from datetime import datetime
import requests
import json

# Add project root to Python path
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

from src.face_recognition.attendance_pipeline import AttendanceSystem
from src.face_recognition.recognizer import FaceRecognizer
from src.face_detection.detector import FaceDetector
from src.utils.face_alignment import FaceAligner

# Backend API configuration
API_BASE_URL = "http://localhost:8000"

def send_attendance_record(student_id, confidence, timestamp):
    """Send attendance record to backend API."""
    endpoint = f"{API_BASE_URL}/mark_attendance"
    data = {
        "student_id": student_id,
        "session_id": 1,  # You should implement a way to get the current session ID
        "confidence": float(confidence),
        "is_live": True  # Assuming liveness detection is implemented
    }
    try:
        response = requests.post(endpoint, json=data)
        if response.status_code == 200:
            print(f"✅ Attendance marked for student {student_id}")
            return True
        else:
            print(f"❌ Failed to mark attendance for student {student_id}: {response.text}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"❌ Error connecting to backend: {e}")
        return False

def test_recognition_system():
    """Test the face recognition system with live camera feed and backend integration."""
    print("\nInitializing face recognition system...")
    
    # Initialize system
    system = AttendanceSystem(
        detection_confidence=0.5,
        recognition_confidence=0.7
    )
    
    # Define callback for successful recognition
    def on_recognition(student_id, confidence):
        timestamp = datetime.now()
        send_attendance_record(student_id, confidence, timestamp)
    
    print("\nStarting camera feed...")
    print("Press 'q' to quit")
    
    # Run attendance monitoring with callback
    system.run_attendance(camera_index=0, display=True, recognition_callback=on_recognition)

if __name__ == "__main__":
    test_recognition_system()
