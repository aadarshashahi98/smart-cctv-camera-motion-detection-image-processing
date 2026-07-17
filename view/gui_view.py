# Import Tkinter for GUI creation
import tkinter as tk
# Import themed Tkinter widgets and dialog boxes
from tkinter import ttk, messagebox, filedialog, StringVar, OptionMenu
# Import OpenCV for video processing
import cv2
# Import OS module for file path operations
import os
# Import threading for concurrent operations
import threading
# Import time module for delay operations
import time
# Import PIL modules for image processing
from PIL import Image, ImageTk
# Import custom video stitcher module
from model.video_stitcher import VideoStitcher

class LoginWindow:
    def __init__(self, master, app):
        # Initialize login window with parent window and app reference
        self.master = master  # Parent window container
        self.app = app  # Main application reference
        self.controller = app.controller  # Business logic handler

        # Configure window properties
        master.title("Login - Smart Security System")  # Window title bar text
        master.geometry("800x600")  # Initial window dimensions (width x height)
        master.configure(bg="#dbedf3")  # Set background color to light blue
        master.resizable(True, True)  # Allow window resizing in both directions
        master.minsize(600, 400)  # Minimum allowable window size

        self.create_widgets()  # Build UI components

    def create_widgets(self):
        """Create and arrange all login interface elements"""
        # Configure widget styling
        style = ttk.Style()
        style.theme_use('clam')  # Use modern 'clam' theme

        # Customize entry field appearance
        style.configure("TEntry", 
                        font=("Arial", 12),  # Text font
                        padding=10,  # Internal padding
                        relief="flat",  # No 3D border
                        borderwidth=2)  # Border thickness

        # Create custom button style
        style.configure("Custom.TButton",
                        font=("Helvetica Neue", 14, "bold"),  # Button text style
                        background="#42a5f5",  # Blue background color
                        foreground="white",  # White text
                        padding=12,  # Internal spacing
                        width=25)  # Fixed width

        # Define button state changes
        style.map("Custom.TButton",
                background=[("active", "#1e88e5")],  # Darker blue when clicked
                foreground=[("disabled", "#c0c0c0")])  # Gray text when disabled

        # Create main container frame
        outer_frame = tk.Frame(self.master, bg="#dbedf3")  # Background color
        outer_frame.pack(fill=tk.BOTH, expand=True)  # Expand to fill window

        # Create form container with white background
        form_container = tk.Frame(outer_frame,
                                width=500,  # Fixed width
                                height=350,  # Fixed height
                                relief="solid",  # Border type
                                borderwidth=2,  # Border thickness
                                bg="white",  # White background
                                padx=40,  # Horizontal padding
                                pady=40)  # Vertical padding
        form_container.place(relx=0.5, rely=0.5, anchor="center")  # Center position

        # Create login title label
        login_label = ttk.Label(form_container,
                               text="System Login",  # Display text
                               font=("Helvetica Neue", 16, "bold"),  # Font style
                               foreground="#333",  # Dark gray text
                               background="white")  # Match form background
        login_label.pack(pady=(0, 30))  # Add bottom margin

        # Username input section
        username_label = ttk.Label(form_container, 
                                  text="Username:",  # Label text
                                  font=("Arial", 12),  # Font style
                                  background="white")  # Background color
        username_label.pack(anchor="w")  # Left-align label
        self.username_entry = ttk.Entry(form_container,  # Input field
                                       width=30,  # Character width
                                       font=("Arial", 12))  # Text font
        self.username_entry.pack(pady=(0, 20), ipady=6)  # Add spacing and padding
        self.username_entry.focus()  # Set initial keyboard focus

        # Password input section
        password_label = ttk.Label(form_container, 
                                  text="Password:",  # Label text
                                  font=("Arial", 12),  # Font style
                                  background="white")  # Background color
        password_label.pack(anchor="w")  # Left-align label
        self.password_entry = ttk.Entry(form_container,  # Input field
                                       width=30,  # Character width
                                       font=("Arial", 12),  # Text font
                                       show='*')  # Mask input characters
        self.password_entry.pack(pady=(0, 30), ipady=6)  # Add spacing and padding

        # Create login button
        login_button = ttk.Button(form_container,
                                 text="Login",  # Button text
                                 style="Custom.TButton",  # Apply custom style
                                 command=self.authenticate)  # Click handler
        login_button.pack(fill=tk.X)  # Expand to container width

        # Bind Enter key to trigger login
        self.master.bind('<Return>', lambda event: self.authenticate())

    def authenticate(self):
        """Validate user credentials"""
        # Get and clean input values
        username = self.username_entry.get().strip()  # Remove whitespace
        password = self.password_entry.get().strip()

        # Verify credentials through controller
        if self.controller.authenticate(username, password):
            self.master.destroy()  # Close login window
            self.app.show_main_window()  # Launch main interface
        else:
            # Show error message on failure
            messagebox.showerror("Login Failed", "Invalid username or password.")

class MainWindow:
    def __init__(self, master, controller, app):
        # Initialize main application window
        self.master = master  # Root window
        self.controller = controller  # Business logic handler
        self.app = app  # Application reference
        self.video_labels = []  # List for video display components
        self.video_frame = None  # Video container reference
        self.video_playing = False  # Playback state flag
        self.active_button = "Live Camera"  # Default selected feature

        # Configure window properties
        master.title("Smart Security System")  # Window title
        master.geometry("1080x780")  # Initial window size
        master.configure(bg="#ECEFF1")  # Light gray background
        master.protocol("WM_DELETE_WINDOW", self.app.on_close)  # Close handler

        self.create_widgets()  # Build interface components

    def create_widgets(self):
        """Create main interface components"""
        # Create sidebar navigation panel
        self.sidebar = tk.Frame(self.master,  # Parent container
                               bg="#607D8B",  # Dark blue-gray color
                               width=180)  # Fixed width
        self.sidebar.pack(side=tk.LEFT,  # Left alignment
                         fill=tk.Y)  # Vertical fill

        # Create main content area
        self.content_frame = tk.Frame(self.master,  # Parent container
                                     bg="#ffffff")  # White background
        self.content_frame.pack(side=tk.RIGHT,  # Right alignment
                               fill=tk.BOTH,  # Expand both directions
                               expand=True)  # Allow expansion

        # Define navigation buttons
        button_info = [  # (Button text, Click handler)
            ("Live Camera", self._safe_start_live),
            ("Import Video", self._safe_import_video),
            ("View Recordings", self._safe_show_incidents),
            ("Video Stitching", self.stitch_videos),
            ("Logout", self.logout_redirect)
        ]

        # Create and pack navigation buttons
        self.buttons = {}  # Dictionary to store button references
        for text, command in button_info:
            btn = tk.Button(
                self.sidebar,
                text=text,  # Button display text
                command=lambda t=text, c=command: self.activate_button(t, c),
                relief="flat",  # No 3D border
                bd=0,  # Border width
                font=("Segoe UI", 12, "bold"),  # Font style
                fg="white",  # Text color
                bg="#607D8B",  # Default background
                activebackground="#455A64",  # Click color
                activeforeground="white",  # Click text color
                padx=20,  # Horizontal padding
                pady=10  # Vertical padding
            )
            btn.pack(pady=12, padx=10, fill=tk.X)  # Add spacing and sizing
            self.buttons[text] = btn  # Store button reference

        # Set initial active button
        self.activate_button("Live Camera", self._safe_start_live)

        # Initialize video display area
        self._init_video_grid()

        # Create status bar
        self.status_bar = ttk.Label(self.master,  # Parent container
                                   text="Ready",  # Initial text
                                   relief=tk.SUNKEN,  # Sunken border style
                                   anchor="w")  # Left-aligned text
        self.status_bar.pack(side=tk.BOTTOM,  # Bottom placement
                            fill=tk.X)  # Horizontal fill

    def activate_button(self, name, command):
        """Update button states and visual appearance"""
        # Update all button colors
        for btn_name, btn in self.buttons.items():
            if btn_name == name:
                btn.config(bg="#455A64", fg="white")  # Active button style
            else:
                btn.config(bg="#607D8B", fg="white")  # Inactive button style
        self.active_button = name  # Track current active feature
        command()  # Execute associated command

    def _init_video_grid(self):
        """Initialize video display area"""
        self.video_frame = tk.Frame(self.content_frame,  # Parent container
                                   bg="white")  # Background color
        self.video_frame.pack(fill=tk.BOTH,  # Expand both directions
                             expand=True,  # Allow expansion
                             padx=20,  # Horizontal padding
                             pady=15)  # Vertical padding
        self.set_video_grid_mode('live')  # Default to live view

    def clear_video_frames(self):
        """Reset all video displays to black"""
        black_image = Image.new('RGB', (640, 480), (0, 0, 0))  # Create black image
        photo = ImageTk.PhotoImage(black_image)  # Convert to Tkinter format
        # Update all video labels
        for lbl in self.video_labels:
            lbl.config(image=photo)  # Set image
            lbl.image = photo  # Prevent garbage collection

    def set_video_grid_mode(self, mode):
        """Configure video display layout"""
        # Clear existing video labels
        for lbl in self.video_labels:
            lbl.destroy()
        self.video_labels = []

        # Recreate video container
        if self.video_frame:
            self.video_frame.destroy()
        self.video_frame = tk.Frame(self.content_frame, bg="white")
        self.video_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=15)

        # Determine number of video feeds
        num_cams = 4 if mode == 'live' else 1  # 4 for live, 1 for playback
        black_image = Image.new('RGB', (640, 480), (0, 0, 0))  # Placeholder image
        photo = ImageTk.PhotoImage(black_image)  # Tkinter-compatible image

        # Create video display containers
        for i in range(num_cams):
            # Frame for each video feed
            container = tk.Frame(self.video_frame,
                                bg="white",  # Background
                                bd=2,  # Border width
                                relief="groove")  # Border style
            # Video display label
            lbl = tk.Label(container,
                          bg="black",  # Initial background
                          borderwidth=1,  # Border width
                          relief="ridge")  # Border style
            lbl.image = photo  # Store image reference
            lbl.config(image=photo)  # Set initial image

            # Position containers based on mode
            if mode == 'live':
                container.grid(row=i//2,  # Row position
                              column=i%2,  # Column position
                              padx=10,  # Horizontal spacing
                              pady=10,  # Vertical spacing
                              sticky="nsew")  # Expand to fill cell
            else:
                container.grid(row=0, column=0,
                              columnspan=2,  # Span columns
                              rowspan=2,  # Span rows
                              sticky="nsew")  # Expand to fill

            lbl.pack(fill=tk.BOTH, expand=True)  # Expand label in container
            self.video_labels.append(lbl)  # Store label reference

        # Add stop button
        stop_btn = tk.Button(
            self.video_frame,
            text="⏹",  # Stop symbol
            font=("Segoe UI", 16, "bold"),  # Font style
            command=self._safe_stop,  # Click handler
            bg="#EF5350",  # Red color
            fg="white",  # White text
            bd=0,  # No border
            activebackground="#D32F2F",  # Click color
            activeforeground="white"
        )
        stop_btn.place(relx=1.0,  # Right edge
                      rely=1.0,  # Bottom edge
                      anchor="se",  # South-east anchor
                      x=-20,  # X offset
                      y=-20)  # Y offset

        # Configure grid layout weights
        rows = 2 if mode == 'live' else 1
        cols = 2 if mode == 'live' else 1
        for r in range(rows):
            self.video_frame.rowconfigure(r, weight=1)  # Expand rows
        for c in range(cols):
            self.video_frame.columnconfigure(c, weight=1)  # Expand columns

        self.master.update_idletasks()  # Force UI refresh

    def _safe_start_live(self):
        """Start live feed with safety checks"""
        if self.controller._is_processing():
            self.show_error("Operation in Progress", 
                           "Please wait for current operation to complete")
            return
        try:
            self.controller.start_live_feed()
        except Exception as e:
            self.show_error("Live Feed Error", str(e))

    def _safe_import_video(self):
        """Import video file with safety checks"""
        if self.controller._is_processing():
            self.show_error("Operation in Progress",
                           "Please wait for current operation to complete")
            return
        path = filedialog.askopenfilename(
            filetypes=[("Video Files", "*.mp4 *.avi *.mov")])
        if path:
            try:
                if not self.controller.import_video(path):
                    self.show_error("Import Failed", 
                                   "Could not start video playback")
            except Exception as e:
                self.show_error("Import Error", str(e))

    def _safe_show_incidents(self):
        """Show incidents with safety checks"""
        if self.controller._is_processing():
            self.show_error("Operation in Progress",
                           "Please wait for current operation to complete")
            return
        self.show_incidents()

    def _safe_stop(self):
        """Stop current operation safely"""
        if self.controller.running:
            self.controller.stop()
            self.update_status("Detection stopped")
            self.clear_video_frames()

    def show_incidents(self):
        """Display recorded incidents window"""
        incident_window = tk.Toplevel(self.master)  # Create new window
        incident_window.title("Recorded Incidents")  # Window title
        incident_window.geometry("850x600")  # Window size
        incident_window.configure(bg="#f8f9fa")  # Light background

        # Create sorting dropdown
        sort_var = StringVar(value="Newest to Oldest")  # Default sort
        OptionMenu(incident_window,  # Parent container
                  sort_var,  # Variable to track selection
                  "Newest to Oldest",  # Option 1
                  "Oldest to Newest",  # Option 2
                  command=lambda _: self.update_incident_grid(sort_var.get())
                  ).pack(pady=10)  # Add vertical padding

        # Create incident display grid
        self.incident_grid = ttk.Frame(incident_window)
        self.incident_grid.pack(fill=tk.BOTH,  # Expand both directions
                               expand=True,  # Allow expansion
                               padx=15,  # Horizontal padding
                               pady=10)  # Vertical padding

        self.incident_window = incident_window  # Store window reference
        self.update_incident_grid(sort_var.get())  # Initial population

    def update_incident_grid(self, sort_order):
        """Update incident display with current sort order"""
        # Clear existing entries
        for widget in self.incident_grid.winfo_children():
            widget.destroy()

        # Get sorted video list
        reverse = sort_order == "Newest to Oldest"  # Sort direction
        videos = self.controller.get_recorded_incidents(reverse)

        # Populate grid
        row, col = 0, 0  # Grid position counters
        for video_path in videos:
            # Create container frame for each video
            frame = tk.Frame(self.incident_grid,
                            bg="#ffffff",  # White background
                            relief="raised",  # 3D border
                            bd=2)  # Border width
            frame.grid(row=row,  # Grid row
                      column=col,  # Grid column
                      padx=10,  # Horizontal spacing
                      pady=10,  # Vertical spacing
                      sticky="n")  # Align north

            # Load video thumbnail
            cap = cv2.VideoCapture(video_path)
            ret, frame_img = cap.read()
            cap.release()

            if ret:
                # Process thumbnail image
                img = cv2.cvtColor(frame_img, cv2.COLOR_BGR2RGB)  # Convert colors
                img = Image.fromarray(img).resize((200, 150))  # Resize
                photo = ImageTk.PhotoImage(img)  # Convert to Tkinter format

                # Create clickable thumbnail
                lbl = tk.Label(frame,
                              image=photo,
                              bg="white")
                lbl.image = photo  # Prevent garbage collection
                lbl.pack()
                lbl.bind("<Button-1>",  # Left-click handler
                        lambda e, p=video_path: self.play_video(p))

            # Add filename label
            tk.Label(frame,
                    text=os.path.basename(video_path),  # Show filename
                    bg="white",
                    font=("Segoe UI", 10)).pack(pady=4)

            # Add play button
            tk.Button(frame,
                     text="▶ Play",  # Play symbol
                     command=lambda p=video_path: self.play_video(p),
                     bg="#007bff",  # Blue color
                     fg="white",  # White text
                     bd=0,  # No border
                     padx=8,  # Horizontal padding
                     pady=4).pack(pady=4)

            # Update grid position
            col += 1
            if col >= 3:  # 3 columns per row
                col = 0
                row += 1

    def play_video(self, filename):
        """Play selected video file"""
        if self.video_playing:
            self.show_error("Playback Active", 
                           "Already playing a video")
            return

        self.video_playing = True  # Set playback flag
        player_window = tk.Toplevel(self.master)  # Create playback window
        player_window.title("Video Playback")  # Window title
        player_window.geometry("640x480")  # Window size

        video_label = tk.Label(player_window, bg="black")  # Video display
        video_label.pack(fill=tk.BOTH, expand=True)  # Expand to fill

        def update_frame():
            """Video playback thread function"""
            cap = cv2.VideoCapture(filename)  # Open video file
            while self.video_playing and cap.isOpened():
                ret, frame = cap.read()  # Read next frame
                if not ret:  # End of video
                    break
                try:
                    # Convert frame for display
                    img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    img = Image.fromarray(img)  # Convert to PIL format
                    imgtk = ImageTk.PhotoImage(image=img)  # Tkinter format
                    video_label.config(image=imgtk)  # Update display
                    video_label.image = imgtk  # Prevent GC
                    player_window.update()  # Refresh window
                except Exception as e:
                    print(f"Playback error: {str(e)}")
                    break
                time.sleep(0.03)  # ~30 FPS delay
            cap.release()  # Close video file
            player_window.destroy()  # Close window
            self.video_playing = False  # Reset flag

        # Start playback in new thread
        threading.Thread(target=update_frame, daemon=True).start()
        # Handle window close
        player_window.protocol("WM_DELETE_WINDOW", 
                              lambda: self.stop_playback(player_window))

    def stop_playback(self, window):
        """Stop video playback"""
        self.video_playing = False  # Reset flag
        window.destroy()  # Close window

    def update_video_frame(self, frame, camera_id):
        """Update specified camera feed display"""
        if camera_id >= len(self.video_labels):
            return  # Invalid camera ID
        try:
            if frame is None:
                img = Image.new('RGB', (640, 480), (0, 0, 0))  # Black frame
            else:
                img = Image.fromarray(frame)  # Convert numpy array
            imgtk = ImageTk.PhotoImage(image=img)  # Tkinter format
            self.video_labels[camera_id].config(image=imgtk)  # Update display
            self.video_labels[camera_id].image = imgtk  # Prevent GC
        except Exception as e:
            error_img = Image.new('RGB', (640, 480), (255, 0, 0))  # Error frame
            imgtk = ImageTk.PhotoImage(image=error_img)
            self.video_labels[camera_id].config(image=imgtk)
            self.video_labels[camera_id].image = imgtk

    def logout_redirect(self):
        """Handle logout process"""
        self.master.destroy()  # Close main window
        self.app.show_login_window()  # Re-open login

    def stitch_videos(self):
        """Handle video stitching process"""
        # Check if there's already an ongoing operation
        if self.controller._is_processing():
            # Show error message if processing is active
            self.show_error("Operation in Progress",
                            "Please wait for the current operation to complete.")
            return  # Exit function to prevent concurrent operations

        # Open file dialog to select multiple video files
        paths = filedialog.askopenfilenames(
            title="Select videos to stitch",  # Dialog window title
            filetypes=[("Video Files", "*.mp4 *.avi *.mov")]  # Supported formats
        )

        # Proceed only if user selected files
        if paths:
            try:
                # Attempt to stitch videos through controller
                stitched_output = self.controller.stitch_videos(paths)
                
                if stitched_output:
                    # Show success message with output path
                    messagebox.showinfo("Success", 
                                    f"Videos stitched successfully and saved to:\n{stitched_output}")
                else:
                    # Show error if stitching failed without exception
                    self.show_error("Stitching Failed", 
                                "Could not stitch the selected videos.")
            except Exception as e:
                # Display any exceptions that occurred during stitching
                self.show_error("Stitching Error", str(e))

    def _stitch_thread(self, video_paths, output_path):
        """Background thread for video stitching"""
        try:
            # Initialize video stitcher with selected parameters
            stitcher = VideoStitcher(video_paths, output_path, frame_rate=30)
            # Load and validate input videos
            stitcher.load_videos()
            # Perform actual video stitching process
            stitcher.stitch_videos()
            # Release resources and finalize output file
            stitcher.release()
            # Update status bar with completion message
            self.status_bar.config(text="Stitching completed.")
            # Show success dialog with output path
            messagebox.showinfo("Success", f"Stitched video saved to:\n{output_path}")
        except Exception as e:
            # Update status bar with failure message
            self.status_bar.config(text="Stitching failed.")
            # Show detailed error message dialog
            messagebox.showerror("Error", f"Failed to stitch videos:\n{e}")

    def show_error(self, title, message):
        """Display error message dialog"""
        # Schedule error message display on main thread's event loop
        self.master.after(0, lambda: messagebox.showerror(title, message))

    def update_status(self, message):
        """Update status bar text"""
        # Set new text content for the status bar widget
        self.status_bar.config(text=message)