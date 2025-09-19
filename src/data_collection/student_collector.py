"""
Main module for student data collection and face preprocessing.
"""

import os
import cv2
import numpy as np
from pathlib import Path
from datetime import datetime
from typing import Optional, Tuple, Dict
import subprocess
import re

from src.utils.face_alignment import FaceAligner
from src.utils.face_embedding import FaceEmbedding
from src.database.db_manager import DatabaseManager

class StudentDataCollector:
    def __init__(self, camera_index: int = 0):
        """
        Initialize the data collector.
        
        Args:
            camera_index: Index of the camera to use
        """
        self.camera_index = camera_index
        self.face_aligner = FaceAligner()
        self.face_embedding = FaceEmbedding()
        self.cap = None
        
        # Create temporary directory for raw images if needed
        self.raw_dir = Path("data/raw/student_images")
        self.raw_dir.mkdir(parents=True, exist_ok=True)

    def start_camera(self) -> bool:
        """Start the camera capture."""
        try:
            print("Debug: Attempting to open camera...")
            self.cap = cv2.VideoCapture(self.camera_index)
            if not self.cap.isOpened():
                print(f"Debug: Failed to open camera {self.camera_index}")
                return False
            print("Debug: Camera opened successfully")
            return True
        except Exception as e:
            print(f"Debug: Error opening camera: {e}")
            return False

    def stop_camera(self):
        """Release the camera."""
        if self.cap and self.cap.isOpened():
            self.cap.release()
            cv2.destroyAllWindows()

    def capture_student_images(self, student_id: str, num_images: int = 10) -> list:
        """
        Capture multiple images of a student.
        
        Args:
            student_id: Unique identifier for the student
            num_images: Number of images to capture
            
        Returns:
            List of paths to captured images
        """
        if not self.start_camera():
            raise RuntimeError("Could not start camera")

        image_paths = []
        captured_count = 0
        student_dir = self.raw_dir / student_id
        student_dir.mkdir(exist_ok=True)

        print("\nInstructions:")
        print("1. Position your face in the center")
        print("2. Press SPACE when ready to capture")
        print("3. Move your head slightly between captures")
        print("4. Press ESC to finish early\n")
        
        try:
            while captured_count < num_images:
                ret, frame = self.cap.read()
                if not ret:
                    break

                # Display current frame
                display_frame = frame.copy()
                
                # Check face quality in real-time
                quality_ok, message = self.check_face_quality(frame)
                color = (0, 255, 0) if quality_ok else (0, 0, 255)
                
                cv2.putText(
                    display_frame,
                    f"Captured: {captured_count}/{num_images} - {message}",
                    (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    color,
                    2
                )
                cv2.imshow("Capture", display_frame)

                key = cv2.waitKey(1)
                if key == 27:  # ESC key
                    break
                elif key == 32 and quality_ok:  # SPACE key and good quality
                    # Save the image
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    image_path = student_dir / f"{student_id}_{timestamp}.jpg"
                    cv2.imwrite(str(image_path), frame)
                    image_paths.append(image_path)
                    captured_count += 1
                    print(f"Captured image {captured_count}/{num_images}")

        finally:
            self.stop_camera()

        return image_paths

    def process_student_images(self, image_paths: list) -> Tuple[np.ndarray, list]:
        """
        Process student images and generate face embeddings.
        
        Args:
            image_paths: List of paths to student images
            
        Returns:
            Average face embedding and list of individual embeddings
        """
        embeddings = []
        valid_images = 0
        total_images = len(image_paths)
        
        print("\nProcessing captured images...")
        for idx, image_path in enumerate(image_paths, 1):
            print(f"Processing image {idx}/{total_images}...", end='\r')
            
            # Read image
            image = cv2.imread(str(image_path))
            if image is None:
                print(f"\nCould not read image: {image_path}")
                continue

            # Detect and align face
            aligned_face = self.face_aligner.align_face(image)
            if aligned_face is None:
                print(f"\nNo face detected in: {image_path}")
                continue

            # Generate embedding
            embedding = self.face_embedding.generate_embedding(aligned_face)
            if embedding is not None:
                embeddings.append(embedding)
                valid_images += 1

        print(f"\nSuccessfully processed {valid_images}/{total_images} images")

        if not embeddings:
            raise ValueError("No valid face embeddings could be generated")

        # Calculate average embedding
        average_embedding = np.mean(embeddings, axis=0)
        return average_embedding, embeddings

    def validate_student_id(self, student_id: str) -> bool:
        """
        Validate student ID format and check for duplicates.
        
        Args:
            student_id: ID to validate
            
        Returns:
            bool: True if valid and unique
        """
        # Check format (alphanumeric, 3-10 characters)
        if not re.match(r'^[A-Za-z0-9]{3,10}$', student_id):
            print("Error: Student ID must be 3-10 alphanumeric characters")
            return False

        # Check if directory exists
        if (self.raw_dir / student_id).exists():
            print(f"Error: Student ID {student_id} already exists")
            return False

        return True

    def check_face_quality(self, frame) -> Tuple[bool, str]:
        """
        Check if the face in the frame meets quality requirements.
        
        Args:
            frame: Image frame to check
            
        Returns:
            Tuple of (bool, str) indicating if quality is good and why
        """
        # Try to detect and align face
        aligned_face = self.face_aligner.align_face(frame)
        if aligned_face is None:
            return False, "No face detected"

        # Check image brightness
        brightness = np.mean(aligned_face)
        if brightness < 40:
            return False, "Image too dark"
        if brightness > 240:
            return False, "Image too bright"

        # Check face size (aligned face should be 112x112)
        if aligned_face.shape[0] < 112 or aligned_face.shape[1] < 112:
            return False, "Face too small"

        return True, "OK"

    def update_embeddings_database(self):
        """
        Update the embeddings database by running the processing script.
        """
        print("\nUpdating embeddings database...")
        try:
            import sys
            script_path = Path("src/face_recognition/process_faces.py")
            project_root = Path(__file__).resolve().parent.parent.parent
            subprocess.run([sys.executable, str(script_path)], check=True, cwd=str(project_root))
            print("Successfully updated embeddings database")
            return True
        except subprocess.CalledProcessError as e:
            print(f"Error updating embeddings database: {e}")
            return False

    def register_student(self, student_data: Dict) -> bool:
        """
        Register a new student with their face embeddings.
        
        Args:
            student_data: Dictionary containing student information
            
        Returns:
            bool: Success status
        """
        student_id = student_data['student_id']
        
        try:
            # Validate student ID
            if not self.validate_student_id(student_id):
                return False

            print(f"\nStarting registration for student ID: {student_id}")
            
            # Capture student images
            image_paths = self.capture_student_images(student_id)
            if not image_paths:
                raise ValueError("No images captured")

            # Process images and get embeddings
            average_embedding, _ = self.process_student_images(image_paths)
            
            # Add face embedding to student data
            student_data['face_encoding'] = average_embedding

            # Store in database
            print("\nSaving to database...")
            with DatabaseManager() as db:
                if not db.connect():
                    raise ConnectionError("Could not connect to database")
                
                if not db.add_student(student_data):
                    raise RuntimeError("Failed to add student to database")

            # Update embeddings database
            if not self.update_embeddings_database():
                print("Warning: Failed to update embeddings database")
                return False

            print(f"\nSuccessfully registered student {student_id}")
            return True

        except Exception as e:
            print(f"\nError registering student: {e}")
            return False

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop_camera()
