"""
Integrated pipeline for face detection and recognition.
"""

import cv2
import numpy as np
from typing import List, Tuple, Dict, Optional
from pathlib import Path
import time
from datetime import datetime

from ..face_detection.detector import FaceDetector
from ..face_recognition.recognizer import FaceRecognizer
from ..utils.face_alignment import FaceAligner
from ..database.db_manager import DatabaseManager
from ..liveness_detection.detector import LivenessDetector
from ..presence_verification.detector import PresenceVerifier

class AttendanceSystem:
    def __init__(self, 
                 detection_confidence: float = 0.5,
                 recognition_confidence: float = 0.7,
                 presence_check_interval: int = 600,  # 10 minutes
                 random_check_range: tuple = (300, 900)):  # 5-15 minutes
        """
        Initialize the attendance system.
        
        Args:
            detection_confidence: Confidence threshold for face detection
            recognition_confidence: Confidence threshold for face recognition
            presence_check_interval: Time between fixed presence checks (seconds)
            random_check_range: Range for random checks (min, max seconds)
        """
        print("\nInitializing Attendance System...")
        
        # Initialize components
        self.detector = FaceDetector(confidence_threshold=detection_confidence)
        self.recognizer = FaceRecognizer(confidence_threshold=recognition_confidence)
        self.face_aligner = FaceAligner()
        self.liveness_detector = LivenessDetector()
        self.presence_verifier = PresenceVerifier(
            fixed_interval=presence_check_interval,
            random_interval_range=random_check_range
        )
        
        # Liveness tracking for each detected face
        self.liveness_status = {}  # student_id -> liveness status
        self.last_attendance = {}  # student_id -> last attendance time
        self.attendance_cooldown = 300  # 5 minutes between attendances
        
        print("All components initialized successfully!")

    def process_frame(self, frame: np.ndarray) -> Tuple[np.ndarray, List[Dict]]:
        """
        Process a single frame for attendance.
        
        Args:
            frame: Input frame from camera
            
        Returns:
            Tuple of (annotated_frame, list of recognition results)
        """
        # Detect faces
        detections = self.detector.detect_faces(frame)
        
        # Process each detection
        recognition_results = []
        annotated_frame = frame.copy()
        
        for (bbox, det_conf) in detections:
            x1, y1, x2, y2 = bbox
            face_img = frame[y1:y2, x1:x2]
            
            # Align face
            aligned_face = self.face_aligner.align_face(face_img)
            if aligned_face is None:
                continue
            
            # Recognize face
            student_id, rec_conf = self.recognizer.find_match(aligned_face)
            
            # Check liveness if face is recognized
            is_live = False
            liveness_message = "Checking liveness..."
            
            if student_id:
                # Initialize liveness detector for new faces
                if student_id not in self.liveness_status:
                    self.liveness_status[student_id] = {'detector': LivenessDetector(), 'confirmed': False}
                
                # Check liveness only if not already confirmed
                if not self.liveness_status[student_id]['confirmed']:
                    is_live, debug_frame, liveness_message = self.liveness_status[student_id]['detector'].check_liveness(face_img)
                    if is_live:
                        self.liveness_status[student_id]['confirmed'] = True
                        liveness_message = "Liveness confirmed"
                else:
                    is_live = True
                    liveness_message = "Liveness confirmed"
            
            # Store results
            result = {
                'bbox': bbox,
                'detection_confidence': det_conf,
                'student_id': student_id,
                'recognition_confidence': rec_conf,
                'is_live': is_live,
                'liveness_message': liveness_message
            }
            recognition_results.append(result)
            
            # Draw results
            if student_id and is_live:
                color = (0, 255, 0)  # Green for confirmed live face
            elif student_id:
                color = (0, 255, 255)  # Yellow for recognized but not confirmed live
            else:
                color = (0, 0, 255)  # Red for unknown face
            
            cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), color, 2)
            
            # Add text
            if student_id:
                text = f"{student_id}: {rec_conf:.2f}"
                cv2.putText(annotated_frame, text, (x1, y1 - 25),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
                cv2.putText(annotated_frame, liveness_message, (x1, y1 - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
            else:
                cv2.putText(annotated_frame, "Unknown", (x1, y1 - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
        
        return annotated_frame, recognition_results

    def mark_attendance(self, student_id: str, confidence: float, is_live: bool) -> bool:
        """
        Mark attendance for a recognized student.
        
        Args:
            student_id: ID of the recognized student
            confidence: Recognition confidence score
            is_live: Whether the face passed liveness detection
            
        Returns:
            Success status
        """
        try:
            # Check if student has recent attendance
            current_time = time.time()
            if student_id in self.last_attendance:
                time_diff = current_time - self.last_attendance[student_id]
                if time_diff < self.attendance_cooldown:
                    # Skip if too recent
                    return False
            
            # Only mark attendance if face is live
            if not is_live:
                return False
            
            with DatabaseManager() as db:
                if not db.connect():
                    return False
                
                # Get current session
                # TODO: Implement session management
                session_id = 1  # Placeholder
                
                # Record attendance with liveness flag
                timestamp = datetime.now()
                attendance_data = {
                    'session_id': session_id,
                    'student_id': student_id,
                    'timestamp': timestamp,
                    'confidence': confidence,
                    'method': 'face_recognition_with_liveness',
                    'liveness_verified': True
                }
                
                # TODO: Implement attendance recording in DatabaseManager
                # success = db.record_attendance(attendance_data)
                success = True  # Placeholder
                
                if success:
                    # Update last attendance time
                    self.last_attendance[student_id] = current_time
                    # Reset liveness status for next attendance
                    self.liveness_status[student_id]['confirmed'] = False
                    self.liveness_status[student_id]['detector'].reset()
                
                return success
                
        except Exception as e:
            print(f"Error marking attendance: {e}")
            return False

    def run_attendance(self, session_id: str, camera_index: int = 0, display: bool = True):
        """
        Run continuous attendance monitoring.
        
        Args:
            session_id: ID of the current session
            camera_index: Index of the camera to use
            display: Whether to show the output window
        """
        cap = cv2.VideoCapture(camera_index)
        if not cap.isOpened():
            raise RuntimeError("Could not open camera")
        
        print("\nStarting attendance monitoring...")
        print("Press 'q' to quit")
        
        # Start presence verification
        self.presence_verifier.start_verification(session_id)
        
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Process frame
                annotated_frame, results = self.process_frame(frame)
                
                # Process results for attendance and presence verification
                for result in results:
                    if (result['student_id'] and 
                        result['recognition_confidence'] >= self.recognizer.confidence_threshold):
                        # Mark attendance if needed
                        if self.mark_attendance(result['student_id'], 
                                             result['recognition_confidence'],
                                             result['is_live']):
                            print(f"\nAttendance marked for {result['student_id']}")
                        
                        # Update presence verification
                        if result['is_live']:
                            self.presence_verifier.verify_presence(
                                result['student_id'],
                                is_present=True,
                                confidence=result['recognition_confidence']
                            )
                
                if display:
                    # Add FPS info
                    fps = cap.get(cv2.CAP_PROP_FPS)
                    cv2.putText(annotated_frame, f"FPS: {fps:.1f}", (10, 30),
                              cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                    
                    # Add early departure alerts
                    y_offset = 60
                    for student_id in self.presence_verifier.early_departure_flags:
                        cv2.putText(annotated_frame, 
                                  f"Early Departure: {student_id}", 
                                  (10, y_offset),
                                  cv2.FONT_HERSHEY_SIMPLEX, 
                                  0.7, (0, 0, 255), 2)
                        y_offset += 25
                    
                    cv2.imshow("Attendance System", annotated_frame)
                    if cv2.waitKey(1) & 0xFF == ord('q'):
                        break
        
        finally:
            # Stop presence verification and save logs
            self.presence_verifier.stop_verification()
            cap.release()
            if display:
                cv2.destroyAllWindows()
