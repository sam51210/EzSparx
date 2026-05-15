#!/usr/bin/env python3
"""
Sparx Maths Solver - GUI Version (No cv2 dependency)
"""

import os
import sys
import time
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import ImageGrab
import google.generativeai as genai
from dotenv import load_dotenv
import threading
import pyautogui
from pynput.keyboard import Key, Controller

# Load environment variables
load_dotenv()

# Initialize Gemini API
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
if not GEMINI_API_KEY:
    messagebox.showerror("Error", "GEMINI_API_KEY not found in .env file")
    sys.exit(1)

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-3-flash-preview')

keyboard = Controller()

class SparxSolverGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Sparx Maths Solver")
        self.root.geometry("450x350")
        self.root.resizable(False, False)
        self.solving = False
        
        # Configure style
        style = ttk.Style()
        style.theme_use('clam')
        
        # Title
        title = ttk.Label(self.root, text="Sparx Maths Solver", font=('Arial', 16, 'bold'))
        title.pack(pady=20)
        
        # Status label
        self.status_label = ttk.Label(self.root, text="Ready to solve", foreground='green', font=('Arial', 10))
        self.status_label.pack(pady=10)
        
        # Main button
        self.solve_button = ttk.Button(self.root, text="Solve Problem (Ctrl+Alt+S)", command=self.solve_with_thread)
        self.solve_button.pack(pady=15, padx=20, fill=tk.X, ipady=10)
        
        # Info frame
        info_frame = ttk.Frame(self.root)
        info_frame.pack(pady=20, padx=20, fill=tk.BOTH, expand=True)
        
        info_text = ttk.Label(info_frame, text=(
            "Steps:\n"
            "1. Open your Sparx Maths problem in Chrome\n"
            "2. Click in the answer input field\n"
            "3. Click the button above or press Ctrl+Alt+S"
        ), font=('Arial', 9), justify=tk.LEFT, background='#f0f0f0', relief=tk.SUNKEN, padding=10)
        info_text.pack(anchor=tk.NW, fill=tk.BOTH, expand=True)
        
        # Progress bar
        self.progress = ttk.Progressbar(self.root, mode='indeterminate')
        self.progress.pack(pady=10, padx=20, fill=tk.X)
        
        # Start global hotkey listener
        self.start_hotkey_listener()
        
    def start_hotkey_listener(self):
        """Start listening for global hotkey"""
        def listen():
            try:
                import keyboard as kb
                while True:
                    if kb.is_pressed('ctrl+alt+s'):
                        time.sleep(0.5)  # Debounce
                        if not self.solving:
                            self.solve_with_thread()
                        time.sleep(0.5)
                    time.sleep(0.1)
            except Exception as e:
                print(f"Hotkey listener error: {e}")
        
        listener_thread = threading.Thread(target=listen, daemon=True)
        listener_thread.daemon = True
        listener_thread.start()
    
    def update_status(self, message, color='black'):
        """Update status label safely from any thread"""
        self.root.after(0, lambda: self._update_status_ui(message, color))
    
    def _update_status_ui(self, message, color):
        """Update status label in main thread"""
        self.status_label.config(text=message, foreground=color)
    
    def solve_with_thread(self):
        """Run solving in a separate thread to prevent GUI freezing"""
        if self.solving:
            messagebox.showwarning("Warning", "Already solving a problem!")
            return
        
        thread = threading.Thread(target=self.solve_problem)
        thread.daemon = True
        thread.start()
    
    def capture_screenshot(self):
        """Capture the screen"""
        try:
            self.update_status("Capturing screenshot...", 'blue')
            time.sleep(0.5)  # Give user time to focus
            screenshot = ImageGrab.grab()
            return screenshot
        except Exception as e:
            self.update_status(f"Screenshot failed: {e}", 'red')
            return None
    
    def send_to_gemini(self, screenshot):
        """Send screenshot to Gemini"""
        try:
            self.update_status("Sending to Gemini...", 'blue')
            
            prompt = """You are a Sparx Maths problem solver. Look at the math problem in this image and provide ONLY the final numerical answer.

Rules:
- Do not include explanations, steps, or working
- Do not include units unless they're essential to the answer format
- Only output the answer itself, nothing else
- If it's a fraction, write it as a/b or as a decimal
- If multiple answers needed, separate with commas

IMPORTANT: Reply with ONLY the answer. Nothing else."""
            
            response = model.generate_content([prompt, screenshot])
            answer = response.text.strip()
            
            self.update_status(f"✅ Got answer: {answer}", 'green')
            return answer
        except Exception as e:
            self.update_status(f"❌ Gemini error: {str(e)}", 'red')
            messagebox.showerror("Error", f"Gemini API error:\n{str(e)}")
            return None
    
    def type_answer(self, answer):
        """Type the answer into the input field"""
        try:
            self.update_status("Typing answer...", 'blue')
            time.sleep(0.3)

            # Press Enter
            keyboard.press(Key.enter)
            keyboard.release(Key.enter)
            time.sleep(0.3)
            
            # Type the answer
            pyautogui.typewrite(answer, interval=0.05)
            time.sleep(0.2)
            
            # Press Enter
            keyboard.press(Key.enter)
            keyboard.release(Key.enter)
            time.sleep(0.3)
            
            # Press Enter one more time
            keyboard.press(Key.enter)
            keyboard.release(Key.enter)
            
            self.update_status("✅ Problem solved!", 'green')
        except Exception as e:
            self.update_status(f"❌ Error typing: {str(e)}", 'red')
            messagebox.showerror("Error", f"Failed to type answer:\n{str(e)}")
    
    def solve_problem(self):
        """Main solving workflow"""
        self.solving = True
        self.progress.start()
        self.solve_button.config(state=tk.DISABLED)
        
        try:
            # Step 1: Capture
            screenshot = self.capture_screenshot()
            if screenshot is None:
                raise Exception("Failed to capture screenshot")
            
            # Step 2: Send to Gemini
            answer = self.send_to_gemini(screenshot)
            if answer is None:
                raise Exception("Failed to get answer from Gemini")
            
            # Step 3: Type answer
            self.type_answer(answer)
        
        except Exception as e:
            self.update_status(f"❌ Error: {str(e)}", 'red')
            messagebox.showerror("Error", str(e))
        
        finally:
            self.progress.stop()
            self.solve_button.config(state=tk.NORMAL)
            self.solving = False

def main():
    root = tk.Tk()
    app = SparxSolverGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()