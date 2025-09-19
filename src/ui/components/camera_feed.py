"""
Real-time camera feed component with face detection and recognition overlay.
"""
import streamlit as st
import cv2
import numpy as np
from pathlib import Path
import sys
from typing import Tuple, List, Dict
import time

# Add project root to Python path
project_root = Path(__file__).parent.parent.parent.parent
sys.path.append(str(project_root))

from src.face_recognition.attendance_pipeline import AttendanceSystem

class CameraFeed:
    def __init__(self):
        """Initialize the camera feed component"""
        # Fixed display size for camera feed
        self.frame_width = 960
        self.frame_height = 540
        if 'attendance_system' not in st.session_state:
            st.session_state.attendance_system = AttendanceSystem(
                detection_confidence=0.5,
                recognition_confidence=0.7
            )
        
        if 'camera_active' not in st.session_state:
            st.session_state.camera_active = False
            
    def get_status_icon(self, result: Dict) -> Tuple[str, str]:
        """Get status icon and color based on recognition result"""
        if not result['student_id']:
            return "❌", "red"
        
        if result.get('is_live', False) and result['recognition_confidence'] >= 0.7:
            return "✅", "green"
        elif result.get('is_spoof', False):
            return "⚠️", "orange"
        else:
            return "⚠️", "yellow"
            
    def draw_overlay(self, frame: np.ndarray, results: List[Dict]) -> np.ndarray:
        """Draw bounding boxes, names, and status icons on the frame"""
        overlay = frame.copy()
        
        for result in results:
            if 'bbox' not in result:
                continue
                
            # Get bounding box coordinates
            x1, y1, x2, y2 = result['bbox']
            
            # Get status icon and color
            icon, color = self.get_status_icon(result)
            
            # Convert color name to BGR
            color_map = {
                'red': (0, 0, 255),
                'green': (0, 255, 0),
                'yellow': (0, 255, 255),
                'orange': (0, 165, 255)
            }
            bbox_color = color_map[color]
            
            # Draw bounding box
            cv2.rectangle(overlay, (x1, y1), (x2, y2), bbox_color, 2)
            
            # Prepare text
            name = result.get('student_id', 'Unknown')
            confidence = result.get('recognition_confidence', 0)
            text = f"{name} ({confidence:.2f}) {icon}"
            
            # Draw text background
            text_size = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]
            cv2.rectangle(overlay, 
                         (x1, y1 - 25), 
                         (x1 + text_size[0], y1),
                         bbox_color, -1)
            
            # Draw text
            cv2.putText(overlay, text,
                       (x1, y1 - 5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        return overlay

    def render(self):
        """Render the camera feed component"""
        # Camera controls
        col1, col2 = st.columns([4, 1])
        
        with col1:
            st.markdown("### Real-time Attendance Monitor")
        
        with col2:
            if st.button("Toggle Camera", key="camera_toggle"):
                st.session_state.camera_active = not st.session_state.camera_active
                # Reload embeddings when (re)starting camera so new registrations are recognized
                if st.session_state.camera_active:
                    try:
                        st.session_state.attendance_system.recognizer.load_embedding_database()
                    except Exception:
                        pass
        
        # Create placeholder for video feed
        video_placeholder = st.empty()
        
        if st.session_state.camera_active:
            try:
                cap = cv2.VideoCapture(0)
                
                while st.session_state.camera_active:
                    ret, frame = cap.read()
                    if not ret:
                        st.error("Error accessing camera feed")
                        break
                    
                    # Process frame through attendance system
                    annotated_frame, results = st.session_state.attendance_system.process_frame(frame)
                    
                    # Draw our custom overlay
                    display_frame = self.draw_overlay(annotated_frame, results)
                    
                    # Convert BGR to RGB
                    display_frame = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
                    
                    # Resize to fixed dimensions and display the frame
                    display_frame = cv2.resize(display_frame, (self.frame_width, self.frame_height))
                    video_placeholder.image(display_frame, channels="RGB", width=self.frame_width)
                    
                    # Add a small delay to reduce CPU usage
                    time.sleep(0.1)
                
                cap.release()
                
            except Exception as e:
                st.error(f"Error: {str(e)}")
                if 'cap' in locals():
                    cap.release()
        else:
            # Show placeholder image when camera is inactive
            video_placeholder.markdown("""
                <div style="display: flex; justify-content: center; align-items: center; 
                            height: 540px; background-color: #2d2d2d; color: white;
                            border-radius: 10px;">
                    <div style="text-align: center;">
                        <h3>Camera Feed Inactive</h3>
                        <p>Click 'Toggle Camera' to start monitoring</p>
                    </div>
                </div>
            """, unsafe_allow_html=True)
