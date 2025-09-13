"""
Navigation bar component for the Smart Classroom Attendance System.
"""
import streamlit as st
from streamlit_option_menu import option_menu
from pathlib import Path
import base64
from PIL import Image
import io

class NavigationBar:
    def __init__(self):
        # Initialize session state for theme if not exists
        if 'theme' not in st.session_state:
            st.session_state.theme = 'light'

    def load_image(self, image_path):
        """Load and encode image to base64"""
        # Use default logo from assets
        default_logo = str(Path(__file__).parent.parent / "assets" / "logo.png")
        img = Image.open(default_logo)
        buf = io.BytesIO()
        img.save(buf, format='PNG')
        return base64.b64encode(buf.getvalue()).decode()

    def get_theme_icon(self):
        """Return appropriate theme icon based on current theme"""
        return "☀️" if st.session_state.theme == 'dark' else "🌙"

    def toggle_theme(self):
        """Toggle between light and dark theme"""
        st.session_state.theme = 'light' if st.session_state.theme == 'dark' else 'dark'

    def render(self, teacher_name="John Doe", teacher_avatar=None):
        """Render the navigation bar"""
        # Custom CSS for navigation
        st.markdown("""
        <style>
            .navbar {
                display: flex;
                justify-content: space-between;
                align-items: center;
                padding: 1rem;
                background-color: var(--background-color);
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }
            .logo-section {
                display: flex;
                align-items: center;
            }
            .logo-text {
                font-size: 1.5rem;
                font-weight: bold;
                margin-left: 1rem;
                color: var(--text-color);
            }
            .profile-section {
                display: flex;
                align-items: center;
                gap: 1rem;
            }
            .theme-toggle {
                cursor: pointer;
                padding: 0.5rem;
                border-radius: 50%;
                transition: background-color 0.3s;
            }
            .theme-toggle:hover {
                background-color: rgba(0,0,0,0.1);
            }
            /* Responsive adjustments */
            @media (max-width: 768px) {
                .logo-text {
                    font-size: 1.2rem;
                }
            }
        </style>
        """, unsafe_allow_html=True)

        # Create three columns for layout
        logo_col, menu_col, profile_col = st.columns([1, 2, 1])

        with logo_col:
            # Logo and System Name
            st.markdown("""
            <div class="logo-section">
                <img src="data:image/png;base64,{}" style="width: 40px; height: 40px;">
                <span class="logo-text">Smart Attendance</span>
            </div>
            """.format(self.load_image("")), unsafe_allow_html=True)

        with menu_col:
            # Navigation Menu
            selected = option_menu(
                menu_title=None,
                options=["Dashboard", "Registration", "Sessions", "Reports", "Settings"],
                icons=["house", "person-plus", "calendar3", "file-text", "gear"],
                orientation="horizontal",
                styles={
                    "container": {"padding": "0!important", "background-color": "transparent"},
                    "icon": {"color": "orange", "font-size": "14px"},
                    "nav-link": {
                        "font-size": "14px",
                        "text-align": "center",
                        "margin": "0px",
                        "--hover-color": "#eee",
                    },
                    "nav-link-selected": {"background-color": "#ff9f00"},
                }
            )

        with profile_col:
            # Profile Section
            col1, col2, col3 = st.columns([1, 2, 1])
            
            with col1:
                # Theme Toggle
                if st.button(self.get_theme_icon(), key="theme_toggle"):
                    self.toggle_theme()

            with col2:
                # Teacher Name
                st.markdown(f"<div style='text-align: right'>{teacher_name}</div>", 
                          unsafe_allow_html=True)

            with col3:
                # Profile Menu
                if st.button("👤"):
                    st.markdown("""
                    <div style="position: absolute; right: 0; background: white; 
                             border: 1px solid #ddd; border-radius: 4px; padding: 8px;
                             z-index: 1000;">
                        <p>Profile</p>
                        <p>Settings</p>
                        <p>Logout</p>
                    </div>
                    """, unsafe_allow_html=True)

        return selected
