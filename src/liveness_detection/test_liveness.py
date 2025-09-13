"""
Test script for liveness detection.
"""

import cv2
from detector import LivenessDetector

def main():
    # Initialize the liveness detector
    liveness_detector = LivenessDetector()
    
    # Start video capture
    cap = cv2.VideoCapture(0)
    
    print("\nLiveness Detection Test")
    print("======================")
    print("Instructions:")
    print("1. Blink naturally 2 times")
    print("2. Move your head slightly left or right")
    print("3. Press 'q' to quit\n")
    
    while True:
        # Read frame
        ret, frame = cap.read()
        if not ret:
            break
            
        # Check liveness
        is_live, debug_frame, message = liveness_detector.check_liveness(frame)
        
        # Display the frame
        cv2.imshow("Liveness Detection Test", debug_frame)
        
        # Break on 'q' press
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
            
        # If liveness confirmed, wait a bit and break
        if is_live:
            print("\nLiveness confirmed! Press any key to exit...")
            cv2.waitKey(2000)
            break
    
    # Clean up
    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
