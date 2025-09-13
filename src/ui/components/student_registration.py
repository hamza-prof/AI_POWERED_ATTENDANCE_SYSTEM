"""
Student registration component integrated with StudentDataCollector.
"""
import streamlit as st
from pathlib import Path
import sys
from datetime import datetime
import time
from typing import Optional

# Add project root to Python path
project_root = Path(__file__).parent.parent.parent.parent
sys.path.append(str(project_root))

from src.data_collection.student_collector import StudentDataCollector
from src.database.db_manager import DatabaseManager

class StudentRegistration:
    def __init__(self):
        """Initialize the student registration component"""
        # Initialize session states
        if 'registration_step' not in st.session_state:
            st.session_state.registration_step = 'info'
        if 'current_student' not in st.session_state:
            st.session_state.current_student = None
        if 'collector' not in st.session_state:
            st.session_state.collector = None
            
    def validate_student_id(self, student_id: str) -> bool:
        """Validate student ID format and uniqueness"""
        # Use StudentDataCollector's validation
        collector = StudentDataCollector()
        return collector.validate_student_id(student_id)
            
    def render_info_form(self):
        """Render the student information form"""
        st.markdown("### Student Registration")
        
        with st.form("student_info_form"):
            # Student ID
            student_id = st.text_input(
                "Student ID *", 
                help="Enter a unique identifier for the student (3-10 alphanumeric characters)"
            ).strip()
            
            # Name fields
            col1, col2 = st.columns(2)
            with col1:
                first_name = st.text_input(
                    "First Name *",
                    help="Enter student's first name"
                ).strip()
            with col2:
                last_name = st.text_input(
                    "Last Name *",
                    help="Enter student's last name"
                ).strip()
            
            # Email
            email = st.text_input(
                "Email *",
                help="Enter student's email address"
            ).strip()
            
            # Enrollment date
            enrollment_date = st.date_input(
                "Enrollment Date *",
                help="Select the student's enrollment date"
            )
            
            # Submit button
            submit_button = st.form_submit_button("Proceed to Photo Capture")
            
            if submit_button:
                # Validate required fields
                if not all([student_id, first_name, last_name, email, enrollment_date]):
                    st.error("Please fill in all required fields")
                    return
                    
                # Validate student ID
                if not self.validate_student_id(student_id):
                    return
                    
                # Store student info and proceed to photo capture
                st.session_state.current_student = {
                    'student_id': student_id,
                    'first_name': first_name,
                    'last_name': last_name,
                    'email': email,
                    'enrollment_date': enrollment_date
                }
                st.session_state.registration_step = 'photo'
                st.rerun()
            
    def render_info_form(self):
        """Render the student information form"""
        st.markdown("### Student Registration")
        
        with st.form("student_info_form"):
            # Student ID
            student_id = st.text_input(
                "Student ID *", 
                help="Enter a unique identifier for the student (max 20 characters)"
            ).strip()
            
            # Name fields
            col1, col2 = st.columns(2)
            with col1:
                first_name = st.text_input(
                    "First Name *",
                    help="Enter student's first name"
                ).strip()
            with col2:
                last_name = st.text_input(
                    "Last Name *",
                    help="Enter student's last name"
                ).strip()
            
            # Email
            email = st.text_input(
                "Email *",
                help="Enter student's email address"
            ).strip()
            
            # Enrollment date
            enrollment_date = st.date_input(
                "Enrollment Date *",
                help="Select the student's enrollment date"
            )
            
            # Submit button
            submit_button = st.form_submit_button("Proceed to Photo Capture")
            
            if submit_button:
                # Validate required fields
                if not all([student_id, first_name, last_name, email, enrollment_date]):
                    st.error("Please fill in all required fields")
                    return
                    
                # Validate student ID
                if not self.validate_student_id(student_id):
                    st.error("Invalid or duplicate Student ID")
                    return
                    
                # Store student info and proceed to photo capture
                st.session_state.current_student = {
                    'student_id': student_id,
                    'first_name': first_name,
                    'last_name': last_name,
                    'email': email,
                    'enrollment_date': enrollment_date
                }
                st.session_state.registration_step = 'photo'
                st.rerun()
                
    def render_photo_capture(self):
        """Render the photo capture interface"""
        student = st.session_state.current_student
        st.markdown("### Photo Capture")
        st.markdown(f"Capturing photos for: **{student['first_name']} {student['last_name']}**")
        
        # Instructions in an expander
        with st.expander("📸 Photo Capture Instructions", expanded=True):
            st.markdown("""
            1. **Position yourself:**
               - Center your face in the frame
               - Keep your face clearly visible
               - Maintain good lighting
            
            2. **Controls:**
               - Press SPACE to capture a photo
               - Press ESC to finish early
               
            3. **Tips for best results:**
               - Move your head slightly between captures
               - Maintain good lighting
               - Follow the quality indicators
            """)

        if st.button("Start Camera"):
            try:
                # Initialize collector if not exists or create new instance
                if not st.session_state.collector:
                    st.session_state.collector = StudentDataCollector()
                
                # Use the collector to capture images
                image_paths = st.session_state.collector.capture_student_images(
                    student['student_id'],
                    num_images=10
                )
                
                if image_paths:
                    # Process the captured images
                    try:
                        # Process images and get embeddings
                        st.info("Processing captured images...")
                        average_embedding, embeddings = st.session_state.collector.process_student_images(image_paths)
                        
                        if average_embedding is None:
                            st.error("Failed to generate face embeddings")
                            return
                            
                        st.info("Registering student in database...")
                        # Add face embedding to student data
                        student['face_encoding'] = average_embedding  # Already a numpy array
                        
                        # Register in database
                        with DatabaseManager() as db:
                            if db.add_student(student):
                                st.success("Student registered successfully!")
                                # Update embeddings database
                                st.info("Updating face recognition database...")
                                if st.session_state.collector.update_embeddings_database():
                                    st.success("Face recognition database updated!")
                                else:
                                    st.warning("Warning: Failed to update recognition database")
                                
                                # Reset states after successful registration
                                time.sleep(2)
                                st.session_state.registration_step = 'info'
                                st.session_state.current_student = None
                                st.session_state.collector = None
                                st.rerun()
                            else:
                                st.error("Failed to register student in database")
                    except Exception as e:
                        st.error(f"Error processing images: {str(e)}")
                        st.error("Debug info:")
                        st.write({
                            "Number of images": len(image_paths),
                            "Image paths": image_paths,
                            "Error type": type(e).__name__
                        })
                else:
                    st.warning("No images were captured. Please try again.")
                    
            except Exception as e:
                st.error(f"Error during capture: {str(e)}")
        
        if st.button("Cancel Registration"):
            st.session_state.registration_step = 'info'
            st.session_state.current_student = None
            st.session_state.collector = None
            st.rerun()
            
    def render(self):
        """Main render method for the registration component"""
        if st.session_state.registration_step == 'info':
            self.render_info_form()
        else:
            self.render_photo_capture()
