"""
Creates a simple default logo using PIL
"""
from PIL import Image, ImageDraw, ImageFont
import os

def create_default_logo():
    # Create a new image with a white background
    img_size = (200, 200)
    img = Image.new('RGB', img_size, 'white')
    draw = ImageDraw.Draw(img)
    
    # Draw a simple circle
    margin = 20
    circle_bbox = (margin, margin, img_size[0]-margin, img_size[1]-margin)
    draw.ellipse(circle_bbox, fill='orange')
    
    # Draw text
    text = "SA"
    draw.text((img_size[0]//2, img_size[1]//2), text, fill='white', 
              font=None, anchor="mm")
    
    # Save the image
    assets_dir = os.path.join(os.path.dirname(__file__))
    logo_path = os.path.join(assets_dir, "logo.png")
    img.save(logo_path)
    
if __name__ == "__main__":
    create_default_logo()
