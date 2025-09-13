"""
Face recognition module using FaceNet for embedding extraction and matching.
"""

import torch
import numpy as np
from typing import Dict, List, Tuple, Optional
from pathlib import Path
import pickle
from datetime import datetime
from facenet_pytorch import InceptionResnetV1
import cv2
from PIL import Image
from torchvision import transforms
from scipy.spatial.distance import cosine

class FaceRecognizer:
    def __init__(self, 
                 confidence_threshold: float = 0.7,
                 embedding_size: int = 512):
        """
        Initialize face recognition module.
        
        Args:
            confidence_threshold: Minimum confidence score for face recognition
            embedding_size: Size of face embeddings
        """
        self.confidence_threshold = confidence_threshold
        self.embedding_size = embedding_size
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        
        # Initialize FaceNet model
        print(f"\nInitializing FaceNet model on {self.device}...")
        self.model = InceptionResnetV1(pretrained='vggface2').to(self.device)
        self.model.eval()
        
        # Image preprocessing
        self.preprocess = transforms.Compose([
            transforms.Resize((160, 160)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.5, 0.5, 0.5], std=[0.5, 0.5, 0.5])
        ])
        
        # Initialize embedding database
        self.embedding_db: Dict[str, np.ndarray] = {}
        self.load_embedding_database()

    def load_embedding_database(self, db_path: str = "data/processed/embeddings.pkl"):
        """Load saved face embeddings from disk."""
        db_path = Path(db_path)
        if db_path.exists():
            with open(db_path, 'rb') as f:
                self.embedding_db = pickle.load(f)
            print(f"Loaded {len(self.embedding_db)} face embeddings")
        else:
            print("No existing embedding database found")

    def save_embedding_database(self, db_path: str = "data/processed/embeddings.pkl"):
        """Save face embeddings to disk."""
        db_path = Path(db_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        with open(db_path, 'wb') as f:
            pickle.dump(self.embedding_db, f)
        print(f"Saved {len(self.embedding_db)} face embeddings")

    def get_embedding(self, face_img: np.ndarray) -> Optional[np.ndarray]:
        """
        Generate embedding for a face image.
        
        Args:
            face_img: Aligned face image (RGB)
            
        Returns:
            512-dimensional face embedding
        """
        try:
            # Convert BGR to RGB if needed
            if len(face_img.shape) == 3 and face_img.shape[2] == 3:
                if face_img.dtype != np.uint8:
                    face_img = (face_img * 255).astype(np.uint8)
                face_img = cv2.cvtColor(face_img, cv2.COLOR_BGR2RGB)
            
            # Convert to PIL Image
            pil_img = Image.fromarray(face_img)
            
            # Preprocess
            img_tensor = self.preprocess(pil_img).unsqueeze(0).to(self.device)
            
            # Generate embedding
            with torch.no_grad():
                embedding = self.model(img_tensor)
                
            # Convert to numpy and normalize
            embedding = embedding.cpu().numpy().flatten()
            embedding = embedding / np.linalg.norm(embedding)
            
            return embedding
            
        except Exception as e:
            print(f"Error generating embedding: {e}")
            return None

    def add_face(self, student_id: str, face_img: np.ndarray) -> bool:
        """
        Add a new face to the database.
        
        Args:
            student_id: Unique identifier for the student
            face_img: Aligned face image
            
        Returns:
            Success status
        """
        embedding = self.get_embedding(face_img)
        if embedding is not None:
            self.embedding_db[student_id] = embedding
            self.save_embedding_database()
            return True
        return False

    def find_match(self, face_img: np.ndarray) -> Tuple[Optional[str], float]:
        """
        Find matching student for a face image.
        
        Args:
            face_img: Aligned face image
            
        Returns:
            Tuple of (student_id, confidence_score) or (None, 0.0) if no match
        """
        if not self.embedding_db:
            return None, 0.0
        
        # Get embedding for the query face
        query_embedding = self.get_embedding(face_img)
        if query_embedding is None:
            return None, 0.0
        
        # Find best match
        best_match = None
        best_score = 0.0
        
        for student_id, stored_embedding in self.embedding_db.items():
            # Calculate similarity (1 - cosine distance)
            similarity = 1 - cosine(query_embedding, stored_embedding)
            
            if similarity > best_score:
                best_score = similarity
                best_match = student_id
        
        # Check if the best match exceeds our confidence threshold
        if best_score >= self.confidence_threshold:
            return best_match, best_score
        
        return None, 0.0

    def bulk_add_faces(self, face_data: Dict[str, List[np.ndarray]]) -> Dict[str, bool]:
        """
        Add multiple faces for multiple students.
        
        Args:
            face_data: Dictionary mapping student_ids to lists of face images
            
        Returns:
            Dictionary mapping student_ids to success status
        """
        results = {}
        for student_id, faces in face_data.items():
            # Calculate average embedding from all faces
            embeddings = []
            for face in faces:
                embedding = self.get_embedding(face)
                if embedding is not None:
                    embeddings.append(embedding)
            
            if embeddings:
                avg_embedding = np.mean(embeddings, axis=0)
                avg_embedding = avg_embedding / np.linalg.norm(avg_embedding)
                self.embedding_db[student_id] = avg_embedding
                results[student_id] = True
            else:
                results[student_id] = False
        
        if any(results.values()):
            self.save_embedding_database()
        
        return results
