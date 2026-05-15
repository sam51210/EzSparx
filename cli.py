#!/usr/bin/env python3
"""
Sparx Maths Solver - Captures Chrome tab content, sends to Gemini, types answer back
"""

import os
import sys
import time
import subprocess
import json
import pyautogui
import cv2
import numpy as np
from PIL import ImageGrab
import google.generativeai as genai
from dotenv import load_dotenv
import threading
from pynput.keyboard import Key, Controller

# Load environment variables
load_dotenv()

# Initialize Gemini API
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
if not GEMINI_API_KEY:
    print("ERROR: GEMINI_API_KEY not found in .env file")
    print("Please create a .env file with: GEMINI_API_KEY=your_api_key_here")
    sys.exit(1)

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-pro-vision')

keyboard = Controller()

class SparxSolver:
    def __init__(self):
        self.chrome_window = None
        self.listening = False
        
    def find_chrome_window(self):
        """Find the Chrome window with Sparx Maths tab"""
        try:
            # Try to find Chrome window using wmctrl (Linux) or AppleScript (Mac)
            result = subprocess.run(['wmctrl', '-l'], capture_output=True, text=True)
            for line in result.stdout.split('\n'):
                if 'Google Chrome' in line or 'chrome' in line.lower():
                    return line.split()[0]
        except:
            pass
        
        print("⚠️  Could not auto-detect Chrome window. Make sure Sparx Maths is visible.")
        return None
    
    def capture_tab_screenshot(self):
        """Capture the currently visible Chrome tab"""
        try:
            # Bring Chrome to foreground
            pyautogui.hotkey('alt', 'tab')
            time.sleep(0.5)
            
            # Capture screenshot
            screenshot = ImageGrab.grabclipboard()
            if screenshot is None:
                # If clipboard doesn't have image, capture screen
                screenshot = ImageGrab.grab()
            
            print("📸 Screenshot captured")
            return screenshot
        except Exception as e:
            print(f"❌ Screenshot failed: {e}")
            return None
    
    def send_to_gemini(self, screenshot):
        """Send screenshot to Gemini and get answer"""
        try:
            print("🤖 Sending to Gemini...")
            
            # Convert PIL image to bytes for Gemini
            import io
            img_byte_arr = io.BytesIO()
            screenshot.save(img_byte_arr, format='PNG')
            img_byte_arr.seek(0)
            
            # Create prompt
            prompt = """You are a Sparx Maths problem solver. 
            
            Look at the math problem in this screenshot and provide ONLY the final numerical answer.
            
            Do not include:
            - Explanations
            - Steps
            - Units (unless they're part of the answer format)
            - Any text besides the answer
            
            If the answer is a fraction, write it as a/b or as a decimal.
            If it asks for multiple answers, separate them with commas.
            
            IMPORTANT: Only output the answer itself, nothing else."""
            
            response = model.generate_content([prompt, screenshot])
            answer = response.text.strip()
            
            print(f"✅ Gemini response: {answer}")
            return answer
        except Exception as e:
            print(f"❌ Gemini error: {e}")
            return None
    
    def type_answer(self, answer):
        """Type the answer into the Chrome tab"""
        try:
            print(f"⌨️  Typing answer: {answer}")
            
            # Click on the input field (assumes it's in focus)
            time.sleep(0.3)
            
            # Type the answer
            pyautogui.typewrite(answer, interval=0.05)
            time.sleep(0.2)
            
            # Press Enter
            keyboard.press(Key.enter)
            keyboard.release(Key.enter)
            time.sleep(0.3)
            
            # Type answer again (as per your requirement)
            pyautogui.typewrite(answer, interval=0.05)
            time.sleep(0.2)
            
            # Press Enter
            keyboard.press(Key.enter)
            keyboard.release(Key.enter)
            time.sleep(0.3)
            
            # Press Enter one more time
            keyboard.press(Key.enter)
            keyboard.release(Key.enter)
            
            print("✅ Answer submitted!")
            
        except Exception as e:
            print(f"❌ Error typing answer: {e}")
    
    def solve_problem(self):
        """Main solving workflow"""
        print("\n🚀 Starting Sparx Maths solver...")
        
        # Step 1: Capture
        screenshot = self.capture_tab_screenshot()
        if screenshot is None:
            print("Failed to capture screenshot")
            return
        
        # Step 2: Send to Gemini
        answer = self.send_to_gemini(screenshot)
        if answer is None:
            print("Failed to get answer from Gemini")
            return
        
        # Step 3: Type answer
        self.type_answer(answer)
        
        print("✅ Problem solved!")
    
    def start_listener(self):
        """Start listening for keyboard hotkey"""
        print("\n🎯 Setting up hotkey listener...")
        print("Press Ctrl+Shift+S to solve the current problem")
        print("Press Ctrl+Shift+Q to quit\n")
        
        try:
            from pynput import keyboard
            
            def on_press(key):
                try:
                    if key == keyboard.Key.f12:  # F12 for testing
                        self.solve_problem()
                except AttributeError:
                    pass
            
            # Alternative: Use keyboard module for global hotkeys
            import keyboard as kb
            
            def hotkey_listener():
                while self.listening:
                    if kb.is_pressed('ctrl+shift+s'):
                        time.sleep(0.5)  # Debounce
                        self.solve_problem()
                        time.sleep(0.5)
                    elif kb.is_pressed('ctrl+shift+q'):
                        print("\nExiting...")
                        self.listening = False
                        break
                    time.sleep(0.1)
            
            self.listening = True
            listener_thread = threading.Thread(target=hotkey_listener, daemon=True)
            listener_thread.start()
            
            # Keep main thread alive
            while self.listening:
                time.sleep(1)
        
        except ImportError:
            print("'keyboard' module not found. Installing it now...")
            subprocess.run([sys.executable, '-m', 'pip', 'install', 'keyboard'])
            self.start_listener()

if __name__ == "__main__":
    solver = SparxSolver()
    solver.start_listener()