# Import operating system module for file path handling
import os
# Import OpenCV for video processing and frame capture
import cv2
# Import threading for background video playback
import threading
# Import Tkinter widgets and utilities for GUI creation
from tkinter import ttk, messagebox, Canvas, Toplevel
from tkinter import StringVar
# Import PIL for image processing and Tkinter compatibility
from PIL import Image, ImageTk

class VideoGridView:
    def __init__(self, master, controller):
        # Initialize main window reference
        self.master = master
        # Reference to application controller for business logic
        self.controller = controller
        # Set window background color to white
        self.master.configure(bg="white")

        # Create outer container frame with white background
        outer_frame = ttk.Frame(self.master, style="White.TFrame")
        # Expand frame to fill available space
        outer_frame.pack(fill="both", expand=True)

        # Create canvas for scrollable content area
        self.canvas = Canvas(outer_frame, 
                           bg="white",  # Set canvas background
                           highlightthickness=0)  # Remove border highlight
        # Position canvas on left side with expansion
        self.canvas.pack(side="left", fill="both", expand=True)

        # Create vertical scrollbar for canvas
        self.scrollbar = ttk.Scrollbar(outer_frame,
                                     orient="vertical",  # Vertical orientation
                                     command=self.canvas.yview)  # Link to canvas
        # Position scrollbar on right side
        self.scrollbar.pack(side="right", fill="y")
        # Connect scrollbar to canvas vertical scroll
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        # Create frame to hold grid elements inside canvas
        self.grid_frame = ttk.Frame(self.canvas, style="White.TFrame")
        # Create canvas window for grid frame
        self.canvas_window = self.canvas.create_window((0, 0),  # Initial position
                                                      window=self.grid_frame,
                                                      anchor="nw")  # Northwest anchor

        # Bind frame resize event to configure canvas
        self.grid_frame.bind("<Configure>", self.on_frame_configure)
        # Bind mouse wheel event for scrolling
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        # Initialize grid with default sorting
        self.update_grid(sort_order="Newest to Oldest")

    def on_frame_configure(self, event):
        """Handle grid frame resize events"""
        # Update canvas scroll region to match content
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        # Adjust canvas window width to match canvas
        self.canvas.itemconfig(self.canvas_window, width=self.canvas.winfo_width())

    def _on_mousewheel(self, event):
        """Handle mouse wheel scrolling events"""
        # Scroll vertically based on wheel movement
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def update_grid(self, sort_order):
        """Refresh video grid display with current sorting"""
        # Clear existing grid elements
        for widget in self.grid_frame.winfo_children():
            widget.destroy()

        # Determine sort direction
        reverse = sort_order == "Newest to Oldest"
        # Get sorted video list from controller
        videos = self.controller.get_recorded_incidents(reverse)

        # Initialize grid positioning
        row, col = 0, 0
        # Set maximum columns per row
        max_cols = 3

        # Create grid elements for each video
        for video_path in videos:
            # Create container frame for video entry
            frame = ttk.Frame(self.grid_frame,
                             padding=10,  # Internal spacing
                             relief="flat",  # No border
                             style="White.TFrame")
            # Position frame in grid
            frame.grid(row=row, column=col,
                       padx=10, pady=10,  # External spacing
                       sticky="nsew")  # Expand in all directions

            # Capture first frame for thumbnail
            cap = cv2.VideoCapture(video_path)
            # Read first video frame
            ret, frame_img = cap.read()
            # Release video capture resource
            cap.release()

            # Process frame if successfully read
            if ret:
                # Convert BGR to RGB color space
                img = cv2.cvtColor(frame_img, cv2.COLOR_BGR2RGB)
                # Resize image for thumbnail
                img = Image.fromarray(img).resize((200, 150))
                # Convert to Tkinter-compatible format
                photo = ImageTk.PhotoImage(img)

                # Create thumbnail label
                lbl = ttk.Label(frame,
                               image=photo,
                               background="white")
                # Prevent image garbage collection
                lbl.image = photo
                # Position thumbnail in grid
                lbl.grid(row=0, column=0, columnspan=2,
                        padx=5, pady=5)
                # Bind click event to play video
                lbl.bind("<Button-1>", lambda e, p=video_path: self.play_video(p))

            # Extract filename from path
            video_name = os.path.basename(video_path)
            # Create video name label
            video_label = ttk.Label(frame,
                                   text=video_name,
                                   wraplength=180,  # Text wrapping limit
                                   font=("Segoe UI", 10, "bold"),
                                   background="white")
            # Position name label
            video_label.grid(row=1, column=0, columnspan=2, pady=5)

            # Calculate video duration
            cap = cv2.VideoCapture(video_path)
            # Get total frame count
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            # Get frames per second
            fps = cap.get(cv2.CAP_PROP_FPS)
            # Calculate duration in seconds
            video_duration = total_frames / fps if fps > 0 else 0
            # Convert to minutes and seconds
            minutes = int(video_duration // 60)
            seconds = int(video_duration % 60)
            # Release video resource
            cap.release()

            # Create duration display label
            duration_label = ttk.Label(frame,
                                      text=f"{minutes:02}:{seconds:02}",  # Formatted time
                                      font=("Segoe UI", 9),
                                      background="white")
            # Position duration label
            duration_label.grid(row=2, column=0, padx=5, pady=5)

            # Create play button
            play_button = ttk.Button(frame,
                                    text="▶ Play",
                                    command=lambda p=video_path: self.play_video(p))
            # Position play button
            play_button.grid(row=2, column=1, padx=5, pady=5)

            # Update column position
            col += 1
            # Move to next row when column limit reached
            if col >= max_cols:
                col = 0
                row += 1

    def play_video(self, video_path):
        """Handle video playback initialization"""
        print(f"Playing video: {video_path}")
        # Create video capture object
        cap = cv2.VideoCapture(video_path)
        # Verify video opened successfully
        if not cap.isOpened():
            messagebox.showerror("Error", "Unable to open video")
            return

        # Create new playback window
        video_window = Toplevel(self.master)
        # Set window title with filename
        video_window.title(f"Playing {os.path.basename(video_path)}")
        # Set window size
        video_window.geometry("640x480")
        # Set window background
        video_window.configure(bg="white")

        # Create video display label
        video_label = ttk.Label(video_window, background="black")
        # Expand video display area
        video_label.pack(fill="both", expand=True)

        # Create progress bar canvas
        canvas = Canvas(video_window,
                       bg="white",  # Background color
                       height=40)  # Fixed height
        # Position progress bar at bottom
        canvas.pack(fill="x", side="bottom")

        # Create play/pause toggle button
        play_pause_button = ttk.Button(video_window,
                                      text="▶",  # Initial play symbol
                                      command=lambda: self.toggle_play_pause(cap, play_pause_button))
        # Center button in window
        play_pause_button.place(relx=0.5, rely=0.5, anchor="center")

        def update_frame():
            """Thread function for video playback"""
            while cap.isOpened():
                # Read next video frame
                ret, frame = cap.read()
                if not ret:
                    break
                try:
                    # Convert frame color space
                    img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    # Convert to PIL image
                    img = Image.fromarray(img)
                    # Create Tkinter-compatible image
                    imgtk = ImageTk.PhotoImage(image=img)
                    # Update video label
                    video_label.config(image=imgtk)
                    video_label.image = imgtk  # Prevent GC

                    # Calculate playback progress
                    current_frame = cap.get(cv2.CAP_PROP_POS_FRAMES)
                    total_frames = cap.get(cv2.CAP_PROP_FRAME_COUNT)
                    progress = current_frame / total_frames

                    # Update progress bar
                    canvas.delete("all")
                    canvas.create_rectangle(0, 0, 
                                          canvas.winfo_width() * progress, 40,
                                          fill="blue",  # Progress color
                                          width=0)  # No border

                    # Refresh window
                    video_window.update()
                except Exception as e:
                    print(f"Error displaying video frame: {str(e)}")
                    break
                # Maintain playback speed
                cv2.waitKey(1)

            # Cleanup resources
            cap.release()
            video_window.destroy()

        # Start video playback thread
        threading.Thread(target=update_frame, daemon=True).start()

    def toggle_play_pause(self, cap, button):
        """Toggle between play and pause states"""
        if button["text"] == "▶":
            button["text"] = "❚❚"  # Pause symbol
            # Placeholder for pause implementation
        else:
            button["text"] = "▶"  # Play symbol
            # Placeholder for resume implementation

    def add_tooltip(self, widget, text):
        """Add tooltip to widgets (not fully implemented)"""
        # Create tooltip object
        tooltip = ttk.Tooltip(widget,
                             text=text,
                             wraplength=150)  # Text wrapping limit
        # Position tooltip below widget
        tooltip.place(x=widget.winfo_x(),
                     y=widget.winfo_y() + widget.winfo_height(),
                     anchor="w")  # West anchor