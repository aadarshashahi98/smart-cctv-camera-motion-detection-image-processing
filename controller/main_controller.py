# Import OpenCV library for computer vision tasks
import cv2
# Import threading for multi-threading capabilities
import threading
# Import OS module for operating system interactions
import os
# Import time module for time-related functions
import time
# Import glob module for file pattern matching
import glob
# Import NumPy for numerical operations
import numpy as np
# Import datetime for timestamp handling
from datetime import datetime

# Import custom video processing component
from model.video_processor import VideoProcessor
# Import custom object classification component
from model.object_classifier import ObjectClassifier
# Import custom motion detection component
from model.motion_detector import MotionDetector
# Import custom video saving component
from model.video_saver import VideoSaver
# Import custom video stitching component
from model.video_stitcher import VideoStitcher

class MainController:
    def __init__(self):
        # Initialize dictionary for authorized users (username: password)
        self.auth_users = {"admin": "admin123"}
        # Initialize video processor reference
        self.video_processor = None
        # Create motion detector instance
        self.motion_detector = MotionDetector()
        # Create object classifier instance
        self.object_classifier = ObjectClassifier()
        # Initialize list of video savers (one per camera)
        self.video_savers = [VideoSaver() for _ in range(4)]
        # Initialize recording status flags for 4 cameras
        self.recording = [False] * 4
        # Initialize system running status flag
        self.running = False
        # Track current operation mode (live/imported)
        self.current_mode = None
        # Reference for view component (MVC pattern)
        self.view = None
        # Thread lock for frame synchronization
        self.frame_lock = threading.Lock()
        # Reference to current processing thread
        self.processing_thread = None
        # Track last mode switch time for debouncing
        self.last_mode_switch = datetime.min
        # Lock for cleanup operations synchronization
        self.cleanup_lock = threading.Lock()
        # Event flag for operation control
        self.operation_event = threading.Event()

    # Method to connect view component (MVC pattern)
    def set_view(self, view):
        # Store reference to view component
        self.view = view

    # User authentication method
    def authenticate(self, username, password):
        # Check if password matches stored value for username
        return self.auth_users.get(username) == password

    # Method to retrieve recorded incidents
    def get_recorded_incidents(self, reverse=True):
        try:
            # Initialize list to store found videos
            videos = []
            # Define search patterns for incident files
            patterns = ["cam_*_incident_*.avi", "imported_incident_*.avi"]
            # Search for files matching patterns
            for pattern in patterns:
                videos.extend(glob.glob(os.path.join("videos", pattern)))
            # Return sorted list by modification time
            return sorted(videos, 
                        key=lambda x: os.path.getmtime(x), 
                        reverse=reverse)
        except Exception as e:
            # Show error message if storage access fails
            self._show_error("Storage Error", f"Could not access recordings: {str(e)}")
            # Return empty list on error
            return []

    # Method to start live video feed
    def start_live_feed(self):
        # Check if processing is already running
        if self._is_processing():
            # Stop existing processing
            self.stop()
            # Brief pause for cleanup
            time.sleep(0.5)

        # Perform system cleanup
        self._cleanup()
        # Pause before initialization
        time.sleep(0.2)
        # Set current operation mode
        self.current_mode = 'live'
        try:
            # Reset detection subsystems
            self._reset_detection_systems()
            # Initialize video processor with camera input
            self.video_processor = VideoProcessor()
            
            # Verify camera initialization
            if not self.video_processor.cap.isOpened():
                raise RuntimeError("Camera failed to initialize")
                
            # Update UI if view exists
            if self.view:
                # Set video grid to live mode
                self.view.set_video_grid_mode('live')
                # Clear existing video frames
                self.view.clear_video_frames()
                
            # Set system running flag
            self.running = True
            # Clear operation event flag
            self.operation_event.clear()
            # Create and start processing thread
            self.processing_thread = threading.Thread(
                target=self._process_live, 
                daemon=True,
                name="LiveFeedThread"
            )
            # Start the thread
            self.processing_thread.start()
            # Update status message
            self._update_status("Live feed initialized")
            return True
        except Exception as e:
            # Handle initialization errors
            self._show_error("Camera Error", f"Failed to start live feed: {str(e)}")
            # Set running state to false
            self.running = False
            return False

    # Method to import video file
    def import_video(self, path):
        # Check for existing processing
        if self._is_processing():
            self.stop()
            time.sleep(0.5)

        # Cleanup previous resources
        self._cleanup()
        time.sleep(0.2)
        # Set current mode to imported
        self.current_mode = 'imported'
        try:
            # Reset detection systems
            self._reset_detection_systems()
            # Initialize video processor with file path
            self.video_processor = VideoProcessor(path)
            
            # Verify file opened successfully
            if not self.video_processor.cap.isOpened():
                raise RuntimeError("Video file corrupted or invalid")
                
            # Update UI components
            if self.view:
                # Set video grid to imported mode
                self.view.set_video_grid_mode('imported')
                # Clear existing frames
                self.view.clear_video_frames()
                
            # Set system running state
            self.running = True
            # Clear operation event
            self.operation_event.clear()
            # Create and start import processing thread
            self.processing_thread = threading.Thread(
                target=self._process_imported, 
                daemon=True,
                name="ImportVideoThread"
            )
            # Start the thread
            self.processing_thread.start()
            # Update status with filename
            self._update_status(f"Playing: {os.path.basename(path)}")
            return True
        except Exception as e:
            # Handle import errors
            self._show_error("Import Error", 
                f"Could not open video: {str(e)}\nSupported formats: MP4, AVI, MOV")
            # Reset running state
            self.running = False
            return False

    # Method to stop all operations
    def stop(self):
        # Check if system is running
        if self.running:
            # Perform cleanup
            self._cleanup()
            # Update status message
            self._update_status("Stopped all operations")
            # Clear video frames in UI
            if self.view:
                self.view.clear_video_frames()

    # Internal method for live video processing
    def _process_live(self):
        try:
            # Store starting mode for consistency check
            mode_when_started = self.current_mode
            # Main processing loop
            while self.running and mode_when_started == self.current_mode:
                # Synchronized frame capture
                with self.frame_lock:
                    # Check camera availability
                    if not self.video_processor.cap.isOpened():
                        break
                    # Get current frame
                    frame = self.video_processor.get_frame()
                
                # Skip iteration if no frame
                if frame is None: 
                    time.sleep(0.1)
                    continue

                # Process frame for all 4 cameras
                processed = []
                for cam_id in range(4):
                    try:
                        # Create frame copy for processing
                        frame_copy = frame.copy()
                        # Apply object detection
                        processed_frame = self._process_objects(frame_copy)
                        # Apply motion detection
                        processed_frame = self._process_motion(processed_frame)
                        # Store processed frame
                        processed.append(processed_frame)
                        # Check for motion triggers
                        self._check_motion(processed_frame, cam_id)
                    except Exception as cam_error:
                        # Handle camera-specific errors
                        self._show_error(f"Camera {cam_id} Error", str(cam_error))
                        # Fallback to original frame
                        processed.append(frame.copy())

                # Update UI frames if mode unchanged
                if self.view and mode_when_started == self.current_mode:
                    for i, p_frame in enumerate(processed):
                        # Schedule UI update in main thread
                        self.view.master.after(0, lambda f=p_frame.copy(), idx=i: 
                            self.view.update_video_frame(f, idx))
                # Maintain processing rate
                time.sleep(0.03)
        except Exception as e:
            # Handle general processing errors
            self._show_error("Processing Error", str(e))
        finally:
            # Ensure cleanup executes
            self._cleanup()

    # Internal method for imported video processing
    def _process_imported(self):
        try:
            # Store starting mode for consistency
            mode_when_started = self.current_mode
            # Main processing loop
            while self.running and mode_when_started == self.current_mode:
                # Synchronized frame capture
                with self.frame_lock:
                    # Check video source status
                    if not self.video_processor.cap.isOpened():
                        break
                    # Get current frame
                    frame = self.video_processor.get_frame()

                # End processing if no frame
                if frame is None:
                    self._update_status("Finished playing video")
                    break

                # Process single frame (camera 0)
                processed_frame = self._process_frame(frame.copy(), 0)
                # Check for motion in processed frame
                self._check_motion(processed_frame, 0)

                # Update UI components
                if self.view and mode_when_started == self.current_mode:
                    # Update main camera view
                    self.view.master.after(0, lambda f=processed_frame.copy():
                        self.view.update_video_frame(f, 0))
                    # Clear other camera views
                    for i in range(1, 4):
                        self.view.master.after(0, lambda idx=i:
                            self.view.update_video_frame(None, idx))
                # Maintain playback speed
                time.sleep(0.03)
        except Exception as e:
            # Handle processing errors
            self._show_error("Processing Error", str(e))
        finally:
            # Ensure cleanup
            self._cleanup()

    # Frame processing router
    def _process_frame(self, frame, cam_id):
        try:
            # Check for empty frame
            if frame.size == 0:
                return frame

            # Alternate processing based on camera ID
            if cam_id % 2 == 0:
                return self._process_objects(frame)
            return self._process_motion(frame)
        except Exception as e:
            # Handle frame processing errors
            self._show_error("Frame Processing Error", str(e))
            return frame

    # Object detection processing
    def _process_objects(self, frame):
        try:
            # Detect and classify objects in frame
            for obj in self.object_classifier.classify(frame):
                # Unpack detection results
                label, conf, (x1,y1,x2,y2) = obj
                # Set color based on class
                color = (0,255,0) if label in self.object_classifier.classes else (0,0,255)
                # Draw bounding box
                cv2.rectangle(frame, (x1,y1), (x2,y2), color, 2)
                # Draw label with confidence
                cv2.putText(frame, f"{label} {conf:.2f}", (x1,y1-10), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        except Exception as e:
            # Handle object detection errors
            self._show_error("AI Error", f"Object detection failed: {str(e)}")
        return frame

    # Motion detection processing
    def _process_motion(self, frame):
        try:
            # Detect motion contours in frame
            for contour in self.motion_detector.detect(frame):
                # Filter small contours
                if cv2.contourArea(contour) > 500:
                    # Get contour bounding box
                    x,y,w,h = cv2.boundingRect(contour)
                    # Draw motion rectangle
                    cv2.rectangle(frame, (x,y), (x+w,y+h), (255,0,0), 2)
        except Exception as e:
            # Handle motion detection errors
            self._show_error("Motion Error", str(e))
        return frame

    # Motion-triggered recording check
    def _check_motion(self, frame, cam_id):
        try:
            # Validate camera ID based on mode
            if self.current_mode == 'imported' and cam_id != 0:
                return
            if self.current_mode == 'live' and cam_id >= 4:
                return
            # Validate frame contents
            if frame is None or frame.size == 0:
                return
            # Debounce mode switches
            if (datetime.now() - self.last_mode_switch).total_seconds() < 2:
                return

            # Detect motion contours
            contours = self.motion_detector.detect(frame)
            # Filter significant contours
            valid_contours = [c for c in contours if cv2.contourArea(c) > 500]
            
            # Start recording if motion detected
            if valid_contours and not self.recording[cam_id]:
                self._start_recording(frame, cam_id)
                
            # Add frame to ongoing recording
            if self.recording[cam_id]:
                self.video_savers[cam_id].add_frame(frame)
        except Exception as e:
            # Handle recording errors
            self._show_error("Recording Error", str(e))

    # Method to start recording
    def _start_recording(self, frame, cam_id):
        try:
            # Synchronized recording start
            with self.frame_lock:
                # Initialize video saver with frame dimensions
                self.video_savers[cam_id].start_recording(frame.shape[1::-1], cam_id)
                # Set recording flag
                self.recording[cam_id] = True
                # Update status
                self._update_status(f"Started recording Camera {cam_id+1}")
        except Exception as e:
            # Handle recording initialization errors
            self._show_error("Storage Error", f"Could not start recording: {str(e)}")

    # System cleanup method
    def _cleanup(self):
        # Synchronized cleanup
        with self.cleanup_lock:
            try:
                # Set system stopped state
                self.running = False
                # Signal operation event
                self.operation_event.set()

                # Stop processing thread
                if self.processing_thread and self.processing_thread.is_alive():
                    # Wait for thread termination
                    self.processing_thread.join(timeout=1.0)
                    # Handle unresponsive thread
                    if self.processing_thread.is_alive():
                        print("Warning: Force terminating processing thread")
                        self.processing_thread = None
                
                # Release video resources
                if self.video_processor:
                    self.video_processor.release()
                    self.video_processor = None
                
                # Stop all recordings
                for i in range(4):
                    if self.recording[i]:
                        self.video_savers[i].stop_recording()
                
                # Update mode switch timestamp
                self.last_mode_switch = datetime.now()
            except Exception as e:
                # Handle cleanup errors
                self._show_error("Shutdown Error", str(e))

    # Check if processing is active
    def _is_processing(self):
        return self.processing_thread and self.processing_thread.is_alive()

    # Reset detection subsystems
    def _reset_detection_systems(self):
        # Reset motion detection background model
        self.motion_detector.reset_background_model()
        # Reset recording flags
        self.recording = [False] * 4
        # Reinitialize video savers
        self.video_savers = [VideoSaver() for _ in range(4)]
        # Update mode switch timestamp
        self.last_mode_switch = datetime.now()

    # Update status message in UI
    def _update_status(self, message):
        if self.view:
            self.view.update_status(message)

    # Error display handler
    def _show_error(self, title, message):
        if self.view:
            # Show error in UI
            self.view.show_error(title, message)
        else:
            # Fallback console output
            print(f"{title}: {message}")

    # Logout method
    def logout(self):
        # Stop all processing
        self.stop()
        # Redirect to login
        if self.view:
            self.view.logout_redirect()