# Smart Classroom Attendance System

An AI-powered attendance system that uses facial recognition and liveness detection to track student presence throughout class sessions.

## Features

- Real-time face detection using YOLOv8/RetinaFace
- High-accuracy face recognition using FaceNet/ArcFace
- Liveness detection with blink detection and head movement tracking
- Continuous Presence Verification (CPV)
- Weighted attendance scoring
- Interactive dashboard for attendance visualization
- MySQL database integration

## Project Structure

```
attendance_system/
├── src/                    # Source code
│   ├── data_collection/    # Data collection and preprocessing
│   ├── face_detection/     # Face detection implementation
│   ├── face_recognition/   # Face recognition implementation
│   ├── liveness_detection/ # Liveness detection features
│   ├── presence_verification/  # CPV implementation
│   ├── database/          # Database operations
│   ├── ui/               # Streamlit dashboard
│   └── utils/            # Utility functions
├── data/                 # Data directory
│   ├── raw/             # Raw collected data
│   └── processed/       # Processed data
├── models/              # Saved model weights
├── configs/            # Configuration files
├── tests/              # Unit tests
└── requirements.txt    # Project dependencies
```

## Setup Instructions

1. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Configure the environment variables:
   - Copy `.env.example` to `.env`
   - Update the database credentials and other settings

4. Run the application:
   ```bash
   streamlit run src/ui/main.py
   ```

## Contributing

Please read CONTRIBUTING.md for details on our code of conduct and the process for submitting pull requests.

## License

This project is licensed under the MIT License - see the LICENSE file for details.
