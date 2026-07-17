# Import OpenCV library for computer vision tasks
import cv2

# Define a class to detect motion in video frames
class MotionDetector:
    # Initialize the motion detector with background model and morphological kernel
    def __init__(self):
        # Create initial background model when object is instantiated
        self.reset_background_model()
        # Define elliptical kernel for morphological operations (noise reduction)
        self.kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    
    # Method to reset/initialize background subtraction model
    def reset_background_model(self):
        # Create MOG2 background subtractor with 500-frame history and shadow detection
        self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(
            history=500,               # Number of frames affecting background model
            varThreshold=16,           # Threshold for variance in pixel intensity
            detectShadows=True         # Enable shadow detection to ignore dark areas
        )

    # Main method to process frames and detect motion
    def detect(self, frame):
        try:
            # Validate input frame integrity
            if frame is None or frame.size == 0:
                return []  # Return empty list if frame is invalid
            
            # Convert frame to grayscale for efficient processing
            gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
            # Apply background subtraction to get foreground mask
            fg_mask = self.bg_subtractor.apply(gray)
            
            # Apply binary threshold to create clear motion regions
            _, thresh = cv2.threshold(fg_mask, 25, 255, cv2.THRESH_BINARY)
            # Perform morphological opening to remove small noise
            thresh = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, self.kernel)
            # Dilate to merge nearby detected regions and enhance contours
            thresh = cv2.dilate(thresh, self.kernel, iterations=2)
            
            # Find external contours in the processed binary image
            contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            # Return list of detected motion contours
            return contours
        except Exception as e:
            # Handle any processing errors gracefully
            print(f"Motion detection error: {e}")
            return []  # Return empty list on failure