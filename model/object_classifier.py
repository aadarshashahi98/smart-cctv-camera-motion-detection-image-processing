# Import core computer vision and numerical processing libraries
import cv2  # OpenCV library for image processing and DNN operations
import numpy as np  # Numerical computing library for array operations

# Class definition for object classification using MobileNet SSD
class ObjectClassifier:
    # Constructor initializes the neural network model
    def __init__(self):
        # Load Caffe-based MobileNet SSD model architecture and pre-trained weights
        self.net = cv2.dnn.readNetFromCaffe(
            "model/mobilenet_ssd/MobileNetSSD_deploy.prototxt",  # Network configuration file https://github.com/chuanqi305/MobileNet-SSD/blob/master/voc/MobileNetSSD_deploy.prototxt
            "model/mobilenet_ssd/MobileNetSSD_deploy.caffemodel"   # Pre-trained model weights https://github.com/nikmart/pi-object-detection/blob/master/MobileNetSSD_deploy.caffemodel
        )
        # Define class labels based on COCO dataset categories (21 classes)
        self.classes = [
            "background", "aeroplane", "bicycle", "bird", "boat",
            "bottle", "bus", "car", "cat", "chair", "cow", "diningtable",
            "dog", "horse", "motorbike", "person", "pottedplant",
            "sheep", "sofa", "train", "tvmonitor"
        ]

    # Method to perform object detection and classification on input frames
    def classify(self, frame):
        # Check for empty/invalid input frame
        if frame is None or frame.size == 0:
            return []  # Return empty list if no valid frame data

        # Extract frame dimensions for later calculations
        (h, w) = frame.shape[:2]  # Get height and width from first two elements of shape tuple

        # Preprocess image for neural network input
        # Parameters: (input image, scale factor, spatial size, mean subtraction values)
        blob = cv2.dnn.blobFromImage(frame, 0.007843, (300, 300), 127.5)

        # Set the preprocessed blob as network input
        self.net.setInput(blob)

        # Perform forward pass to get detection results
        detections = self.net.forward()  # Output shape: (1, 1, N, 7) where N = number of detections

        # List to store filtered detection results
        detected_objects = []

        # Process each detection in the output
        for i in range(detections.shape[2]):  # Iterate through all detected objects
            # Extract confidence score for current detection
            confidence = detections[0, 0, i, 2]  # Confidence is at index 2 of detection array

            # Filter out weak detections (confidence threshold = 30%)
            if confidence > 0.3:
                # Get class ID from detection results
                idx = int(detections[0, 0, i, 1])  # Class index at position 1

                # Validate class index against known classes
                if idx >= len(self.classes):
                    continue  # Skip invalid class indices

                # Get human-readable class label
                label = self.classes[idx]

                # Extract and denormalize bounding box coordinates
                # Detection box coordinates are normalized (0-1), so multiply by frame dimensions
                box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
                # Convert coordinates to integers and unpack
                (startX, startY, endX, endY) = box.astype("int")

                # Apply boundary checks to keep box within frame dimensions
                startX = max(0, min(startX, w-1))  # Ensure X-start >= 0 and <= width-1
                startY = max(0, min(startY, h-1))  # Ensure Y-start >= 0 and <= height-1
                endX = max(0, min(endX, w))        # Ensure X-end <= width
                endY = max(0, min(endY, h))        # Ensure Y-end <= height

                # Validate box dimensions to prevent zero/negative size boxes
                if (endX - startX) <= 0 or (endY - startY) <= 0:
                    continue  # Skip invalid bounding boxes

                # Add valid detection to results list as tuple:
                # (class label, confidence score, bounding box coordinates)
                detected_objects.append((label, confidence, (startX, startY, endX, endY)))

        # Return list of detected objects with their metadata
        return detected_objects