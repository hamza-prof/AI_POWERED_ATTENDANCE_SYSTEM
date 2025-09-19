"""
Main dashboard for the Smart Classroom Attendance System.
"""
import streamlit as st
from pathlib import Path
import sys
from datetime import datetime, timedelta
import cv2

# Add project root to Python path BEFORE importing from src
project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.append(str(project_root))

from src.face_recognition.recognizer import FaceRecognizer
from src.utils.face_alignment import FaceAligner
from src.database.db_manager import DatabaseManager

from src.ui.components.navigation import NavigationBar
from src.ui.components.camera_feed import CameraFeed
from src.ui.components.student_registration import StudentRegistration
from src.data_collection.student_collector import StudentDataCollector

def setup_page_config():
    """Configure the Streamlit page settings"""
    st.set_page_config(
        page_title="Smart Classroom Attendance",
        page_icon="📚",
        layout="wide",
        initial_sidebar_state="collapsed"
    )

def apply_custom_theme():
    """Apply custom theme based on the current theme setting"""
    # Custom CSS for light/dark theme
    light_theme = """
        :root {
            --background-color: #ffffff;
            --text-color: #333333;
            --primary-color: #ff9f00;
            --secondary-color: #f0f2f6;
        }
    """
    
    dark_theme = """
        :root {
            --background-color: #1e1e1e;
            --text-color: #ffffff;
            --primary-color: #ff9f00;
            --secondary-color: #2d2d2d;
        }
    """
    
    theme = dark_theme if st.session_state.get('theme') == 'dark' else light_theme
    
    st.markdown(f"""
        <style>
            {theme}
            body {{
                background-color: var(--background-color);
                color: var(--text-color);
            }}
            .stButton>button {{
                background-color: var(--primary-color);
                color: white;
            }}
            .stTextInput>div>div>input {{
                background-color: var(--secondary-color);
                color: var(--text-color);
            }}
        </style>
    """, unsafe_allow_html=True)

def main():
    """Main function to run the dashboard"""
    setup_page_config()
    apply_custom_theme()
    
    # Initialize navigation
    nav = NavigationBar()
    
    # Render navigation and get selected menu item
    selected = nav.render(
        teacher_name="Dr. Smith",
        teacher_avatar=None  # Add path to avatar image if available
    )
    
    # Handle navigation selection
    if selected == "Dashboard":
        # Initialize camera feed
        camera_feed = CameraFeed()
        
        # Create dashboard layout
        st.markdown("""
        <style>
        .main-grid {
            display: grid;
            grid-template-columns: 70% 30%;
            gap: 20px;
            padding: 20px;
        }
        .camera-section {
            background: var(--secondary-color);
            border-radius: 10px;
            padding: 20px;
        }
        .info-section {
            background: var(--secondary-color);
            border-radius: 10px;
            padding: 20px;
        }
        </style>
        """, unsafe_allow_html=True)
        
        # Main dashboard content
        col1, col2 = st.columns([7, 3])
        
        with col1:
            # Camera feed section
            with st.container():
                st.markdown('<div class="camera-section">', unsafe_allow_html=True)
                camera_feed.render()
                st.markdown('</div>', unsafe_allow_html=True)
        
        with col2:
            # Information section
            with st.container():
                st.markdown('<div class="info-section">', unsafe_allow_html=True)
                st.markdown("### Session Information")

                # Fetch sessions from DB for selection
                sessions_map = {}
                with DatabaseManager() as db:
                    if db.connect():
                        query = (
                            "SELECT session_id, course_id, session_date, start_time, end_time "
                            "FROM class_sessions ORDER BY session_date DESC, start_time DESC LIMIT 50"
                        )
                        try:
                            if hasattr(db, 'fetch_all'):
                                rows = db.fetch_all(query)
                            else:
                                db.cursor.execute(query)
                                rows = db.cursor.fetchall()
                        except Exception:
                            rows = []
                        for row in rows:
                            if isinstance(row, dict):
                                sid = row['session_id']
                                label = f"{row['course_id']} - {row['session_date']} {row['start_time']}–{row['end_time']}"
                            else:
                                sid = row[0]
                                label = f"{row[1]} - {row[2]} {row[3]}–{row[4]}"
                            sessions_map[sid] = label

                # Keep selection in session_state
                if 'dashboard_selected_session' not in st.session_state:
                    st.session_state.dashboard_selected_session = next(iter(sessions_map.keys()), None)

                if sessions_map:
                    selected_session = st.selectbox(
                        "Select Session",
                        options=list(sessions_map.keys()),
                        index=list(sessions_map.keys()).index(st.session_state.dashboard_selected_session) if st.session_state.dashboard_selected_session in sessions_map else 0,
                        format_func=lambda x: sessions_map.get(x, str(x))
                    )
                    st.session_state.dashboard_selected_session = selected_session
                else:
                    selected_session = None
                    st.info("No sessions found. You can create one from the Sessions page or via the API.")

                # Show selected session details and simple stats
                if selected_session:
                    details = None
                    present_count = 0
                    total_students = 0
                    with DatabaseManager() as db:
                        if db.connect():
                            try:
                                # Session details
                                q = "SELECT course_id, session_date, start_time, end_time FROM class_sessions WHERE session_id = %s"
                                if hasattr(db, 'fetch_one'):
                                    details = db.fetch_one(q, [selected_session])
                                else:
                                    db.cursor.execute(q, [selected_session])
                                    details = db.cursor.fetchone()

                                # Present count
                                q2 = (
                                    "SELECT COUNT(DISTINCT student_id) AS cnt FROM attendance_records "
                                    "WHERE session_id = %s AND attendance_status = 'present'"
                                )
                                if hasattr(db, 'fetch_one'):
                                    pc = db.fetch_one(q2, [selected_session])
                                else:
                                    db.cursor.execute(q2, [selected_session])
                                    pc = db.cursor.fetchone()
                                present_count = pc['cnt'] if isinstance(pc, dict) else (pc[0] if pc else 0)

                                # Total enrolled (optional; fallback to present count)
                                q3 = (
                                    "SELECT COUNT(*) FROM student_courses sc "
                                    "JOIN class_sessions cs ON cs.course_id = sc.course_id "
                                    "WHERE cs.session_id = %s"
                                )
                                if hasattr(db, 'fetch_one'):
                                    tc = db.fetch_one(q3, [selected_session])
                                else:
                                    db.cursor.execute(q3, [selected_session])
                                    tc = db.cursor.fetchone()
                                total_students = tc[list(tc.keys())[0]] if isinstance(tc, dict) and tc else (tc[0] if tc else present_count)
                            except Exception:
                                pass

                    if details:
                        course_id = details['course_id'] if isinstance(details, dict) else details[0]
                        session_date = details['session_date'] if isinstance(details, dict) else details[1]
                        start_time = details['start_time'] if isinstance(details, dict) else details[2]
                        end_time = details['end_time'] if isinstance(details, dict) else details[3]
                        st.markdown(f"**Course:** {course_id}")
                        st.markdown(f"**Date:** {session_date}")
                        st.markdown(f"**Time:** {start_time} - {end_time}")
                        st.markdown(f"**Students Present:** {present_count}")
                        st.markdown(f"**Total Students:** {total_students}")
                    else:
                        st.markdown("Session details unavailable.")
                else:
                    st.markdown("**Course:** -")
                    st.markdown("**Time:** -")
                    st.markdown("**Students Present:** 0")
                    st.markdown("**Total Students:** 0")

                st.markdown("---")
                if st.button("Mark Attendance From Images"):
                    try:
                        st.info("Scanning saved images and marking attendance...")

                        # Ensure embeddings are up-to-date before matching
                        try:
                            collector = StudentDataCollector()
                            if collector.update_embeddings_database():
                                st.caption("Embeddings updated.")
                            else:
                                st.warning("Could not update embeddings. Proceeding with existing database.")
                        except Exception:
                            st.warning("Embeddings update step skipped due to an error.")

                        # Use selected session if available, else create today's session
                        session_id = st.session_state.get('dashboard_selected_session')
                        if not session_id:
                            today = datetime.now()
                            with DatabaseManager() as db:
                                if not db.connect():
                                    st.error("Database connection failed")
                                else:
                                    # Pick an available course from DB
                                    try:
                                        get_course_q = "SELECT course_id FROM courses ORDER BY created_at DESC LIMIT 1"
                                        if hasattr(db, 'fetch_one'):
                                            course_row = db.fetch_one(get_course_q)
                                        else:
                                            db.cursor.execute(get_course_q)
                                            course_row = db.cursor.fetchone()
                                        if not course_row:
                                            st.error("No courses found. Please create a course first.")
                                            st.stop()
                                        course_id = course_row['course_id'] if isinstance(course_row, dict) else course_row[0]
                                    except Exception:
                                        st.error("Could not fetch courses. Please create a course first.")
                                        st.stop()

                                    session_data = {
                                        'course_id': course_id,
                                        'session_date': today.date(),
                                        'start_time': (today - timedelta(minutes=5)).time(),
                                        'end_time': (today + timedelta(minutes=55)).time(),
                                        'status': 'ongoing'
                                    }
                                    session_id = db.create_session(session_data)
                                    if not session_id:
                                        st.error("Failed to create session for today")

                        if not session_id:
                            st.stop()

                        # Initialize recognizer and aligner
                        recognizer = FaceRecognizer(confidence_threshold=0.7)
                        aligner = FaceAligner()

                        raw_dir = Path("data/raw/student_images")
                        debug_msgs = []
                        debug_msgs.append(f"Using session_id={session_id} for batch attendance")
                        student_dirs = [d for d in raw_dir.iterdir() if d.is_dir()]
                        if not student_dirs:
                            st.warning("No student folders found in data/raw/student_images. Register a student first.")

                        total = 0
                        marked = 0
                        marked_ids = []
                        skipped_ids = []
                        for student_dir in student_dirs:
                            total += 1
                            images = sorted(list(student_dir.glob("*.jpg")))
                            debug_msgs.append(f"Folder={student_dir.name}, images_found={len(images)}")
                            if not images:
                                continue
                            img_path = images[0]
                            img = cv2.imread(str(img_path))
                            debug_msgs.append(f"Reading image: {img_path}")
                            if img is None:
                                debug_msgs.append(f"Could not read image: {img_path}")
                                continue
                            aligned = aligner.align_face(img)
                            if aligned is None:
                                debug_msgs.append(f"No face aligned for: {img_path}")
                                continue
                            matched_id, confidence = recognizer.find_match(aligned)
                            debug_msgs.append(f"Match result: matched_id={matched_id}, confidence={confidence:.3f}")
                            if matched_id:
                                # Record attendance (skip duplicates)
                                with DatabaseManager() as db:
                                    if db.connect():
                                        try:
                                            check_q = "SELECT COUNT(*) AS cnt FROM attendance_records WHERE session_id = %s AND student_id = %s"
                                            if hasattr(db, 'fetch_one'):
                                                row = db.fetch_one(check_q, [session_id, matched_id])
                                            else:
                                                db.cursor.execute(check_q, [session_id, matched_id])
                                                row = db.cursor.fetchone()
                                            already = (row['cnt'] if isinstance(row, dict) else row[0]) if row else 0
                                            if already:
                                                skipped_ids.append(matched_id)
                                                debug_msgs.append(f"Skipping {matched_id}: already present for session {session_id}")
                                            else:
                                                attendance_data = {
                                                    'session_id': session_id,
                                                    'student_id': matched_id,
                                                    'timestamp': datetime.now(),
                                                    'confidence': confidence,
                                                    'method': 'face'
                                                }
                                                debug_msgs.append(f"Inserting attendance for {matched_id} (conf={confidence:.3f})")
                                                if db.record_attendance(attendance_data):
                                                    marked += 1
                                                    marked_ids.append(matched_id)
                                                else:
                                                    st.warning(f"Insert failed for {matched_id}. Check DB constraints.")
                                                    debug_msgs.append(f"Insert failed for {matched_id}")
                                        except Exception:
                                            pass

                        # Always show a summary, even if zero
                        st.success(f"Marked present: {marked} out of {total} students")
                        if total == 0:
                            st.info("No images to process. Make sure student folders contain .jpg images.")
                        elif marked == 0 and not skipped_ids:
                            st.info("No matches confident enough to mark as present. Try better lighting or more photos.")
                        if marked_ids:
                            st.write({"marked": sorted(set(marked_ids))})
                        if skipped_ids:
                            st.info(f"Skipped (already present): {len(set(skipped_ids))}")

                        # Live verification: show records just written for this session
                        with DatabaseManager() as db:
                            if db.connect():
                                try:
                                    q = (
                                        "SELECT student_id, checkpoint_time, verification_method, confidence_score "
                                        "FROM attendance_records WHERE session_id = %s "
                                        "ORDER BY checkpoint_time DESC LIMIT 50"
                                    )
                                    if hasattr(db, 'fetch_all'):
                                        rows = db.fetch_all(q, [session_id])
                                    else:
                                        db.cursor.execute(q, [session_id])
                                        rows = db.cursor.fetchall()
                                    if rows:
                                        st.caption("Recent attendance for selected session")
                                        import pandas as pd
                                        df = pd.DataFrame(rows)
                                        st.dataframe(df, use_container_width=True)
                                    else:
                                        st.warning("No attendance rows returned for this session yet.")
                                except Exception:
                                    pass

                        # Refresh summary numbers for the selected session
                        try:
                            with DatabaseManager() as db:
                                if db.connect() and st.session_state.get('dashboard_selected_session'):
                                    sid = st.session_state['dashboard_selected_session']
                                    q2 = (
                                        "SELECT COUNT(DISTINCT student_id) AS cnt FROM attendance_records "
                                        "WHERE session_id = %s AND attendance_status = 'present'"
                                    )
                                    pc = db.fetch_one(q2, [sid]) if hasattr(db, 'fetch_one') else (db.cursor.execute(q2, [sid]) or db.cursor.fetchone())
                                    new_present = pc['cnt'] if isinstance(pc, dict) else (pc[0] if pc else 0)
                                    st.info(f"Updated Students Present: {new_present}")
                        except Exception:
                            pass

                        # Show debug log in UI
                        if debug_msgs:
                            with st.expander("Debug log"):
                                for m in debug_msgs:
                                    st.text(m)
                    except Exception as e:
                        st.error(f"Failed to mark attendance: {e}")
                st.markdown('</div>', unsafe_allow_html=True)
    
    elif selected == "Registration":
        # Student Registration Section
        registration = StudentRegistration()
        registration.render()
        
    elif selected == "Sessions":
        st.title("Class Sessions")
        
        # Session selector
        col1, col2 = st.columns([2, 1])
        with col1:
            # Fetch sessions from database
            sessions_map = {}
            with DatabaseManager() as db:
                if db.connect():
                    query = (
                        "SELECT session_id, course_id, session_date, start_time, end_time "
                        "FROM class_sessions ORDER BY session_date DESC, start_time DESC LIMIT 100"
                    )
                    try:
                        if hasattr(db, 'fetch_all'):
                            rows = db.fetch_all(query)
                        else:
                            db.cursor.execute(query)
                            rows = db.cursor.fetchall()
                    except Exception:
                        rows = []
                    for row in rows:
                        # Support both dict and tuple rows
                        if isinstance(row, dict):
                            sid = row['session_id']
                            label = f"{row['course_id']} - {row['session_date']} {row['start_time']}–{row['end_time']}"
                        else:
                            sid = row[0]
                            label = f"{row[1]} - {row[2]} {row[3]}–{row[4]}"
                        sessions_map[sid] = label
            if not sessions_map:
                st.warning("No sessions found in the database.")
                selected_session = None
            else:
                selected_session = st.selectbox(
                    "Select Session",
                        options=list(sessions_map.keys()),
                        format_func=lambda x: sessions_map.get(x, str(x))
                )
        
        with col2:
            # Filter by student
            students = {
                "ALL": "All Students",
                "ST001": "John Doe",
                "ST002": "Jane Smith"
            }
            selected_student = st.selectbox(
                "Filter by Student",
                options=list(students.keys()),
                format_func=lambda x: students[x]
            )
        
        # Session info card
        st.markdown("""
        <div style="background-color: var(--secondary-color); padding: 20px; border-radius: 10px; margin: 20px 0;">
            <h3 style="margin: 0;">Current Session Details</h3>
            <div style="display: flex; justify-content: space-between; margin-top: 10px;">
                <div>
                    <strong>Course:</strong> CS101<br>
                    <strong>Time:</strong> 09:00 AM - 11:00 AM
                </div>
                <div>
                    <strong>Present:</strong> 25/30<br>
                    <strong>Status:</strong> Active
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Timeline view
        st.markdown("### Session Timeline")
        from src.ui.components.session_timeline import SessionTimeline
        if selected_session:
            timeline = SessionTimeline()
            student_id = None if selected_student == "ALL" else selected_student
            timeline.render(selected_session, student_id)
    elif selected == "Reports":
        st.title("Reports")
        # Add reports content here
    elif selected == "Settings":
        st.title("Settings")
        # Add settings content here

if __name__ == "__main__":
    main()
