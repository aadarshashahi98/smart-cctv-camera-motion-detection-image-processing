# Import required libraries for video processing and file operations
import cv2  # OpenCV library for video handling
import os  # Operating system interface for file/directory operations
import datetime  # For timestamp generation

# Class responsible for video recording and file management
class VideoSaver:
    # Initialize video writer configuration and recording state
    def __init__(self):
        # Define video codec (XVID for AVI format compatibility)
        self.fourcc = cv2.VideoWriter_fourcc(*'XVID')
        # VideoWriter instance placeholder
        self.out = None
        # Track recording start time for filename generation
        self.recording_start_time = None
        # State flag to track active recording
        self.is_recording = False

    # Start new video recording with proper file naming and configuration
    def start_recording(self, frame_size, cam_id=None, mode='live'):
        try:
            # Create video storage directory if it doesn't exist
            os.makedirs("videos", exist_ok=True)
            # Capture current time for unique filename generation
            self.recording_start_time = datetime.datetime.now()
            # Format timestamp for filename (YYYYMMDD_HHMMSS)
            timestamp = self.recording_start_time.strftime("%Y%m%d_%H%M%S")
            
            # Generate filename based on recording mode
            if mode == 'imported':
                # For imported/processed video recordings
                filename = f"imported_incident_{timestamp}.avi"
            else:
                # For live camera recordings with camera ID
                filename = f"cam_{cam_id}_incident_{timestamp}.avi"

            # Validate frame dimensions to prevent writer initialization errors
            if frame_size[0] <= 0 or frame_size[1] <= 0:
                # Fallback to default resolution if invalid
                frame_size = (640, 480)

            # Initialize VideoWriter with validated parameters
            self.out = cv2.VideoWriter(
                os.path.join("videos", filename),  # Full output path
                self.fourcc,                       # Selected codec
                20.0,                             # Frames per second
                frame_size                        # Video resolution
            )
            # Update recording state flag
            self.is_recording = True

        except Exception as e:
            # Handle initialization errors gracefully
            print(f"Error starting recording: {str(e)}")
            # Ensure clean state on failure
            self.out = None
            self.is_recording = False

    # Add frame to current recording with proper color conversion
    def add_frame(self, frame):
        try:
            # Check for valid writer instance and recording state
            if self.out and self.is_recording and frame is not None:
                # Convert from RGB (common processing format) to BGR (OpenCV default)
                frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
                # Write processed frame to video file
                self.out.write(frame)
        except Exception as e:
            # Handle frame writing errors
            print(f"Error writing frame: {str(e)}")
            # Stop recording on failure to prevent corrupted files
            self.stop_recording()

    # Safely stop recording and release resources
    def stop_recording(self):
        try:
            # Check if there's an active recording to stop
            if self.out and self.is_recording:
                # Release file handle and system resources
                self.out.release()
        except Exception as e:
            # Handle potential errors during release
            print(f"Error stopping recording: {str(e)}")
        finally:
            # Ensure clean state regardless of exceptions
            self.out = None
            self.is_recording = False