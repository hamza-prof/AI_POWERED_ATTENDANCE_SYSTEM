"""
Session Timeline component for displaying attendance checkpoints and status.
"""
import streamlit as st
from datetime import datetime, timedelta
import pandas as pd
from pathlib import Path
import sys
import json

# Add project root to Python path
project_root = Path(__file__).parent.parent.parent.parent
sys.path.append(str(project_root))

from src.database.db_manager import DatabaseManager

class SessionTimeline:
    def __init__(self):
        """Initialize the session timeline component"""
        self.checkpoint_types = {
            'entry': '🟢 Entry',
            'random': '🟡 Random',
            'exit': '🔴 Exit'
        }
        
    def get_session_records(self, session_id: int):
        """Get all attendance records for a session from DB"""
        with DatabaseManager() as db:
            if not db.connect():
                return []
            query = """
                SELECT 
                    ar.record_id,
                    ar.session_id,
                    ar.student_id,
                    ar.checkpoint_time,
                    ar.checkpoint_type,
                    ar.verification_method,
                    ar.confidence_score,
                    ar.attendance_status,
                    ar.created_at
                FROM attendance_records ar
                WHERE ar.session_id = %s
                ORDER BY ar.checkpoint_time ASC
            """
            # Use helper if available, else fall back to direct cursor
            if hasattr(db, 'fetch_all'):
                return db.fetch_all(query, [session_id])
            db.cursor.execute(query, [session_id])
            return db.cursor.fetchall()

    def get_session_window(self, session_id: int):
        """Fetch session start and end times for timeline scaling"""
        with DatabaseManager() as db:
            if not db.connect():
                return None
            query = """
                SELECT session_date, start_time, end_time
                FROM class_sessions
                WHERE session_id = %s
            """
            if hasattr(db, 'fetch_one'):
                return db.fetch_one(query, [session_id])
            db.cursor.execute(query, [session_id])
            return db.cursor.fetchone()
            
    def create_checkpoint_tooltip(self, record):
        """Create tooltip content for a checkpoint"""
        status_icon = "✅" if record['attendance_status'] == 'present' else "❌"
        
        tooltip = f"""
        **{status_icon} {record['checkpoint_type'].title()} Checkpoint**
        Time: {record['checkpoint_time'].strftime('%I:%M %p')}
        Method: {record['verification_method'].title()}
        Confidence: {record['confidence_score']:.2f}
        Status: {record['attendance_status'].title()}
        """
        return tooltip
        
    def create_timeline_style(self):
        """Create CSS styles for the timeline"""
        st.markdown("""
        <style>
        .timeline-container {
            position: relative;
            padding: 20px 0;
        }
        .timeline-line {
            position: absolute;
            top: 50%;
            left: 0;
            right: 0;
            height: 2px;
            background: #ddd;
            z-index: 1;
        }
        .timeline-point {
            position: relative;
            background: white;
            border-radius: 50%;
            width: 30px;
            height: 30px;
            line-height: 30px;
            text-align: center;
            z-index: 2;
            cursor: pointer;
            transition: transform 0.2s;
        }
        .timeline-point:hover {
            transform: scale(1.2);
        }
        .checkpoint-details {
            background: white;
            border: 1px solid #ddd;
            border-radius: 5px;
            padding: 10px;
            margin-top: 10px;
        }
        .present {
            color: #28a745;
            border: 2px solid #28a745;
        }
        .absent {
            color: #dc3545;
            border: 2px solid #dc3545;
        }
        </style>
        """, unsafe_allow_html=True)
        
    def render_checkpoint(self, record, total_duration):
        """Render a single checkpoint on the timeline"""
        session_start = record['checkpoint_time'] - timedelta(hours=2)  # Assuming 2-hour session
        time_position = (record['checkpoint_time'] - session_start) / total_duration * 100
        
        status_class = 'present' if record['attendance_status'] == 'present' else 'absent'
        status_icon = "✅" if record['attendance_status'] == 'present' else "❌"
        
        st.markdown(f"""
        <div style="position: absolute; left: {time_position}%">
            <div class="timeline-point {status_class}" 
                 title="{self.create_checkpoint_tooltip(record)}">
                {status_icon}
            </div>
            <div style="text-align: center; margin-top: 5px; font-size: 12px;">
                {record['checkpoint_time'].strftime('%I:%M %p')}
            </div>
        </div>
        """, unsafe_allow_html=True)
        
    def render(self, session_id: int, student_id: str = None):
        """Render the session timeline"""
        # Apply timeline styles
        self.create_timeline_style()
        
        # Get session records
        records = self.get_session_records(session_id)
        if not records:
            st.warning("No attendance records found for this session")
            return
            
        # Filter by student if specified
        if student_id:
            records = [r for r in records if r['student_id'] == student_id]
        
        # Calculate session duration using session window if available
        window = self.get_session_window(session_id)
        if window:
            session_date = window['session_date']
            session_start = datetime.combine(session_date, window['start_time'])
            session_end = datetime.combine(session_date, window['end_time'])
        else:
            session_start = min(r['checkpoint_time'] for r in records)
            session_end = max(r['checkpoint_time'] for r in records)
        total_duration = max(session_end - session_start, timedelta(minutes=1))
        
        # Create timeline container
        st.markdown("""
        <div class="timeline-container">
            <div class="timeline-line"></div>
        """, unsafe_allow_html=True)
        
        # Render checkpoints
        for record in records:
            self.render_checkpoint(record, total_duration)
            
        st.markdown("</div>", unsafe_allow_html=True)
        
        # Show detailed logs in an expander
        with st.expander("📋 Detailed Attendance Logs"):
            # Convert records to DataFrame for display
            df = pd.DataFrame(records)
            if not df.empty:
                df['checkpoint_time'] = pd.to_datetime(df['checkpoint_time']).dt.strftime('%I:%M:%S %p')
                df['created_at'] = pd.to_datetime(df['created_at']).dt.strftime('%Y-%m-%d %I:%M:%S %p')
            st.dataframe(df[[
                'student_id', 'checkpoint_time', 'checkpoint_type',
                'verification_method', 'confidence_score', 'attendance_status'
            ]], use_container_width=True)
