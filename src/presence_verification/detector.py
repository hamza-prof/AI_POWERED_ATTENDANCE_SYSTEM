"""
Continuous Presence Verification (CPV) module for tracking student presence throughout a session.
"""

import time
import random
from datetime import datetime, timedelta
from threading import Thread, Event, Lock
from typing import Dict, List, Optional
import json
from pathlib import Path

class PresenceVerifier:
    def __init__(self, 
                 fixed_interval: int = 600,  # 10 minutes in seconds
                 random_interval_range: tuple = (300, 900),  # 5-15 minutes
                 absence_threshold: int = 2):  # Number of consecutive misses
        """
        Initialize the presence verifier.
        
        Args:
            fixed_interval: Time between fixed checkpoints (seconds)
            random_interval_range: Range for random checkpoints (min, max seconds)
            absence_threshold: Number of consecutive misses before flagging
        """
        self.fixed_interval = fixed_interval
        self.random_interval_range = random_interval_range
        self.absence_threshold = absence_threshold
        
        # Tracking state
        self.presence_log = {}  # student_id -> list of verification results
        self.consecutive_absences = {}  # student_id -> count of consecutive absences
        self.early_departure_flags = set()  # set of student_ids flagged for early departure
        
        # Thread control
        self.stop_event = Event()
        self.verification_lock = Lock()
        self.checkpoint_thread = None
        
        # Create logs directory
        self.log_dir = Path("data/logs/presence_verification")
        self.log_dir.mkdir(parents=True, exist_ok=True)
    
    def start_verification(self, session_id: str):
        """
        Start the verification process for a session.
        
        Args:
            session_id: ID of the current session
        """
        self.session_id = session_id
        self.session_start_time = datetime.now()
        self.checkpoint_thread = Thread(target=self._checkpoint_scheduler)
        self.checkpoint_thread.start()
        print(f"\nStarted presence verification for session {session_id}")
    
    def stop_verification(self):
        """Stop the verification process."""
        if self.checkpoint_thread and self.checkpoint_thread.is_alive():
            self.stop_event.set()
            self.checkpoint_thread.join()
            self._save_session_log()
            print("\nStopped presence verification")
    
    def _checkpoint_scheduler(self):
        """Thread that schedules and triggers checkpoints."""
        last_fixed_check = time.time()
        last_random_check = time.time()
        next_random_check = last_random_check + self._get_random_interval()
        
        while not self.stop_event.is_set():
            current_time = time.time()
            
            # Check fixed interval
            if current_time - last_fixed_check >= self.fixed_interval:
                self._trigger_checkpoint("fixed")
                last_fixed_check = current_time
            
            # Check random interval
            if current_time >= next_random_check:
                self._trigger_checkpoint("random")
                last_random_check = current_time
                next_random_check = current_time + self._get_random_interval()
            
            # Sleep briefly to prevent busy waiting
            time.sleep(1)
    
    def _get_random_interval(self) -> float:
        """Get a random interval within the specified range."""
        return random.uniform(*self.random_interval_range)
    
    def _trigger_checkpoint(self, checkpoint_type: str):
        """
        Trigger a presence verification checkpoint.
        
        Args:
            checkpoint_type: Type of checkpoint ('fixed' or 'random')
        """
        timestamp = datetime.now()
        print(f"\nTriggering {checkpoint_type} checkpoint at {timestamp.strftime('%H:%M:%S')}")
        self.current_checkpoint = {
            'type': checkpoint_type,
            'timestamp': timestamp,
            'verified_students': set()
        }
    
    def verify_presence(self, student_id: str, is_present: bool, confidence: float):
        """
        Record a student's presence verification result.
        
        Args:
            student_id: ID of the student
            is_present: Whether the student was detected
            confidence: Confidence score of the detection/recognition
        """
        with self.verification_lock:
            if not hasattr(self, 'current_checkpoint'):
                return  # No active checkpoint
            
            # Initialize tracking for new students
            if student_id not in self.presence_log:
                self.presence_log[student_id] = []
                self.consecutive_absences[student_id] = 0
            
            # Record verification
            if is_present:
                self.current_checkpoint['verified_students'].add(student_id)
                self.consecutive_absences[student_id] = 0
                
                # Log the presence
                self.presence_log[student_id].append({
                    'timestamp': self.current_checkpoint['timestamp'],
                    'checkpoint_type': self.current_checkpoint['type'],
                    'present': True,
                    'confidence': confidence
                })
            
            # Check for absence after a reasonable delay
            if (time.time() - self.current_checkpoint['timestamp'].timestamp() > 30 and 
                student_id not in self.current_checkpoint['verified_students']):
                
                self.consecutive_absences[student_id] += 1
                
                # Log the absence
                self.presence_log[student_id].append({
                    'timestamp': self.current_checkpoint['timestamp'],
                    'checkpoint_type': self.current_checkpoint['type'],
                    'present': False,
                    'confidence': 0.0
                })
                
                # Check for early departure
                if (self.consecutive_absences[student_id] >= self.absence_threshold and 
                    student_id not in self.early_departure_flags):
                    self.early_departure_flags.add(student_id)
                    departure_time = self.current_checkpoint['timestamp']
                    print(f"\nAlert: Student {student_id} flagged for early departure at {departure_time.strftime('%H:%M:%S')}")
    
    def get_presence_status(self, student_id: str) -> dict:
        """
        Get the current presence status for a student.
        
        Args:
            student_id: ID of the student
            
        Returns:
            Dict containing presence status information
        """
        with self.verification_lock:
            if student_id not in self.presence_log:
                return {'error': 'Student not found'}
            
            return {
                'student_id': student_id,
                'total_checkpoints': len(self.presence_log[student_id]),
                'present_count': sum(1 for log in self.presence_log[student_id] if log['present']),
                'consecutive_absences': self.consecutive_absences[student_id],
                'early_departure': student_id in self.early_departure_flags,
                'last_seen': max((log['timestamp'] for log in self.presence_log[student_id] 
                                if log['present']), default=None)
            }
    
    def _save_session_log(self):
        """Save the session log to a file."""
        log_data = {
            'session_id': self.session_id,
            'start_time': self.session_start_time.isoformat(),
            'end_time': datetime.now().isoformat(),
            'presence_log': {
                student_id: [
                    {**log, 'timestamp': log['timestamp'].isoformat()}
                    for log in logs
                ]
                for student_id, logs in self.presence_log.items()
            },
            'early_departures': list(self.early_departure_flags)
        }
        
        # Save to file
        log_file = self.log_dir / f"session_{self.session_id}_{self.session_start_time.strftime('%Y%m%d_%H%M%S')}.json"
        with open(log_file, 'w') as f:
            json.dump(log_data, f, indent=2)
        print(f"\nSession log saved to {log_file}")
