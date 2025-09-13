"""
Face embedding generation using FaceNet model.
"""

import cv2
import numpy as np
import torch
from facenet_pytorch import InceptionResnetV1
from typing import Optional

class FaceEmbedding:
    def __init__(self, model_name: str = 'vggface2'):
        """
        Initialize the face embedding generator.
        
        Args:
            model_name: Name of the pretrained model to use ('vggface2' or 'casia-webface')
        """
        print("\nInitializing face recognition model...")
        print("Downloading pre-trained FaceNet model (this may take a few minutes)...")
        
        # Initialize the FaceNet model
        self.model = InceptionResnetV1(pretrained=model_name)
        self.model.eval()
        
        # Move to GPU if available
        self.device = torch.device('cuda:0' if torch.cuda.is_available() else 'cpu')
        print(f"Using device: {self.device}")
        self.model = self.model.to(self.device)
        print("Face recognition model initialized successfully!")
        
        # Set image preprocessing parameters
        self.image_size = 160
        self.mean = 127.5
        self.std = 128.0

    def preprocess_face(self, face_image: np.ndarray) -> torch.Tensor:
        """
        Preprocess face image for the model.
        
        Args:
            face_image: Input face image (BGR format)
            
        Returns:
            Preprocessed image tensor
        """
        # Resize image
        face_image = cv2.resize(face_image, (self.image_size, self.image_size))
        
        # Convert BGR to RGB
        face_image = cv2.cvtColor(face_image, cv2.COLOR_BGR2RGB)
        
        # Normalize pixel values
        face_image = (face_image - self.mean) / self.std
        
        # Convert to torch tensor and add batch dimension
        face_tensor = torch.from_numpy(face_image.transpose(2, 0, 1)).float()
        face_tensor = face_tensor.unsqueeze(0)
        
        return face_tensor.to(self.device)

    def generate_embedding(self, face_image: np.ndarray) -> Optional[np.ndarray]:
        """
        Generate face embedding for an aligned face image.
        
        Args:
            face_image: Aligned face image
            
        Returns:
            512-dimensional face embedding or None if failed
        """
        try:
            # Preprocess the face
            face_tensor = self.preprocess_face(face_image)
            
            # Generate embedding
            with torch.no_grad():
                embedding = self.model(face_tensor)
                
            # Convert to numpy array
            embedding = embedding.cpu().numpy().flatten()
            
            # Normalize embedding
            embedding = embedding / np.linalg.norm(embedding)
            
            return embedding
            
        except Exception as e:
            print(f"Error generating embedding: {e}")
            return None
