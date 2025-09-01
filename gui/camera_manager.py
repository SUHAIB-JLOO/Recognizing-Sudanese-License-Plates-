import time

import cv2
import torch
from plate_recognizer import PlateRecognizer


class CameraManager:

    def __init__(self, ocr_manager):
        self.cap = None  # Initialize the camera object

        self.plate_recognizer = PlateRecognizer()  # Initialize the  PlateRecognizer

    def start_camera_feed(self, live_feed_window):
        if self.cap is None or not self.cap.isOpened():
            self.cap = cv2.VideoCapture(0)  # Start camera feed
            for _ in range(120):
                self.cap.read()
        detected_plate_number = None  # To store the final recognized plate

        while True:
            ret, frame = self.cap.read()
            if not ret:
                print("Failed to grab frame")
                break

            # The PlateRecognizer handles its own YOLO detection internally.
            recognition_results = self.plate_recognizer.recognize_plate(frame)
            # Get plate coordinates from the results
            plate_coords = recognition_results.get("plate_coords")

            # Draw a rectangle around the detected LP if coordinates are available
            if plate_coords:
                x1, y1, x2, y2 = plate_coords
                # Draw a blue rectangle with thickness 2
                cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 0), 2)

            if "error" not in recognition_results:
                full_plate = recognition_results.get("full_plate", "").strip()
                arabic_numeral = recognition_results.get(
                    "arabic_numeral", "").strip()
                state_code = recognition_results.get("state_code", "").strip()

                if full_plate:  # If a plate was successfully recognized
                    print(f"License Plate Detected: {full_plate}")

                    cv2.putText(frame, full_plate, (50, 50),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2, cv2.LINE_AA)

                    detected_plate_number = full_plate

                    # Wait for 2 seconds after detection
                    time.sleep(2)

                    # Display the frame with recognized text
                    cv2.imshow("Live Feed - Detected Plate", frame)
                    cv2.waitKey(1)

                    # Release camera and close live feed window
                    self.release_camera()
                    live_feed_window.destroy()  # Close live feed window

                    return detected_plate_number  # Return the confirmed plate number to the main window

            # Show the live feed (even if no plate is detected)
            cv2.imshow("Camera Feed", frame)

            # Quit the feed if 'q' is pressed
            if cv2.waitKey(1) & 0xFF == ord('q'):
                self.release_camera()
                break

        # If the loop finishes without a detection ( 'q' pressed), return None
        return None

    def release_camera(self):
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        cv2.destroyAllWindows()
        cv2.destroyAllWindows()
        cv2.destroyAllWindows()
        cv2.destroyAllWindows()
