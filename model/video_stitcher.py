# Import OpenCV library for video processing and computer vision operations
import cv2
# Import NumPy for numerical operations and array handling
import numpy as np
# Import OS module for file system operations and path handling
import os
# Import logging module for error tracking and diagnostics
import logging

# Class definition for video stitching operations
class VideoStitcher:
    # Constructor method initializes core properties and validates inputs
    def __init__(self, video_paths, output_path, frame_rate=30):
        # Store list of input video file paths
        self.video_paths = video_paths
        # Store output file path for final stitched video
        self.output_path = output_path
        # Set frame rate for output video (default 30 FPS)
        self.frame_rate = frame_rate
        # Initialize empty list to store video capture objects
        self.caps = []
        # Placeholder for video writer object
        self.writer = None
        # Target height for unified video frames (determined from first video)
        self.target_height = 0
        # List to store calculated widths for aspect ratio preservation
        self.scaled_widths = []
        # Initialize logger instance for error tracking
        self.logger = logging.getLogger("VideoStitcher")
        
        # Validate input video paths exist
        if not video_paths:
            raise ValueError("No video paths provided")
        # Check all video files exist before processing
        if not all(os.path.isfile(p) for p in video_paths):
            raise FileNotFoundError("One or more video files missing")

    # Method to initialize video resources and calculate dimensions
    def load_videos(self):
        """Load and validate input videos, prepare output writer"""
        try:
            # Create VideoCapture objects for all input paths
            self.caps = [cv2.VideoCapture(p) for p in self.video_paths]
            
            # Verify successful opening of all video files
            for i, cap in enumerate(self.caps):
                # Check if current capture object is operational
                if not cap.isOpened():
                    raise RuntimeError(f"Failed to open video: {self.video_paths[i]}")
            
            # Read first frame from first video to get dimensions
            ret, first_frame = self.caps[0].read()
            # Validate frame reading was successful
            if not ret or first_frame is None:
                raise ValueError("First video contains no frames")
            # Reset video position to beginning after test read
            self.caps[0].set(cv2.CAP_PROP_POS_FRAMES, 0)
            
            # Set target height from first video's frame height
            self.target_height = first_frame.shape[0]
            # Validate height is a positive integer
            if self.target_height < 1:
                raise ValueError("Invalid video height detected")

            # Calculate proportional widths while maintaining aspect ratios
            self.scaled_widths = []
            # Iterate through each video capture object
            for cap in self.caps:
                # Get original video width from metadata
                width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                # Get original video height from metadata
                height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                # Calculate width/height aspect ratio
                aspect = width / height
                # Calculate new width proportional to target height
                self.scaled_widths.append(int(aspect * self.target_height))

            # Calculate total width for output video frame
            total_width = sum(self.scaled_widths)
            # Define video codec for MP4 format (MPEG-4 encoding)
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            # Initialize video writer with calculated dimensions
            self.writer = cv2.VideoWriter(
                self.output_path,  # Output file path
                fourcc,            # Selected video codec
                self.frame_rate,  # Frames per second
                (total_width, self.target_height)  # Frame dimensions
            )

            # Verify video writer initialization success
            if not self.writer.isOpened():
                raise RuntimeError("Failed to initialize video writer")

        except Exception as e:
            # Cleanup resources if any error occurs
            self.release()
            # Propagate exception to caller
            raise

    # Core method to perform frame stitching
    def stitch_videos(self):
        """Main stitching process with frame synchronization"""
        try:
            # Continuous loop until all videos are processed
            while True:
                # List to store frames from all videos
                frames = []
                # Flag to track if any video still has frames
                any_active = False

                # Read frames from all video captures
                for i, cap in enumerate(self.caps):
                    # Read next frame from video
                    ret, frame = cap.read()
                    # Check if frame was read successfully
                    if not ret:
                        # Add null placeholder for ended videos
                        frames.append(None)
                        continue
                    
                    # Mark that at least one video is still active
                    any_active = True
                    
                    # Convert grayscale (2D) frames to BGR color (3D)
                    if frame.ndim == 2:
                        frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
                    
                    # Resize frame if height doesn't match target
                    if frame.shape[0] != self.target_height:
                        frame = cv2.resize(
                            frame, 
                            (self.scaled_widths[i], self.target_height)
                        )
                    
                    # Add processed frame to list
                    frames.append(frame)

                # Exit loop when all videos have finished
                if not any_active:
                    break

                # Process frames to handle ended videos
                processed = []
                # Iterate through collected frames
                for i, frame in enumerate(frames):
                    # Handle missing frames (ended videos)
                    if frame is None:
                        # Create black frame with proper dimensions
                        black = np.zeros(
                            (self.target_height, self.scaled_widths[i], 3),
                            dtype=np.uint8
                        )
                        processed.append(black)
                    else:
                        # Add valid frame to processing list
                        processed.append(frame)

                # Horizontally concatenate all frames using NumPy
                stitched = np.hstack(processed)
                # Write concatenated frame to output video
                self.writer.write(stitched)

        except Exception as e:
            # Log error details using logger instance
            self.logger.error(f"Stitching failed: {str(e)}")
            # Propagate exception for external handling
            raise
        finally:
            # Ensure resource cleanup even if errors occur
            self.release()

    # Resource cleanup method
    def release(self):
        """Release all video resources systematically"""
        # Release all input video capture objects
        for cap in self.caps:
            if cap.isOpened():
                cap.release()
        # Release video writer if initialized
        if self.writer and self.writer.isOpened():
            self.writer.release()