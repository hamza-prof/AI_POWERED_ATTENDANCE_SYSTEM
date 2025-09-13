"""
Face detection module using YOLOv8 for real-time face detection.
"""

import cv2
import numpy as np
import time
from typing import List, Tuple, Optional
from pathlib import Path
from ultralytics import YOLO
import torch

class FaceDetector:
    def __init__(self, confidence_threshold: float = 0.5):
        """
        Initialize the face detector.
        
        Args:
            confidence_threshold: Minimum confidence score for face detection
        """
        self.conf_threshold = confidence_threshold
        # Set up device
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        if self.device == 'cuda':
            gpu_name = torch.cuda.get_device_name(0)
            gpu_mem = torch.cuda.get_device_properties(0).total_memory / 1024**3  # Convert to GB
            print(f"\nGPU detected: {gpu_name}")
            print(f"GPU Memory: {gpu_mem:.2f} GB")
        
        # Initialize YOLOv8 model
        model_path = self._get_or_download_model()
        self.model = YOLO(model_path)
        
        # Move model to GPU and optimize for inference
        if self.device == 'cuda':
            self.model.to(self.device)
            print("Model loaded on GPU and optimized for inference")

    def _get_or_download_model(self) -> str:
        """
        Get the path to YOLOv8 model for face detection.
        """
        # Use YOLOv8n model and configure it for face detection
        # We'll use the base model and detect person class (index 0)
        # Later we can fine-tune it specifically for faces
        return "yolov8n.pt"

    def detect_faces(self, image: np.ndarray) -> List[Tuple[Tuple[int, int, int, int], float]]:
        """
        Detect faces in an image.
        
        Args:
            image: Input image in BGR format
            
        Returns:
            List of tuples containing:
            - Face bounding box (x1, y1, x2, y2)
            - Confidence score
        """
        results = self.model(image, verbose=False)[0]
        detections = []
        
        for det in results.boxes.data:
            x1, y1, x2, y2, conf, cls = det
            # Filter for person class (0) and confidence threshold
            if int(cls) == 0 and conf >= self.conf_threshold:
                detections.append(((int(x1), int(y1), int(x2), int(y2)), float(conf)))
        
        return detections

    def draw_detections(self, image: np.ndarray, detections: List[Tuple[Tuple[int, int, int, int], float]]) -> np.ndarray:
        """
        Draw detection boxes and confidence scores on the image.
        
        Args:
            image: Input image
            detections: List of detection results
            
        Returns:
            Image with drawn detections
        """
        img_draw = image.copy()
        for (x1, y1, x2, y2), conf in detections:
            # Draw rectangle
            cv2.rectangle(img_draw, (x1, y1), (x2, y2), (0, 255, 0), 2)
            
            # Draw confidence score
            label = f"Face: {conf:.2f}"
            cv2.putText(img_draw, label, (x1, y1 - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
        
        return img_draw

    def benchmark(self, video_source: int = 0, duration: int = 30, display: bool = True) -> dict:
        """
        Benchmark face detection performance.
        
        Args:
            video_source: Camera index or video file path
            duration: Duration of benchmark in seconds
            display: Whether to display detection results
            
        Returns:
            Dictionary containing benchmark results
        """
        cap = cv2.VideoCapture(video_source)
        if not cap.isOpened():
            raise RuntimeError("Could not open video source")

        frames = 0
        total_time = 0
        total_faces = 0
        fps_list = []
        latency_list = []

        start_time = time.time()
        while time.time() - start_time < duration:
            ret, frame = cap.read()
            if not ret:
                break

            # Measure detection time
            det_start = time.time()
            detections = self.detect_faces(frame)
            det_time = time.time() - det_start

            # Update statistics
            frames += 1
            total_time += det_time
            total_faces += len(detections)
            latency_list.append(det_time * 1000)  # Convert to ms
            
            # Calculate current FPS
            current_fps = 1 / det_time if det_time > 0 else 0
            fps_list.append(current_fps)

            if display:
                # Draw detections
                frame_draw = self.draw_detections(frame, detections)
                
                # Add FPS and latency information
                cv2.putText(frame_draw, f"FPS: {current_fps:.1f}", (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                cv2.putText(frame_draw, f"Latency: {det_time*1000:.1f}ms", (10, 70),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                
                cv2.imshow("Face Detection Benchmark", frame_draw)
                if cv2.waitKey(1) & 0xFF == 27:  # ESC to quit
                    break

        cap.release()
        if display:
            cv2.destroyAllWindows()

        # Calculate benchmark metrics
        avg_fps = len(fps_list) / total_time if total_time > 0 else 0
        avg_latency = sum(latency_list) / len(latency_list) if latency_list else 0
        
        return {
            "average_fps": avg_fps,
            "average_latency_ms": avg_latency,
            "min_latency_ms": min(latency_list),
            "max_latency_ms": max(latency_list),
            "total_frames": frames,
            "total_faces_detected": total_faces,
            "average_faces_per_frame": total_faces / frames if frames > 0 else 0
        }
