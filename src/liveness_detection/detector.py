"""
Liveness detection module using blink detection and head movement tracking.
"""

import cv2
import numpy as np
import dlib
from scipy.spatial import distance as dist
from collections import OrderedDict
import time

class LivenessDetector:
    def __init__(self):
        """Initialize the liveness detector with facial landmarks predictor."""
        # Initialize dlib's face detector and facial landmark predictor
        self.detector = dlib.get_frontal_face_detector()
        self.predictor = dlib.shape_predictor("models/shape_predictor_68_face_landmarks.dat")
        
        # Define constants for blink detection
        self.EYE_AR_THRESH = 0.25  # Eye aspect ratio threshold
        self.EYE_AR_CONSEC_FRAMES = 2  # Number of consecutive frames for blink
        self.TOTAL_BLINK_COUNT = 0
        self.COUNTER = 0
        
        # Constants for head movement
        self.HEAD_MOVE_THRESH = 10.0  # Degrees
        self.initial_angle = None
        self.head_moved = False
        
        # Define facial landmarks indices
        self.FACIAL_LANDMARKS = OrderedDict([
            ("left_eye", (42, 43, 44, 45, 46, 47)),
            ("right_eye", (36, 37, 38, 39, 40, 41)),
            ("nose", (27, 28, 29, 30, 31, 32, 33, 34, 35))
        ])
        
        # Liveness check parameters
        self.liveness_confirmed = False
        self.start_time = None
        self.timeout = 10.0  # Timeout in seconds
        
    def eye_aspect_ratio(self, eye_landmarks):
        """
        Calculate the eye aspect ratio given eye landmarks.
        """
        # Convert landmarks to numpy array points
        pts = np.array([[p.x, p.y] for p in eye_landmarks])
        
        # Compute the euclidean distances between the vertical eye landmarks
        A = dist.euclidean(pts[1], pts[5])
        B = dist.euclidean(pts[2], pts[4])
        
        # Compute the euclidean distance between the horizontal eye landmarks
        C = dist.euclidean(pts[0], pts[3])
        
        # Compute the eye aspect ratio
        ear = (A + B) / (2.0 * C)
        return ear
    
    def get_head_angle(self, shape):
        """
        Calculate head angle using facial landmarks.
        """
        # Get nose landmarks
        nose_points = [shape.part(i) for i in self.FACIAL_LANDMARKS["nose"]]
        
        # Calculate nose direction vector
        nose_vector = np.array([nose_points[-1].x - nose_points[0].x,
                              nose_points[-1].y - nose_points[0].y])
        
        # Calculate angle
        angle = np.degrees(np.arctan2(nose_vector[1], nose_vector[0]))
        return angle
    
    def check_liveness(self, frame):
        """
        Check liveness in a frame by detecting blinks and head movements.
        
        Returns:
            tuple: (is_live, frame_with_debug, message)
        """
        if self.start_time is None:
            self.start_time = time.time()
        
        # Check timeout
        if time.time() - self.start_time > self.timeout:
            return False, frame, "Liveness check timeout"
        
        # Convert frame to grayscale
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Detect faces
        faces = self.detector(gray, 0)
        
        frame_with_debug = frame.copy()
        
        if len(faces) == 0:
            return False, frame_with_debug, "No face detected"
        
        if len(faces) > 1:
            return False, frame_with_debug, "Multiple faces detected"
        
        # Get facial landmarks
        face = faces[0]
        shape = self.predictor(gray, face)
        shape_np = np.zeros((68, 2), dtype=int)
        for i in range(68):
            shape_np[i] = (shape.part(i).x, shape.part(i).y)
        
        # Get eye landmarks
        left_eye = [shape.part(i) for i in self.FACIAL_LANDMARKS["left_eye"]]
        right_eye = [shape.part(i) for i in self.FACIAL_LANDMARKS["right_eye"]]
        
        # Calculate eye aspect ratios
        left_ear = self.eye_aspect_ratio(left_eye)
        right_ear = self.eye_aspect_ratio(right_eye)
        ear = (left_ear + right_ear) / 2.0
        
        # Get head angle
        current_angle = self.get_head_angle(shape)
        if self.initial_angle is None:
            self.initial_angle = current_angle
        
        # Check head movement
        angle_diff = abs(current_angle - self.initial_angle)
        if angle_diff > self.HEAD_MOVE_THRESH:
            self.head_moved = True
        
        # Draw debugging information
        # Draw eye contours
        for eye in [left_eye, right_eye]:
            pts = np.array([[p.x, p.y] for p in eye])
            cv2.polylines(frame_with_debug, [pts], True, (0, 255, 0), 1)
        
        # Draw head angle
        cv2.putText(frame_with_debug, f"Head Angle: {current_angle:.2f}", 
                   (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        # Draw EAR
        cv2.putText(frame_with_debug, f"EAR: {ear:.2f}", 
                   (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        # Check for blink
        if ear < self.EYE_AR_THRESH:
            self.COUNTER += 1
        else:
            if self.COUNTER >= self.EYE_AR_CONSEC_FRAMES:
                self.TOTAL_BLINK_COUNT += 1
            self.COUNTER = 0
        
        # Draw blink count
        cv2.putText(frame_with_debug, f"Blinks: {self.TOTAL_BLINK_COUNT}",
                   (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        # Check if all liveness conditions are met
        blink_check = self.TOTAL_BLINK_COUNT >= 2
        head_check = self.head_moved
        
        if blink_check and head_check:
            self.liveness_confirmed = True
            message = "Liveness confirmed!"
        else:
            remaining = []
            if not blink_check:
                remaining.append(f"Blink {2 - self.TOTAL_BLINK_COUNT} more times")
            if not head_check:
                remaining.append("Move head slightly")
            message = " and ".join(remaining)
        
        # Draw liveness status
        color = (0, 255, 0) if self.liveness_confirmed else (0, 0, 255)
        cv2.putText(frame_with_debug, message, (10, 120),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        
        return self.liveness_confirmed, frame_with_debug, message
    
    def reset(self):
        """Reset the liveness detector state."""
        self.TOTAL_BLINK_COUNT = 0
        self.COUNTER = 0
        self.initial_angle = None
        self.head_moved = False
        self.liveness_confirmed = False
        self.start_time = None
