# view/cli_view.py
# Command Line Interface view component for the application

import threading  # For background thread management
import sys        # For system-level operations and exit handling
import os         # For OS-specific system commands

class CLIView:
    """Provides command line interface interactions and displays"""

    @staticmethod
    def display_message(message):
        """Display system messages to the user"""
        # Format and print messages with system prefix
        print(f"[SYSTEM] {message}")
        
    @staticmethod
    def get_user_input():
        """Capture and return user commands from stdin"""
        # Display input prompt and return stripped input
        return input("Enter command: ").strip()

    @staticmethod
    def wait_for_exit(controller):
        """Background thread handler for exit key detection"""
        # Windows-specific pause command to wait for key press
        # Note: For cross-platform compatibility, consider using alternative implementations
        os.system('pause')  
        
        # Initiate controlled shutdown sequence
        controller.stop()
        
        # Exit application with success status code
        sys.exit(0)