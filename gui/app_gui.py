import math
import time
import tkinter as tk
from datetime import datetime
from tkinter import Toplevel, simpledialog, ttk

from api_client import APIClient
from camera_manager import CameraManager


class AppGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Parking Gate Simulation")

        # CameraManager will  handle the plate recognition internally using PlateRecognizer.

        self.camera_entry = CameraManager(None)

        self.camera_exit = CameraManager(None)

        # Initialize API Client
        self.api_client = APIClient(
            "http://localhost/parking-admin-dashboard-main//")

        # Create a Notebook for Entry/Exit tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(expand=True, fill='both')

        # Entry Gate Tab
        self.entry_frame = tk.Frame(self.notebook)
        self.notebook.add(self.entry_frame, text="Entry Gate")
        self.setup_gate_ui(self.entry_frame, "entry")

        # Exit Gate Tab
        self.exit_frame = tk.Frame(self.notebook)
        self.notebook.add(self.exit_frame, text="Exit Gate")
        self.setup_gate_ui(self.exit_frame, "exit")

    def setup_gate_ui(self, frame, mode):

        # Label for license plate
        label_text = "License Plate (Entry):" if mode == "entry" else "License Plate (Exit):"
        label = tk.Label(frame, text=label_text)
        label.pack(pady=10)

        # Start Camera Button
        start_button = tk.Button(frame, text=f"Start {mode.capitalize()} Camera",
                                 command=lambda: self.open_camera_window(mode))
        start_button.pack(pady=10)

        # Manual Entry Button
        manual_button = tk.Button(frame, text="Manual License Plate Entry",
                                  command=lambda: self.manual_entry(mode))
        manual_button.pack(pady=10)

        # Canvas for gate barrier simulation
        canvas = tk.Canvas(frame, width=500, height=400,
                           bg=frame.cget('bg'), highlightthickness=0)
        canvas.pack(pady=20)

        # Draw the gate base and barrier
        self.create_striped_base(canvas, 50, 150, 60, 350)
        barrier = canvas.create_line(
            60, 200, 300, 200, width=10, fill="red")  # Solid red barrier

        # Status label
        status_label = tk.Label(frame, text="Gate Closed",
                                font=("Arial", 24), fg="red")
        status_label.pack(pady=20)

        # Timestamp label to display detection time
        timestamp_label = tk.Label(
            frame, text="Timestamp: Not detected", font=("Arial", 16))
        timestamp_label.pack(pady=10)

        # Store UI elements in a dictionary for easy access
        if mode == "entry":
            self.entry_ui = {
                "label": label,
                "canvas": canvas,
                "barrier": barrier,
                "status_label": status_label,
                "timestamp_label": timestamp_label
            }
        else:
            self.exit_ui = {
                "label": label,
                "canvas": canvas,
                "barrier": barrier,
                "status_label": status_label,
                "timestamp_label": timestamp_label
            }

    def create_striped_base(self, canvas, x1, y1, x2, y2):
        """ Create a vertical base with horizontal black and yellow stripes """
        stripe_height = 20  # Height of each stripe
        num_stripes = (y2 - y1) // stripe_height

        for i in range(num_stripes):
            color = "yellow" if i % 2 == 0 else "black"
            stripe_y1 = y1 + i * stripe_height
            stripe_y2 = stripe_y1 + stripe_height
            canvas.create_rectangle(
                x1, stripe_y1, x2, stripe_y2, fill=color, outline=color)

    def manual_entry(self, mode):
        """ Open a dialog for manual license plate entry """
        plate = simpledialog.askstring("Manual Entry", "Enter License Plate:")

        if plate:
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            status = "parked" if mode == "entry" else "left"

            if mode == "entry":
                ui = self.entry_ui
            else:
                ui = self.exit_ui

            # Update the UI with the manually entered plate
            ui["label"].config(text=f"License Plate: {plate}")
            ui["status_label"].config(text="Gate Opened", fg="green")

            # Update the timestamp
            ui["timestamp_label"].config(text=f"Timestamp: {timestamp}")

            # Send API request with the appropriate status
            self.api_client.send_vehicle_data(
                plate_number=plate, entry_time=timestamp, status=status)

            # Animate the barrier
            self.raise_barrier(ui["canvas"], ui["barrier"])

            # After a delay, reset the barrier and gate status
            self.root.after(4000, lambda: self.reset_barrier(ui))

    def open_camera_window(self, mode):
        """ Open the live camera feed window for either Entry or Exit gate """
        new_window = Toplevel(self.root)
        new_window.title(f"Live Feed - {mode.capitalize()} Gate")

        # Start camera feed for the respective gate
        if mode == "entry":
            # CameraManager now returns the combined plate string
            plate = self.camera_entry.start_camera_feed(new_window)
            ui = self.entry_ui
            status = "parked"
        else:

            plate = self.camera_exit.start_camera_feed(new_window)
            ui = self.exit_ui
            status = "left"

        if plate:
            ui["label"].config(text=f"License Plate: {plate}")
            ui["status_label"].config(text="Gate Opened", fg="green")

            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ui["timestamp_label"].config(text=f"Timestamp: {timestamp}")

            self.api_client.send_vehicle_data(
                plate_number=plate, entry_time=timestamp, status=status)

            self.raise_barrier(ui["canvas"], ui["barrier"])

            self.root.after(4000, lambda: self.reset_barrier(ui))
        else:
            # Update the label if no plate was detected or camera was closed without detection
            ui["label"].config(text="No plate detected or camera closed.")

    def raise_barrier(self, canvas, barrier):
        """ Animate the barrier to rotate upwards like it's opening """
        x1, y1, x2, y2 = canvas.coords(barrier)
        length = x2 - x1
        pivot_x, pivot_y = x1, y1

        for angle in range(0, 46, 2):
            radians = math.radians(angle)
            new_x2 = pivot_x + length * math.cos(radians)
            new_y2 = pivot_y - length * math.sin(radians)
            canvas.coords(barrier, pivot_x, pivot_y, new_x2, new_y2)
            canvas.update()
            time.sleep(0.05)

    def reset_barrier(self, ui):
        """ Reset the barrier to the closed position and update gate status """
        ui["canvas"].coords(ui["barrier"], 60, 200, 300, 200)
        ui["status_label"].config(text="Gate Closed", fg="red")

    def run(self):
        """ Run the Tkinter main loop """
        self.root.mainloop()


if __name__ == '__main__':
    app = AppGUI()
    app.run()
    app.run()
    app.run()
    app.run()
