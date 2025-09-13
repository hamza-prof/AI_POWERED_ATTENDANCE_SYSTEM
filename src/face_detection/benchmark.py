"""
Benchmark script for face detection module.
"""

import sys
from pathlib import Path
import json
from datetime import datetime

# Add project root to Python path
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

from src.face_detection.detector import FaceDetector

def run_benchmark(duration: int = 30, save_results: bool = True, warmup_seconds: int = 5):
    """
    Run face detection benchmark and save results.
    
    Args:
        duration: Duration of benchmark in seconds
        save_results: Whether to save results to file
        warmup_seconds: Number of seconds to warm up GPU before measuring
    """
    print(f"\nStarting face detection benchmark...")
    print(f"Warmup: {warmup_seconds} seconds")
    print(f"Benchmark duration: {duration} seconds")
    print("Press ESC to stop early")
    
    # Initialize detector
    detector = FaceDetector(confidence_threshold=0.5)
    
    try:
        # Run benchmark
        results = detector.benchmark(duration=duration)
        
        # Print results
        print("\nBenchmark Results:")
        print("-" * 50)
        print(f"Average FPS: {results['average_fps']:.2f}")
        print(f"Average Latency: {results['average_latency_ms']:.2f}ms")
        print(f"Min Latency: {results['min_latency_ms']:.2f}ms")
        print(f"Max Latency: {results['max_latency_ms']:.2f}ms")
        print(f"Total Frames Processed: {results['total_frames']}")
        print(f"Total Faces Detected: {results['total_faces_detected']}")
        print(f"Average Faces per Frame: {results['average_faces_per_frame']:.2f}")
        
        if save_results:
            # Create results directory if it doesn't exist
            results_dir = project_root / "data" / "benchmarks"
            results_dir.mkdir(parents=True, exist_ok=True)
            
            # Save results to file
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            results_file = results_dir / f"face_detection_benchmark_{timestamp}.json"
            
            with open(results_file, 'w') as f:
                json.dump(results, f, indent=4)
            
            print(f"\nResults saved to: {results_file}")
    
    except KeyboardInterrupt:
        print("\nBenchmark interrupted by user")
    except Exception as e:
        print(f"\nError during benchmark: {e}")

if __name__ == "__main__":
    run_benchmark(duration=30)
