# Import Tkinter for GUI components
import tkinter as tk
# Import controller for business logic handling
from controller.main_controller import MainController
# Import GUI view components
from view.gui_view import LoginWindow, MainWindow

class SecurityApp:
    """Main application class managing window flow and lifecycle"""
    
    def __init__(self):
        # Initialize root Tkinter window
        self.root = tk.Tk()
        # Hide root window initially (we'll use Toplevel windows)
        self.root.withdraw()
        # Initialize main controller for business logic
        self.controller = MainController()
        # Set close protocol for clean shutdown
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        # Show initial login interface
        self.show_login_window()

    def show_login_window(self):
        """Create and display login window"""
        # Create new Toplevel window for login
        self.login_window = LoginWindow(tk.Toplevel(self.root), self)
        # Ensure login window close triggers full shutdown
        self.login_window.master.protocol("WM_DELETE_WINDOW", self.on_close)

    def show_main_window(self):
        """Create and display main application window"""
        # Create new Toplevel window for main interface
        self.main_window = MainWindow(tk.Toplevel(self.root), self.controller, self)
        # Connect controller to view
        self.controller.set_view(self.main_window)
        # Hide root window completely
        self.root.withdraw()

    def on_close(self):
        """Handle application shutdown sequence"""
        # Stop all controller processes
        self.controller.stop()
        # Destroy root window and all children
        self.root.destroy()

    def run(self):
        """Start main application loop"""
        self.root.mainloop()

if __name__ == "__main__":
    # Create application instance
    app = SecurityApp()
    # Start application execution
    app.run()