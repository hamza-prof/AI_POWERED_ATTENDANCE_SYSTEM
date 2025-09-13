"""
Face alignment utilities using dlib's facial landmarks.
"""

import cv2
import dlib
import numpy as np
from typing import Optional

class FaceAligner:
    def __init__(self, desired_face_width: int = 256):
        """
        Initialize the face aligner.
        
        Args:
            desired_face_width: Width of the output aligned face image
        """
        # Initialize dlib's face detector and facial landmarks predictor
        self.detector = dlib.get_frontal_face_detector()
        
        # Load facial landmarks predictor
        predictor_path = "models/shape_predictor_68_face_landmarks.dat"
        self.predictor = dlib.shape_predictor(predictor_path)
        
        self.desired_face_width = desired_face_width
        self.desired_face_height = desired_face_width

    def get_landmarks(self, image: np.ndarray) -> Optional[np.ndarray]:
        """
        Detect facial landmarks in an image.
        
        Args:
            image: Input image
            
        Returns:
            Array of facial landmarks or None if no face detected
        """
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Detect faces
        faces = self.detector(gray, 1)
        if not faces:
            return None
            
        # Get facial landmarks
        landmarks = self.predictor(gray, faces[0])
        landmarks_points = np.zeros((68, 2), dtype=np.float32)
        
        for i in range(68):
            landmarks_points[i] = (landmarks.part(i).x, landmarks.part(i).y)
            
        return landmarks_points

    def align_face(self, image: np.ndarray) -> Optional[np.ndarray]:
        """
        Detect, align, and crop a face from an image.
        
        Args:
            image: Input image
            
        Returns:
            Aligned and cropped face image or None if no face detected
        """
        landmarks = self.get_landmarks(image)
        if landmarks is None:
            return None
            
        # Get the center of each eye
        left_eye_center = landmarks[36:42].mean(axis=0)
        right_eye_center = landmarks[42:48].mean(axis=0)
        
        # Calculate angle to align eyes horizontally
        dy = right_eye_center[1] - left_eye_center[1]
        dx = right_eye_center[0] - left_eye_center[0]
        angle = np.degrees(np.arctan2(dy, dx))
        
        # Calculate desired eye position
        desired_left_eye_x = 0.35
        desired_right_eye_x = 1.0 - desired_left_eye_x
        
        # Calculate scale to fit face to desired size
        dist = np.sqrt((dx ** 2) + (dy ** 2))
        desired_dist = (desired_right_eye_x - desired_left_eye_x) * self.desired_face_width
        scale = desired_dist / dist
        
        # Get rotation matrix
        eyes_center = ((left_eye_center + right_eye_center) * 0.5)
        eyes_center = (int(eyes_center[0]), int(eyes_center[1]))
        rotation_matrix = cv2.getRotationMatrix2D(
            eyes_center, angle, scale
        )
        
        # Update translation component of rotation matrix
        tx = self.desired_face_width * 0.5
        ty = self.desired_face_height * desired_left_eye_x
        rotation_matrix[0, 2] += (tx - eyes_center[0])
        rotation_matrix[1, 2] += (ty - eyes_center[1])
        
        # Perform the affine transformation
        aligned_face = cv2.warpAffine(
            image,
            rotation_matrix,
            (self.desired_face_width, self.desired_face_height),
            flags=cv2.INTER_CUBIC
        )
        
        return aligned_face
