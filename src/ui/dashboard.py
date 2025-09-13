"""
Main dashboard for the Smart Classroom Attendance System.
"""
import streamlit as st
from pathlib import Path
import sys

# Add project root to Python path
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

from src.ui.components.navigation import NavigationBar
from src.ui.components.camera_feed import CameraFeed
from src.ui.components.student_registration import StudentRegistration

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
                st.markdown("**Course:** Computer Science 101")
                st.markdown("**Time:** 09:00 AM - 10:30 AM")
                st.markdown("**Students Present:** 0")
                st.markdown("**Total Students:** 30")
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
            # In a real implementation, these would come from the database
            sessions = {
                1: "CS101 - Introduction to Programming (Morning)",
                2: "CS102 - Data Structures (Afternoon)"
            }
            selected_session = st.selectbox(
                "Select Session",
                options=list(sessions.keys()),
                format_func=lambda x: sessions[x]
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
