"""
Asset paths configuration for the UI.
"""
from pathlib import Path

# Get the assets directory path
ASSETS_DIR = Path(__file__).parent

# Define paths for various assets
LOGO_PATH = ASSETS_DIR / "logo.png"
DEFAULT_AVATAR_PATH = ASSETS_DIR / "default_avatar.png"

# Ensure the paths exist
ASSETS_DIR.mkdir(exist_ok=True)
