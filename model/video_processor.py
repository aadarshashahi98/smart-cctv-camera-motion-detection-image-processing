# Import OpenCV library for video processing
import cv2
# Import OS module for file path operations
import os

# Class for handling video input from files or cameras
class VideoProcessor:
    # Initialize video capture with error checking and optimal settings
    def __init__(self, source=0):
        # Handle file path sources
        if isinstance(source, str):
            # Convert relative path to absolute path
            source = os.path.abspath(source)
            # Verify file exists before attempting to open
            if not os.path.exists(source):
                raise FileNotFoundError(f"File not found: {source}")
                
        # Select appropriate backend - DSHOW for cameras on Windows
        backend = cv2.CAP_DSHOW if isinstance(source, int) else cv2.CAP_ANY
        # Initialize video capture with selected backend
        self.cap = cv2.VideoCapture(source, backend)
        
        # Verify successful capture initialization
        if not self.cap.isOpened():
            # Provide detailed error message if opening fails
            raise ValueError(f"Could not open video source: {source}\n"
                            f"Error: {cv2.utils.retrieveError()[-1]}")

        # Configure camera properties for optimal performance
        self._set_optimal_properties()
    
    # Internal method to set resolution and framerate
    def _set_optimal_properties(self):
        try:
            # Try common resolutions from lowest to highest
            for res in [(640, 480), (1280, 720), (1920, 1080)]:
                # Attempt to set width and height
                if self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, res[0]) and \
                   self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, res[1]):
                    break  # Stop at first successful resolution
            # Maintain native FPS if possible
            self.cap.set(cv2.CAP_PROP_FPS, self.cap.get(cv2.CAP_PROP_FPS))
        except Exception as e:
            # Non-fatal error if property setting fails
            print(f"Warning: Couldn't set properties: {str(e)}")

    # Capture and preprocess video frames
    def get_frame(self):
        # Read next frame from capture device
        ret, frame = self.cap.read()
        # Validate frame integrity
        if not ret or frame is None or frame.size == 0:
            return None
        try:
            # Convert BGR (OpenCV default) to RGB format
            return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        except:
            # Return None on conversion errors
            return None

    # Clean up video resources
    def release(self):
        # Check if capture device is still open
        if self.cap.isOpened():
            # Release hardware/software resources
            self.cap.release()

    # Comprehensive cleanup method (part of larger system)
    def _cleanup(self):
        # Signal to stop processing loops
        self.running = False
        # Notify waiting threads/processes
        self.operation_event.set()
        # Release video capture if exists
        if self.video_processor:
            self.video_processor.release()
            self.video_processor = None
        # Stop all active recording sessions
        for saver in self.video_savers:
            saver.stop_recording()