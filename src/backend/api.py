"""
FastAPI backend for the Smart Classroom Attendance System.
"""

from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Optional
import numpy as np
import json
from datetime import datetime, timedelta
import pandas as pd
from pathlib import Path
import uvicorn
import cv2
import base64

from src.data_collection.student_collector import StudentDataCollector
from src.database.db_manager import DatabaseManager
from src.face_recognition.recognizer import FaceRecognizer
from src.utils.face_embedding import FaceEmbedding

# Initialize FastAPI app
app = FastAPI(
    title="Smart Classroom Attendance API",
    description="Backend API for the Smart Classroom Attendance System",
    version="1.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize components
face_embedding = FaceEmbedding()
student_collector = StudentDataCollector()
face_recognizer = FaceRecognizer()

# Models
class StudentBase(BaseModel):
    student_id: str
    first_name: str
    last_name: str
    email: str
    course_id: str

class SessionBase(BaseModel):
    course_id: str
    duration: int
    start_time: str

class AttendanceRecord(BaseModel):
    student_id: str
    session_id: int
    confidence: float
    is_live: bool

class DateRange(BaseModel):
    start_date: str
    end_date: str
    course_id: Optional[str] = None

# Routes
@app.post("/register_student")
async def register_student(
    student: StudentBase,
    background_tasks: BackgroundTasks,
    images: List[UploadFile] = File(...)
):
    """Register a new student with face embeddings."""
    try:
        # Create student directory
        student_dir = Path(f"data/raw/student_images/{student.student_id}")
        student_dir.mkdir(parents=True, exist_ok=True)
        
        # Save uploaded images
        image_paths = []
        for idx, image in enumerate(images):
            content = await image.read()
            nparr = np.frombuffer(content, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if img is None:
                raise HTTPException(status_code=400, detail=f"Invalid image format in image {idx + 1}")
            
            # Save image
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            image_path = student_dir / f"{student.student_id}_{timestamp}_{idx}.jpg"
            cv2.imwrite(str(image_path), img)
            image_paths.append(image_path)
        
        # Process images and get embedding
        embedding, _ = student_collector.process_student_images(image_paths)
        
        # Prepare student data
        student_data = student.dict()
        student_data['face_encoding'] = embedding.tolist()
        student_data['enrollment_date'] = datetime.now().strftime('%Y-%m-%d')
        
        # Add to database
        with DatabaseManager() as db:
            if not db.connect():
                raise HTTPException(status_code=500, detail="Database connection failed")
            if not db.add_student(student_data):
                raise HTTPException(status_code=500, detail="Failed to add student to database")
        
        # Update embeddings database in background
        background_tasks.add_task(student_collector.update_embeddings_database)
        
        return {"message": "Student registered successfully", "student_id": student.student_id}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/mark_attendance")
async def mark_attendance(record: AttendanceRecord):
    """Mark attendance for a student."""
    try:
        with DatabaseManager() as db:
            if not db.connect():
                raise HTTPException(status_code=500, detail="Database connection failed")
            
            # Record attendance
            attendance_data = {
                'session_id': record.session_id,
                'student_id': record.student_id,
                'timestamp': datetime.now(),
                'confidence': record.confidence,
                'method': 'face_recognition_with_liveness',
                'liveness_verified': record.is_live
            }
            
            if not db.record_attendance(attendance_data):
                raise HTTPException(status_code=500, detail="Failed to record attendance")
            
            return {"message": "Attendance recorded successfully"}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/get_attendance_logs")
async def get_attendance_logs(date_range: DateRange):
    """Get attendance logs for the specified date range."""
    try:
        with DatabaseManager() as db:
            if not db.connect():
                raise HTTPException(status_code=500, detail="Database connection failed")
            
            # Get attendance records
            query = """
                SELECT 
                    ar.record_id,
                    ar.session_id,
                    cs.course_id,
                    ar.student_id,
                    CONCAT(s.first_name, ' ', s.last_name) as student_name,
                    ar.checkpoint_time,
                    ar.attendance_status,
                    ar.verification_method,
                    ar.confidence_score,
                    cs.session_date,
                    cs.start_time,
                    cs.end_time
                FROM attendance_records ar
                JOIN class_sessions cs ON ar.session_id = cs.session_id
                JOIN students s ON ar.student_id = s.student_id
                WHERE cs.session_date BETWEEN %s AND %s
            """
            
            params = [date_range.start_date, date_range.end_date]
            
            if date_range.course_id:
                query += " AND cs.course_id = %s"
                params.append(date_range.course_id)
            
            records = db.fetch_all(query, params)
            
            if not records:
                return {"message": "No records found", "records": []}
            
            # Convert to pandas DataFrame for easy manipulation
            df = pd.DataFrame(records)
            
            # Calculate attendance stats
            stats = {
                "total_sessions": df['session_id'].nunique(),
                "total_students": df['student_id'].nunique(),
                "average_attendance": (df['attendance_status'] == 'present').mean() * 100,
                "early_departures": len(df[df['attendance_status'] == 'early_departure'])
            }
            
            # Format records for response
            formatted_records = df.to_dict('records')
            
            return {
                "message": "Records retrieved successfully",
                "stats": stats,
                "records": formatted_records
            }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/get_session_status/{session_id}")
async def get_session_status(session_id: int):
    """Get real-time status of a session."""
    try:
        with DatabaseManager() as db:
            if not db.connect():
                raise HTTPException(status_code=500, detail="Database connection failed")
            
            # Get session details
            session_query = """
                SELECT * FROM class_sessions 
                WHERE session_id = %s
            """
            session = db.fetch_one(session_query, [session_id])
            
            if not session:
                raise HTTPException(status_code=404, detail="Session not found")
            
            # Get attendance summary
            summary_query = """
                SELECT 
                    s.student_id,
                    CONCAT(s.first_name, ' ', s.last_name) as student_name,
                    asu.checkpoints_present,
                    asu.total_checkpoints,
                    asu.attendance_score,
                    asu.final_status,
                    asu.last_seen_time,
                    asu.early_departure_time
                FROM students s
                LEFT JOIN attendance_summary asu ON s.student_id = asu.student_id
                WHERE asu.session_id = %s
            """
            summary = db.fetch_all(summary_query, [session_id])
            
            # Calculate statistics
            total_students = len(summary)
            present_students = sum(1 for s in summary if s['final_status'] == 'present')
            early_departures = sum(1 for s in summary if s['final_status'] == 'early_departure')
            
            return {
                "session": session,
                "summary": summary,
                "stats": {
                    "total_students": total_students,
                    "present_students": present_students,
                    "absent_students": total_students - present_students,
                    "early_departures": early_departures,
                    "attendance_rate": (present_students / total_students * 100) if total_students > 0 else 0
                }
            }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/start_session")
async def start_session(session: SessionBase):
    """Start a new class session."""
    try:
        with DatabaseManager() as db:
            if not db.connect():
                raise HTTPException(status_code=500, detail="Database connection failed")
            
            # Create new session
            start_time = datetime.fromisoformat(session.start_time)
            end_time = start_time + timedelta(minutes=session.duration)
            
            session_data = {
                'course_id': session.course_id,
                'session_date': start_time.date(),
                'start_time': start_time.time(),
                'end_time': end_time.time(),
                'status': 'active'
            }
            
            session_id = db.create_session(session_data)
            if not session_id:
                raise HTTPException(status_code=500, detail="Failed to create session")
            
            return {"message": "Session started successfully", "session_id": session_id}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/end_session/{session_id}")
async def end_session(session_id: int):
    """End an active class session."""
    try:
        with DatabaseManager() as db:
            if not db.connect():
                raise HTTPException(status_code=500, detail="Database connection failed")
            
            # Update session status
            if not db.update_session_status(session_id, 'completed'):
                raise HTTPException(status_code=500, detail="Failed to end session")
            
            return {"message": "Session ended successfully"}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/export_attendance/{session_id}")
async def export_attendance(session_id: int, format: str = "csv"):
    """Export attendance report in CSV or Excel format."""
    try:
        with DatabaseManager() as db:
            if not db.connect():
                raise HTTPException(status_code=500, detail="Database connection failed")
            
            # Get detailed attendance data
            query = """
                SELECT 
                    cs.session_date,
                    cs.start_time,
                    cs.end_time,
                    cs.course_id,
                    s.student_id,
                    s.first_name,
                    s.last_name,
                    s.email,
                    asu.checkpoints_present,
                    asu.total_checkpoints,
                    asu.attendance_score,
                    asu.final_status,
                    asu.last_seen_time,
                    asu.early_departure_time
                FROM class_sessions cs
                JOIN attendance_summary asu ON cs.session_id = asu.session_id
                JOIN students s ON asu.student_id = s.student_id
                WHERE cs.session_id = %s
            """
            
            records = db.fetch_all(query, [session_id])
            
            if not records:
                raise HTTPException(status_code=404, detail="No records found")
            
            # Convert to DataFrame
            df = pd.DataFrame(records)
            
            # Create reports directory if it doesn't exist
            reports_dir = Path("data/reports")
            reports_dir.mkdir(parents=True, exist_ok=True)
            
            # Generate filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"attendance_report_{session_id}_{timestamp}"
            
            if format.lower() == "csv":
                file_path = reports_dir / f"{filename}.csv"
                df.to_csv(file_path, index=False)
                mime_type = "text/csv"
            else:
                file_path = reports_dir / f"{filename}.xlsx"
                df.to_excel(file_path, index=False)
                mime_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            
            return {
                "message": "Report generated successfully",
                "file_path": str(file_path),
                "mime_type": mime_type
            }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)
