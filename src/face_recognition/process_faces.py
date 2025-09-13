"""
Process saved face images and create embeddings database.
"""

import sys
from pathlib import Path
import cv2
import numpy as np
from tqdm import tqdm

# Add project root to Python path
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

from src.face_recognition.recognizer import FaceRecognizer
from src.utils.face_alignment import FaceAligner

def process_student_images():
    """Process all student images and create embeddings database."""
    print("\nProcessing student images and creating embeddings database...")
    
    # Initialize components
    recognizer = FaceRecognizer(confidence_threshold=0.7)
    aligner = FaceAligner()
    
    # Get all student directories
    raw_data_dir = Path("data/raw/student_images")
    student_dirs = [d for d in raw_data_dir.iterdir() if d.is_dir()]
    
    if not student_dirs:
        print("No student images found!")
        return
    
    # Process each student's images
    for student_dir in student_dirs:
        student_id = student_dir.name
        print(f"\nProcessing images for student: {student_id}")
        
        # Get all images for this student
        image_files = list(student_dir.glob("*.jpg"))
        face_images = []
        
        for img_path in tqdm(image_files, desc="Processing images"):
            # Read image
            img = cv2.imread(str(img_path))
            if img is None:
                print(f"Could not read image: {img_path}")
                continue
            
            # Align face
            aligned_face = aligner.align_face(img)
            if aligned_face is not None:
                face_images.append(aligned_face)
        
        if not face_images:
            print(f"No valid face images found for {student_id}")
            continue
        
        # Add faces to recognizer
        print(f"Adding {len(face_images)} faces to database...")
        success = recognizer.bulk_add_faces({student_id: face_images})
        
        if success.get(student_id, False):
            print(f"Successfully added {student_id} to database")
        else:
            print(f"Failed to add {student_id} to database")
    
    print("\nFinished processing all student images")

if __name__ == "__main__":
    process_student_images()
