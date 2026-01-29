import pygame
import socket
import threading
import time
import cv2
import numpy as np
from tkinter import *
from tkinter import ttk, scrolledtext, messagebox
import json
import queue
try:
    from pynput import keyboard as pynput_keyboard
except:
    pynput_keyboard = None

class JoystickUDPApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Joystick/Keyboard to UDP Converter + Camera")
        self.root.geometry("950x800")
        self.root.configure(bg='#2b2b2b')
        
        # Connection states
        self.joystick_connected = False
        self.keyboard_enabled = False
        self.ethernet_connected = False
        self.video_screen_enabled = False
        self.debug_screen_enabled = False
        self.camera_enabled = False
        
        # Network settings
        self.udp_send_ip = "192.168.1.100"
        self.udp_send_port = 5000
        self.udp_receive_port = 5001
        
        # Sockets
        self.send_socket = None
        self.receive_socket = None
        
        # Joystick
        self.joystick = None
        pygame.init()
        pygame.joystick.init()
        
        # Camera
        self.camera = None
        self.camera_thread = None
        
        # Keyboard control
        self.keyboard_axes = [0.0] * 6
        self.keyboard_buttons = [0] * 12
        self.keyboard_hats = [(0, 0)]
        self.keyboard_listener = None
        self.pressed_keys = set()
        
        # Threading control
        self.running = True
        self.receive_thread = None
        self.joystick_thread = None
        self.keyboard_send_thread = None
        
        # Thread-safe queues
        self.video_queue = queue.Queue(maxsize=2)
        self.debug_queue = queue.Queue(maxsize=100)
        self.log_queue = queue.Queue(maxsize=100)
        
        # Windows
        self.video_window = None
        self.debug_window = None
        
        # Logging
        self.send_log_counter = 0
        
        self.setup_ui()
        self.update_gui()
        
    def setup_ui(self):
        """Setup UI"""
        # Title
        title = Label(self.root, text="Joystick/Keyboard + Camera Control", 
                     font=("Arial", 18, "bold"), bg='#2b2b2b', fg='white')
        title.pack(pady=10)
        
        # Control Mode
        mode_frame = Frame(self.root, bg='#3b3b3b', relief=RAISED, bd=2)
        mode_frame.pack(pady=5, padx=20, fill=X)
        
        Label(mode_frame, text="Input Control", font=("Arial", 13, "bold"), 
              bg='#3b3b3b', fg='white').pack(pady=5)
        
        btn_row1 = Frame(mode_frame, bg='#3b3b3b')
        btn_row1.pack(pady=5)
        
        self.usb_button = Button(btn_row1, text="Joystick (Priority)", 
                                 command=self.toggle_joystick,
                                 bg='#4CAF50', fg='white', font=("Arial", 10),
                                 width=18, height=2)
        self.usb_button.pack(side=LEFT, padx=5)
        
        self.usb_status = Label(btn_row1, text="OFF", 
                               bg='#3b3b3b', fg='#ff4444', font=("Arial", 9))
        self.usb_status.pack(side=LEFT, padx=5)
        
        btn_row2 = Frame(mode_frame, bg='#3b3b3b')
        btn_row2.pack(pady=5)
        
        if pynput_keyboard:
            self.keyboard_button = Button(btn_row2, text="Keyboard (Backup)", 
                                    command=self.toggle_keyboard,
                                    bg='#FF5722', fg='white', font=("Arial", 10),
                                    width=18, height=2)
            self.keyboard_button.pack(side=LEFT, padx=5)
            
            self.keyboard_status = Label(btn_row2, text="OFF", 
                                   bg='#3b3b3b', fg='#ff4444', font=("Arial", 9))
            self.keyboard_status.pack(side=LEFT, padx=5)
        
        # Camera
        camera_frame = Frame(self.root, bg='#3b3b3b', relief=RAISED, bd=2)
        camera_frame.pack(pady=5, padx=20, fill=X)
        
        Label(camera_frame, text="Camera (Send Your Video)", font=("Arial", 13, "bold"),
              bg='#3b3b3b', fg='white').pack(pady=5)
        
        btn_row3 = Frame(camera_frame, bg='#3b3b3b')
        btn_row3.pack(pady=5)
        
        self.camera_button = Button(btn_row3, text="Start PC Camera", 
                                    command=self.toggle_camera,
                                    bg='#E91E63', fg='white', font=("Arial", 10),
                                    width=18, height=2)
        self.camera_button.pack(side=LEFT, padx=5)
        
        self.camera_status = Label(btn_row3, text="OFF", 
                                   bg='#3b3b3b', fg='#ff4444', font=("Arial", 9))
        self.camera_status.pack(side=LEFT, padx=5)
        
        # Network
        conn_frame = Frame(self.root, bg='#3b3b3b', relief=RAISED, bd=2)
        conn_frame.pack(pady=5, padx=20, fill=X)
        
        Label(conn_frame, text="Network", font=("Arial", 13, "bold"),
              bg='#3b3b3b', fg='white').pack(pady=5)
        
        self.eth_button = Button(conn_frame, text="Connect UDP", 
                                command=self.toggle_ethernet,
                                bg='#2196F3', fg='white', font=("Arial", 11),
                                width=20, height=2)
        self.eth_button.pack(pady=5)
        
        self.eth_status = Label(conn_frame, text="Disconnected", 
                               bg='#3b3b3b', fg='#ff4444', font=("Arial", 10))
        self.eth_status.pack()
        
        # Settings
        settings_frame = Frame(self.root, bg='#3b3b3b', relief=RAISED, bd=2)
        settings_frame.pack(pady=5, padx=20, fill=X)
        
        Label(settings_frame, text="Network Settings", font=("Arial", 11, "bold"),
              bg='#3b3b3b', fg='white').pack(pady=3)
        
        ip_frame = Frame(settings_frame, bg='#3b3b3b')
        ip_frame.pack(pady=3)
        
        Label(ip_frame, text="IP:", bg='#3b3b3b', fg='white').pack(side=LEFT, padx=3)
        self.ip_entry = Entry(ip_frame, width=13)
        self.ip_entry.insert(0, self.udp_send_ip)
        self.ip_entry.pack(side=LEFT, padx=3)
        
        Label(ip_frame, text="Send:", bg='#3b3b3b', fg='white').pack(side=LEFT, padx=3)
        self.send_port_entry = Entry(ip_frame, width=6)
        self.send_port_entry.insert(0, str(self.udp_send_port))
        self.send_port_entry.pack(side=LEFT, padx=3)
        
        Label(ip_frame, text="Recv:", bg='#3b3b3b', fg='white').pack(side=LEFT, padx=3)
        self.recv_port_entry = Entry(ip_frame, width=6)
        self.recv_port_entry.insert(0, str(self.udp_receive_port))
        self.recv_port_entry.pack(side=LEFT, padx=3)
        
        # Display
        display_frame = Frame(self.root, bg='#3b3b3b', relief=RAISED, bd=2)
        display_frame.pack(pady=5, padx=20, fill=X)
        
        Label(display_frame, text="Display", font=("Arial", 11, "bold"),
              bg='#3b3b3b', fg='white').pack(pady=3)
        
        btn_frame = Frame(display_frame, bg='#3b3b3b')
        btn_frame.pack(pady=3)
        
        self.video_button = Button(btn_frame, text="Video Screen", 
                                   command=self.toggle_video_screen,
                                   bg='#FF9800', fg='white', font=("Arial", 9),
                                   width=15, height=2)
        self.video_button.pack(side=LEFT, padx=3)
        
        self.debug_button = Button(btn_frame, text="Debug Screen", 
                                   command=self.toggle_debug_screen,
                                   bg='#9C27B0', fg='white', font=("Arial", 9),
                                   width=15, height=2)
        self.debug_button.pack(side=LEFT, padx=3)
        
        # Log
        status_frame = Frame(self.root, bg='#3b3b3b', relief=RAISED, bd=2)
        status_frame.pack(pady=5, padx=20, fill=BOTH, expand=True)
        
        Label(status_frame, text="Activity Log", font=("Arial", 11, "bold"),
              bg='#3b3b3b', fg='white').pack(pady=3)
        
        self.log_text = scrolledtext.ScrolledText(status_frame, height=6, 
                                                  bg='#1e1e1e', fg='#00ff00',
                                                  font=("Courier", 8))
        self.log_text.pack(pady=3, padx=10, fill=BOTH, expand=True)
        
        self.log("✓ Ready! Connect joystick/keyboard and ethernet")
        if pynput_keyboard:
            self.log("📝 Keyboard: WASD=Move, Arrows=Look, Q/E=Triggers, V=Video, D=Debug")
        
        # Keyboard Indicator Panel
        self.setup_keyboard_indicator()
        
        # Sending Data Panel
        self.setup_sending_data_panel()
    
    def update_gui(self):
        """Update GUI from queues"""
        try:
            while True:
                message = self.log_queue.get_nowait()
                timestamp = time.strftime("%H:%M:%S")
                self.log_text.insert(END, f"[{timestamp}] {message}\n")
                self.log_text.see(END)
        except queue.Empty:
            pass
        
        if self.debug_screen_enabled and self.debug_window and hasattr(self, 'debug_text'):
            try:
                while True:
                    message = self.debug_queue.get_nowait()
                    timestamp = time.strftime("%H:%M:%S")
                    self.debug_text.insert(END, f"[{timestamp}] {message}\n")
                    self.debug_text.see(END)
            except queue.Empty:
                pass
        
        if self.video_screen_enabled and self.video_window:
            try:
                frame = self.video_queue.get_nowait()
                if frame is not None:
                    cv2.imshow('Video Screen', frame)
                    cv2.waitKey(1)
            except queue.Empty:
                pass
        
        self.root.after(33, self.update_gui)
        
    def log(self, message):
        """Log message"""
        try:
            self.log_queue.put_nowait(message)
        except queue.Full:
            pass
    
    def setup_keyboard_indicator(self):
        """Setup visual keyboard indicator panel"""
        indicator_frame = Frame(self.root, bg='#3b3b3b', relief=RAISED, bd=2)
        indicator_frame.pack(pady=5, padx=20, fill=X)
        
        Label(indicator_frame, text="Keyboard Input Indicator", font=("Arial", 11, "bold"),
              bg='#3b3b3b', fg='white').pack(pady=3)
        
        # Store key labels for updating
        self.key_indicators = {}
        
        # Row 1: Movement (Left Stick)
        movement_frame = Frame(indicator_frame, bg='#3b3b3b')
        movement_frame.pack(pady=3)
        
        Label(movement_frame, text="Movement:", font=("Arial", 9), 
              bg='#3b3b3b', fg='#aaa').pack(side=LEFT, padx=5)
        
        for key, desc in [('W', 'Forward'), ('S', 'Backward'), ('A', 'Left'), ('D', 'Right')]:
            lbl = Label(movement_frame, text=f" {key} ", font=("Courier", 10, "bold"),
                       bg='#555', fg='white', relief=RAISED, bd=2, width=3)
            lbl.pack(side=LEFT, padx=2)
            self.key_indicators[key.lower()] = lbl
        
        # Row 2: Camera/Look (Right Stick)
        look_frame = Frame(indicator_frame, bg='#3b3b3b')
        look_frame.pack(pady=3)
        
        Label(look_frame, text="Camera:", font=("Arial", 9), 
              bg='#3b3b3b', fg='#aaa').pack(side=LEFT, padx=5)
        
        for key, name in [('↑', 'up'), ('↓', 'down'), ('←', 'left'), ('→', 'right')]:
            lbl = Label(look_frame, text=f" {key} ", font=("Arial", 10, "bold"),
                       bg='#555', fg='white', relief=RAISED, bd=2, width=3)
            lbl.pack(side=LEFT, padx=2)
            self.key_indicators[name] = lbl
        
        # Row 3: Triggers
        trigger_frame = Frame(indicator_frame, bg='#3b3b3b')
        trigger_frame.pack(pady=3)
        
        Label(trigger_frame, text="Triggers:", font=("Arial", 9), 
              bg='#3b3b3b', fg='#aaa').pack(side=LEFT, padx=5)
        
        for key in ['Q', 'E']:
            lbl = Label(trigger_frame, text=f" {key} ", font=("Courier", 10, "bold"),
                       bg='#555', fg='white', relief=RAISED, bd=2, width=3)
            lbl.pack(side=LEFT, padx=2)
            self.key_indicators[key.lower()] = lbl
        
        # Row 4: Buttons (0-9, Space, Enter)
        button_frame = Frame(indicator_frame, bg='#3b3b3b')
        button_frame.pack(pady=3)
        
        Label(button_frame, text="Buttons:", font=("Arial", 9), 
              bg='#3b3b3b', fg='#aaa').pack(side=LEFT, padx=5)
        
        for i in range(10):
            lbl = Label(button_frame, text=f" {i} ", font=("Courier", 9, "bold"),
                       bg='#555', fg='white', relief=RAISED, bd=1, width=2)
            lbl.pack(side=LEFT, padx=1)
            self.key_indicators[str(i)] = lbl
        
        lbl_space = Label(button_frame, text=" SPC ", font=("Courier", 9, "bold"),
                         bg='#555', fg='white', relief=RAISED, bd=1, width=4)
        lbl_space.pack(side=LEFT, padx=2)
        self.key_indicators['space'] = lbl_space
        
        lbl_enter = Label(button_frame, text=" ENT ", font=("Courier", 9, "bold"),
                         bg='#555', fg='white', relief=RAISED, bd=1, width=4)
        lbl_enter.pack(side=LEFT, padx=2)
        self.key_indicators['enter'] = lbl_enter
        
        # Row 5: D-pad (IJKL)
        dpad_frame = Frame(indicator_frame, bg='#3b3b3b')
        dpad_frame.pack(pady=3)
        
        Label(dpad_frame, text="D-pad:", font=("Arial", 9), 
              bg='#3b3b3b', fg='#aaa').pack(side=LEFT, padx=5)
        
        for key, desc in [('I', 'Up'), ('K', 'Down'), ('J', 'Left'), ('L', 'Right')]:
            lbl = Label(dpad_frame, text=f" {key} ", font=("Courier", 10, "bold"),
                       bg='#555', fg='white', relief=RAISED, bd=2, width=3)
            lbl.pack(side=LEFT, padx=2)
            self.key_indicators[key.lower()] = lbl
    
    def update_key_indicators(self):
        """Update visual key indicators based on pressed keys"""
        if not hasattr(self, 'key_indicators'):
            return
        
        for key, label in self.key_indicators.items():
            if key in self.pressed_keys:
                label.config(bg='#4CAF50', fg='white')  # Green when pressed
            else:
                label.config(bg='#555', fg='white')  # Grey when not pressed
    
    def setup_sending_data_panel(self):
        """Setup panel to show data being sent"""
        send_frame = Frame(self.root, bg='#2d4a2d', relief=RAISED, bd=2)
        send_frame.pack(pady=5, padx=20, fill=X)
        
        Label(send_frame, text="📤 Sending Data (Live)", font=("Arial", 11, "bold"),
              bg='#2d4a2d', fg='#7fff7f').pack(pady=3)
        
        # Axes display
        axes_frame = Frame(send_frame, bg='#2d4a2d')
        axes_frame.pack(pady=2, fill=X)
        
        Label(axes_frame, text="Axes:", font=("Arial", 9), 
              bg='#2d4a2d', fg='#aaffaa').pack(side=LEFT, padx=5)
        
        self.axes_labels = []
        axes_names = ["X", "Y", "RX", "RY", "LT", "RT"]
        for i, name in enumerate(axes_names):
            lbl = Label(axes_frame, text=f"{name}:0.0", font=("Courier", 9),
                       bg='#1a2a1a', fg='#00ff00', width=8)
            lbl.pack(side=LEFT, padx=2)
            self.axes_labels.append(lbl)
        
        # Buttons display
        btn_frame = Frame(send_frame, bg='#2d4a2d')
        btn_frame.pack(pady=2, fill=X)
        
        Label(btn_frame, text="Buttons:", font=("Arial", 9), 
              bg='#2d4a2d', fg='#aaffaa').pack(side=LEFT, padx=5)
        
        self.button_labels = []
        for i in range(12):
            lbl = Label(btn_frame, text=f"{i}", font=("Courier", 8),
                       bg='#333', fg='#888', width=2, relief=RAISED)
            lbl.pack(side=LEFT, padx=1)
            self.button_labels.append(lbl)
        
        # Hats/D-pad display
        hat_frame = Frame(send_frame, bg='#2d4a2d')
        hat_frame.pack(pady=2, fill=X)
        
        Label(hat_frame, text="D-Pad:", font=("Arial", 9), 
              bg='#2d4a2d', fg='#aaffaa').pack(side=LEFT, padx=5)
        
        self.hat_label = Label(hat_frame, text="(0, 0)", font=("Courier", 10),
                              bg='#1a2a1a', fg='#00ff00', width=10)
        self.hat_label.pack(side=LEFT, padx=5)
        
        # Start update loop
        self.update_sending_display()
    
    def update_sending_display(self):
        """Update the sending data display"""
        try:
            # Get current data based on mode
            if self.joystick_connected and self.joystick:
                pygame.event.pump()
                axes = [round(self.joystick.get_axis(i), 2) for i in range(min(6, self.joystick.get_numaxes()))]
                buttons = [self.joystick.get_button(i) for i in range(min(12, self.joystick.get_numbuttons()))]
                hats = [self.joystick.get_hat(0)] if self.joystick.get_numhats() > 0 else [(0, 0)]
            elif self.keyboard_enabled:
                axes = self.keyboard_axes[:6]
                buttons = self.keyboard_buttons[:12]
                hats = self.keyboard_hats
            else:
                axes = [0.0] * 6
                buttons = [0] * 12
                hats = [(0, 0)]
            
            # Pad arrays if needed
            while len(axes) < 6:
                axes.append(0.0)
            while len(buttons) < 12:
                buttons.append(0)
            
            # Update axes labels
            axes_names = ["X", "Y", "RX", "RY", "LT", "RT"]
            for i, lbl in enumerate(self.axes_labels):
                val = axes[i] if i < len(axes) else 0.0
                lbl.config(text=f"{axes_names[i]}:{val:+.1f}")
                if abs(val) > 0.1:
                    lbl.config(bg='#2d5a2d', fg='#44ff44')
                else:
                    lbl.config(bg='#1a2a1a', fg='#00aa00')
            
            # Update button labels
            for i, lbl in enumerate(self.button_labels):
                pressed = buttons[i] if i < len(buttons) else 0
                if pressed:
                    lbl.config(bg='#4CAF50', fg='white')
                else:
                    lbl.config(bg='#333', fg='#888')
            
            # Update hat label
            hat = hats[0] if hats else (0, 0)
            self.hat_label.config(text=f"({hat[0]}, {hat[1]})")
            if hat != (0, 0):
                self.hat_label.config(bg='#2d5a2d', fg='#44ff44')
            else:
                self.hat_label.config(bg='#1a2a1a', fg='#00aa00')
                
        except Exception as e:
            pass
        
        # Schedule next update
        if self.running:
            self.root.after(50, self.update_sending_display)
    
    def toggle_camera(self):
        """Toggle PC camera"""
        if not self.camera_enabled:
            try:
                self.log("Opening camera...")
                self.camera = cv2.VideoCapture(0)
                
                if not self.camera.isOpened():
                    raise Exception("Cannot open camera")
                
                self.camera_enabled = True
                self.camera_button.config(text="Stop Camera", bg='#f44336')
                self.camera_status.config(text="ACTIVE", fg='#44ff44')
                self.log("✓ Camera started - sending video!")
                
                self.camera_thread = threading.Thread(target=self.send_camera_frames, daemon=True)
                self.camera_thread.start()
                
            except Exception as e:
                messagebox.showerror("Error", f"Camera failed:\n{str(e)}\n\nCheck if another app is using camera")
                self.log(f"✗ Camera error: {str(e)}")
                if self.camera:
                    self.camera.release()
                    self.camera = None
        else:
            self.camera_enabled = False
            if self.camera:
                self.camera.release()
                self.camera = None
            self.camera_button.config(text="Start PC Camera", bg='#E91E63')
            self.camera_status.config(text="OFF", fg='#ff4444')
            self.log("✓ Camera stopped")
    
    def send_camera_frames(self):
        """Capture and send camera frames"""
        frame_count = 0
        while self.camera_enabled and self.running:
            try:
                if not self.ethernet_connected or not self.send_socket:
                    time.sleep(0.1)
                    continue
                
                ret, frame = self.camera.read()
                if not ret:
                    continue
                
                # Resize to 640x480
                frame = cv2.resize(frame, (640, 480))
                
                # Add timestamp
                cv2.putText(frame, f"PC Camera - {time.strftime('%H:%M:%S')}", (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                
                # Encode as JPEG
                _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 70])
                video_data = b'VID:' + buffer.tobytes()
                
                # Split into chunks if too large
                max_chunk = 60000  # Safe UDP size
                if len(video_data) > max_chunk:
                    # Send smaller quality
                    _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 50])
                    video_data = b'VID:' + buffer.tobytes()
                
                # Send to configured IP
                self.send_socket.sendto(video_data, (self.udp_send_ip, self.udp_send_port))
                
                frame_count += 1
                if frame_count % 30 == 0:
                    self.log(f"📹 Sent camera frame ({len(video_data)} bytes)")
                
                time.sleep(0.033)  # ~30 FPS
                
            except Exception as e:
                self.log(f"✗ Camera send error: {str(e)}")
                time.sleep(0.1)
    
    def toggle_joystick(self):
        """Toggle joystick"""
        if not self.joystick_connected:
            if pygame.joystick.get_count() == 0:
                messagebox.showerror("Error", "No joystick found!")
                return
            
            self.joystick = pygame.joystick.Joystick(0)
            self.joystick.init()
            self.joystick_connected = True
            
            if self.keyboard_enabled:
                self.toggle_keyboard()
            
            self.usb_button.config(text="Disconnect", bg='#f44336')
            self.usb_status.config(text="ON", fg='#44ff44')
            self.log(f"✓ Joystick: {self.joystick.get_name()}")
            
            self.joystick_thread = threading.Thread(target=self.read_joystick, daemon=True)
            self.joystick_thread.start()
        else:
            self.joystick_connected = False
            if self.joystick:
                self.joystick.quit()
            self.joystick = None
            
            self.usb_button.config(text="Joystick (Priority)", bg='#4CAF50')
            self.usb_status.config(text="OFF", fg='#ff4444')
            self.log("✓ Joystick disconnected")
    
    def toggle_keyboard(self):
        """Toggle keyboard"""
        if not pynput_keyboard:
            messagebox.showerror("Error", "pynput not installed!\n\npip install pynput")
            return
        
        if not self.keyboard_enabled:
            if self.joystick_connected:
                messagebox.showwarning("Warning", "Joystick has priority!")
                return
            
            self.keyboard_enabled = True
            
            self.keyboard_listener = pynput_keyboard.Listener(
                on_press=self.on_key_press,
                on_release=self.on_key_release)
            self.keyboard_listener.start()
            
            # Sending is now event-based (on key press/release)
            
            # Disable input fields to prevent typing
            self.ip_entry.config(state='disabled')
            self.send_port_entry.config(state='disabled')
            self.recv_port_entry.config(state='disabled')
            self.root.focus_set()  # Remove focus from entries
            
            self.keyboard_button.config(text="Disconnect", bg='#f44336')
            self.keyboard_status.config(text="ON", fg='#44ff44')
            self.log("✓ Keyboard active (inputs disabled)")
        else:
            self.keyboard_enabled = False
            if self.keyboard_listener:
                self.keyboard_listener.stop()
            
            # Re-enable input fields
            self.ip_entry.config(state='normal')
            self.send_port_entry.config(state='normal')
            self.recv_port_entry.config(state='normal')
            
            self.keyboard_button.config(text="Keyboard (Backup)", bg='#FF5722')
            self.keyboard_status.config(text="OFF", fg='#ff4444')
            self.log("✓ Keyboard off")
    
    def on_key_press(self, key):
        """Key press"""
        if not self.keyboard_enabled:
            return
        try:
            if hasattr(key, 'char') and key.char:
                self.pressed_keys.add(key.char.lower())
            elif hasattr(key, 'name'):
                self.pressed_keys.add(key.name)
            self.update_keyboard_state()
        except:
            pass
    
    def on_key_release(self, key):
        """Key release"""
        if not self.keyboard_enabled:
            return
        try:
            if hasattr(key, 'char') and key.char:
                self.pressed_keys.discard(key.char.lower())
            elif hasattr(key, 'name'):
                self.pressed_keys.discard(key.name)
            self.update_keyboard_state()
        except:
            pass
    
    def update_keyboard_state(self):
        """Update keyboard state"""
        self.keyboard_axes = [0.0] * 6
        
        if 'w' in self.pressed_keys:
            self.keyboard_axes[1] = -1.0
        if 's' in self.pressed_keys:
            self.keyboard_axes[1] = 1.0
        if 'a' in self.pressed_keys:
            self.keyboard_axes[0] = -1.0
        if 'd' in self.pressed_keys:
            self.keyboard_axes[0] = 1.0
        
        if 'up' in self.pressed_keys:
            self.keyboard_axes[3] = -1.0
        if 'down' in self.pressed_keys:
            self.keyboard_axes[3] = 1.0
        if 'left' in self.pressed_keys:
            self.keyboard_axes[2] = -1.0
        if 'right' in self.pressed_keys:
            self.keyboard_axes[2] = 1.0
        
        if 'q' in self.pressed_keys:
            self.keyboard_axes[4] = 1.0
        if 'e' in self.pressed_keys:
            self.keyboard_axes[5] = 1.0
        
        self.keyboard_buttons = [0] * 12
        for i in range(10):
            if str(i) in self.pressed_keys:
                self.keyboard_buttons[i] = 1
        
        if 'space' in self.pressed_keys:
            self.keyboard_buttons[10] = 1
        if 'enter' in self.pressed_keys:
            self.keyboard_buttons[11] = 1
        
        # D-pad (hats) - IJKL keys
        hat_x = 0
        hat_y = 0
        if 'i' in self.pressed_keys:
            hat_y = 1   # D-pad Up
        if 'k' in self.pressed_keys:
            hat_y = -1  # D-pad Down
        if 'j' in self.pressed_keys:
            hat_x = -1  # D-pad Left
        if 'l' in self.pressed_keys:
            hat_x = 1   # D-pad Right
        self.keyboard_hats = [(hat_x, hat_y)]
        
        # Update visual indicators (must be done on main thread)
        try:
            self.root.after_idle(self.update_key_indicators)
        except:
            pass
        
        # Send data immediately on key event
        self.send_keyboard_udp()
    
    def toggle_ethernet(self):
        """Toggle ethernet"""
        if not self.ethernet_connected:
            try:
                self.udp_send_ip = self.ip_entry.get()
                self.udp_send_port = int(self.send_port_entry.get())
                self.udp_receive_port = int(self.recv_port_entry.get())
                
                self.send_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                self.send_socket.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 262144)  # 256KB send buffer
                
                self.receive_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                self.receive_socket.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 262144)  # 256KB receive buffer
                self.receive_socket.bind(('0.0.0.0', self.udp_receive_port))
                self.receive_socket.settimeout(1.0)
                
                self.ethernet_connected = True
                
                self.eth_button.config(text="Disconnect UDP", bg='#f44336')
                self.eth_status.config(text=f"Connected - Port {self.udp_receive_port}", fg='#44ff44')
                self.log(f"✓ UDP: Listening on :{self.udp_receive_port}")
                self.log(f"✓ UDP: Sending to {self.udp_send_ip}:{self.udp_send_port}")
                
                self.receive_thread = threading.Thread(target=self.receive_udp, daemon=True)
                self.receive_thread.start()
                
            except Exception as e:
                messagebox.showerror("Error", f"UDP failed:\n{str(e)}")
                self.log(f"✗ UDP error: {str(e)}")
        else:
            self.ethernet_connected = False
            if self.send_socket:
                self.send_socket.close()
            if self.receive_socket:
                self.receive_socket.close()
            
            self.eth_button.config(text="Connect UDP", bg='#2196F3')
            self.eth_status.config(text="Disconnected", fg='#ff4444')
            self.log("✓ UDP disconnected")
    
    def read_joystick(self):
        """Read joystick - only send on significant changes"""
        # Store previous state to detect changes
        prev_axes = None
        prev_buttons = None
        prev_hats = None
        AXIS_THRESHOLD = 0.01  # Ignore small drift/noise (increased for analog triggers)
        DEADZONE = 0.15  # Deadzone for stick/trigger center position
        
        while self.joystick_connected and self.running:
            try:
                pygame.event.pump()
                
                # Get current state with deadzone applied
                raw_axes = [self.joystick.get_axis(i) for i in range(self.joystick.get_numaxes())]
                
                # Apply deadzone to filter noise
                axes = []
                for i, val in enumerate(raw_axes):
                    # For triggers (usually axes 4,5), they rest at -1.0, so handle differently
                    if i >= 4:  # Triggers
                        # Normalize trigger from [-1, 1] to [0, 1] and apply deadzone
                        normalized = (val + 1.0) / 2.0  # Now 0 = not pressed, 1 = fully pressed
                        if normalized < DEADZONE:
                            axes.append(0.0)
                        else:
                            axes.append(round(normalized, 2))
                    else:  # Regular sticks
                        if abs(val) < DEADZONE:
                            axes.append(0.0)
                        else:
                            axes.append(round(val, 2))
                
                buttons = [self.joystick.get_button(i) 
                          for i in range(self.joystick.get_numbuttons())]
                hats = [self.joystick.get_hat(i) 
                       for i in range(self.joystick.get_numhats())]
                
                # Check if there's a significant change
                should_send = False
                
                # First time - always send
                if prev_axes is None:
                    should_send = True
                else:
                    # Check buttons changed
                    if buttons != prev_buttons:
                        should_send = True
                    
                    # Check hats/dpad changed
                    if hats != prev_hats:
                        should_send = True
                    
                    # Check axes changed significantly (beyond threshold)
                    for i, (curr, prev) in enumerate(zip(axes, prev_axes)):
                        if abs(curr - prev) > AXIS_THRESHOLD:
                            should_send = True
                            break
                
                # Send only if changed
                if should_send and self.ethernet_connected and self.send_socket:
                    data = {
                        'axes': axes,
                        'buttons': buttons,
                        'hats': hats
                    }
                    json_data = json.dumps(data)
                    self.send_socket.sendto(json_data.encode(),
                                           (self.udp_send_ip, self.udp_send_port))
                    
                    # Update previous state
                    prev_axes = axes.copy()
                    prev_buttons = buttons.copy()
                    prev_hats = hats.copy()
                elif prev_axes is None:
                    # Initialize previous state even if not connected
                    prev_axes = axes.copy()
                    prev_buttons = buttons.copy()
                    prev_hats = hats.copy()
                
                time.sleep(0.02)
            except Exception as e:
                self.log(f"✗ Joystick error: {str(e)}")
                time.sleep(0.1)
    
    def send_keyboard_udp(self):
        """Send keyboard data immediately on key event"""
        try:
            if self.ethernet_connected and self.send_socket and self.keyboard_enabled:
                data = {
                    'axes': self.keyboard_axes.copy(),
                    'buttons': self.keyboard_buttons.copy(),
                    'hats': self.keyboard_hats.copy()
                }
                json_data = json.dumps(data)
                self.send_socket.sendto(json_data.encode(),
                                       (self.udp_send_ip, self.udp_send_port))
        except Exception as e:
            self.log(f"✗ Keyboard send error: {str(e)}")
    
    def send_test_video(self):
        """Send test video"""
        if not self.ethernet_connected:
            messagebox.showwarning("Warning", "Connect UDP first!")
            return
        
        try:
            frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
            cv2.putText(frame, f"Test - {time.strftime('%H:%M:%S')}", (50, 50),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            
            _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 70])
            video_data = b'VID:' + buffer.tobytes()
            
            self.send_socket.sendto(video_data, ('127.0.0.1', self.udp_receive_port))
            self.log(f"✓ Sent test video")
        except Exception as e:
            self.log(f"✗ Error: {str(e)}")
    
    def send_test_debug(self):
        """Send test debug"""
        if not self.ethernet_connected:
            messagebox.showwarning("Warning", "Connect UDP first!")
            return
        
        try:
            msgs = [
                f"Test #{int(time.time()) % 1000}",
                f"Temp: {20 + int(time.time()) % 15}°C",
                f"Battery: {85 + int(time.time()) % 15}%",
                f"Status: OK",
                f"Time: {time.strftime('%H:%M:%S')}"
            ]
            
            for msg in msgs:
                self.send_socket.sendto(msg.encode(), ('127.0.0.1', self.udp_receive_port))
                time.sleep(0.05)
            
            self.log(f"✓ Sent {len(msgs)} debug messages")
        except Exception as e:
            self.log(f"✗ Error: {str(e)}")
    
    def receive_udp(self):
        """Receive UDP"""
        video_buffer = b''
        
        while self.ethernet_connected and self.running:
            try:
                data, addr = self.receive_socket.recvfrom(262144)  # Increased buffer!
                
                if data[:4] == b'VID:':
                    if self.video_screen_enabled:
                        video_data = data[4:]
                        video_buffer += video_data
                        
                        try:
                            nparr = np.frombuffer(video_buffer, np.uint8)
                            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                            if img is not None:
                                try:
                                    self.video_queue.put_nowait(img)
                                except queue.Full:
                                    try:
                                        self.video_queue.get_nowait()
                                        self.video_queue.put_nowait(img)
                                    except:
                                        pass
                                video_buffer = b''
                        except:
                            pass
                else:
                    if self.debug_screen_enabled:
                        try:
                            msg = data.decode('utf-8')
                            self.debug_queue.put_nowait(msg)
                        except:
                            pass
                    
            except socket.timeout:
                continue
            except Exception as e:
                if self.ethernet_connected:
                    self.log(f"✗ Receive error: {str(e)}")
                time.sleep(0.1)
    
    def toggle_video_screen(self):
        """Toggle video screen"""
        if not self.video_screen_enabled:
            try:
                cv2.namedWindow('Video Screen', cv2.WINDOW_NORMAL)
                cv2.resizeWindow('Video Screen', 640, 480)
                
                black = np.zeros((480, 640, 3), dtype=np.uint8)
                cv2.putText(black, "Waiting for video...", (150, 240),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                cv2.imshow('Video Screen', black)
                cv2.waitKey(1)
                
                self.video_window = True
                self.video_screen_enabled = True
                self.video_button.config(text="Close Video", bg='#f44336')
                self.log("✓ Video screen opened")
            except Exception as e:
                self.log(f"✗ Video error: {str(e)}")
                messagebox.showerror("Error", str(e))
        else:
            self.video_screen_enabled = False
            self.video_window = None
            try:
                cv2.destroyWindow('Video Screen')
            except:
                pass
            self.video_button.config(text="Video Screen", bg='#FF9800')
            self.log("✓ Video screen closed")
    
    def toggle_debug_screen(self):
        """Toggle debug screen"""
        if not self.debug_screen_enabled:
            self.create_debug_window()
            self.debug_screen_enabled = True
            self.debug_button.config(text="Close Debug", bg='#f44336')
            self.log("✓ Debug screen opened")
        else:
            self.debug_screen_enabled = False
            if self.debug_window:
                self.debug_window.destroy()
                self.debug_window = None
            self.debug_button.config(text="Debug Screen", bg='#9C27B0')
            self.log("✓ Debug screen closed")
    
    def create_debug_window(self):
        """Create debug window"""
        self.debug_window = Toplevel(self.root)
        self.debug_window.title("Debug Messages")
        self.debug_window.geometry("600x400")
        self.debug_window.configure(bg='#1e1e1e')
        
        Label(self.debug_window, text="Received Messages", 
              font=("Arial", 14, "bold"), bg='#1e1e1e', fg='white').pack(pady=10)
        
        self.debug_text = scrolledtext.ScrolledText(self.debug_window, 
                                                    bg='#0d0d0d', fg='#00ff00',
                                                    font=("Courier", 10))
        self.debug_text.pack(pady=10, padx=10, fill=BOTH, expand=True)
        
        self.debug_window.protocol("WM_DELETE_WINDOW", self.toggle_debug_screen)
    
    def on_closing(self):
        """Cleanup"""
        self.running = False
        
        if self.joystick_connected:
            self.toggle_joystick()
        
        if self.keyboard_enabled:
            self.toggle_keyboard()
        
        if self.camera_enabled:
            self.toggle_camera()
        
        if self.ethernet_connected:
            self.toggle_ethernet()
        
        if self.video_screen_enabled:
            try:
                cv2.destroyAllWindows()
            except:
                pass
        
        time.sleep(0.2)
        self.root.destroy()

if __name__ == "__main__":
    print("="*60)
    print("🎮 JOYSTICK/KEYBOARD + CAMERA CONTROL")
    print("="*60)
    print("Features:")
    print("  ✓ Joystick control (priority)")
    print("  ✓ Keyboard control (backup)")
    print("  ✓ PC Camera streaming")
    print("  ✓ Receive video/debug data")
    print("="*60 + "\n")
    
    root = Tk()
    app = JoystickUDPApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()