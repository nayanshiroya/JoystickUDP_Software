import pygame
import socket
import struct
import threading
import time
import cv2
import numpy as np
from tkinter import *
from tkinter import ttk, scrolledtext, messagebox
import json
import queue

class JoystickUDPApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Joystick to UDP Converter")
        self.root.geometry("900x700")
        self.root.configure(bg='#2b2b2b')
        
        # Connection states
        self.joystick_connected = False
        self.ethernet_connected = False
        self.video_screen_enabled = False
        self.debug_screen_enabled = False
        
        # Network settings
        self.udp_send_ip = "192.168.1.100"  # Change this to your target IP
        self.udp_send_port = 5000
        self.udp_receive_port = 5001
        
        # Sockets
        self.send_socket = None
        self.receive_socket = None
        
        # Joystick
        self.joystick = None
        pygame.init()
        pygame.joystick.init()
        
        # Threading control
        self.running = True
        self.receive_thread = None
        self.joystick_thread = None
        
        # Thread-safe queues for GUI updates
        self.video_queue = queue.Queue(maxsize=2)
        self.debug_queue = queue.Queue(maxsize=100)
        self.log_queue = queue.Queue(maxsize=100)
        
        # Video window
        self.video_window = None
        self.debug_window = None
        self.video_frame = None
        
        # Joystick logging control
        self.joystick_log_counter = 0
        
        self.setup_ui()
        
        # Start GUI update loop
        self.update_gui()
        
    def setup_ui(self):
        """Setup the main user interface"""
        # Title
        title = Label(self.root, text="Joystick to UDP Converter", 
                     font=("Arial", 20, "bold"), bg='#2b2b2b', fg='white')
        title.pack(pady=20)
        
        # Connection Frame
        conn_frame = Frame(self.root, bg='#3b3b3b', relief=RAISED, bd=2)
        conn_frame.pack(pady=10, padx=20, fill=X)
        
        Label(conn_frame, text="Connections", font=("Arial", 14, "bold"), 
              bg='#3b3b3b', fg='white').pack(pady=10)
        
        # USB/Joystick Connection Button
        self.usb_button = Button(conn_frame, text="Connect USB Joystick", 
                                 command=self.toggle_joystick,
                                 bg='#4CAF50', fg='white', font=("Arial", 12),
                                 width=20, height=2)
        self.usb_button.pack(pady=5)
        
        self.usb_status = Label(conn_frame, text="Status: Disconnected", 
                               bg='#3b3b3b', fg='#ff4444', font=("Arial", 10))
        self.usb_status.pack()
        
        # Ethernet Connection Button
        self.eth_button = Button(conn_frame, text="Connect Ethernet (UDP)", 
                                command=self.toggle_ethernet,
                                bg='#2196F3', fg='white', font=("Arial", 12),
                                width=20, height=2)
        self.eth_button.pack(pady=5)
        
        self.eth_status = Label(conn_frame, text="Status: Disconnected", 
                               bg='#3b3b3b', fg='#ff4444', font=("Arial", 10))
        self.eth_status.pack()
        
        # Network Settings Frame
        settings_frame = Frame(self.root, bg='#3b3b3b', relief=RAISED, bd=2)
        settings_frame.pack(pady=10, padx=20, fill=X)
        
        Label(settings_frame, text="Network Settings", font=("Arial", 12, "bold"),
              bg='#3b3b3b', fg='white').pack(pady=5)
        
        # IP and Port settings
        ip_frame = Frame(settings_frame, bg='#3b3b3b')
        ip_frame.pack(pady=5)
        
        Label(ip_frame, text="Send IP:", bg='#3b3b3b', fg='white').pack(side=LEFT, padx=5)
        self.ip_entry = Entry(ip_frame, width=15)
        self.ip_entry.insert(0, self.udp_send_ip)
        self.ip_entry.pack(side=LEFT, padx=5)
        
        Label(ip_frame, text="Send Port:", bg='#3b3b3b', fg='white').pack(side=LEFT, padx=5)
        self.send_port_entry = Entry(ip_frame, width=8)
        self.send_port_entry.insert(0, str(self.udp_send_port))
        self.send_port_entry.pack(side=LEFT, padx=5)
        
        Label(ip_frame, text="Receive Port:", bg='#3b3b3b', fg='white').pack(side=LEFT, padx=5)
        self.recv_port_entry = Entry(ip_frame, width=8)
        self.recv_port_entry.insert(0, str(self.udp_receive_port))
        self.recv_port_entry.pack(side=LEFT, padx=5)
        
        # Display Control Frame
        display_frame = Frame(self.root, bg='#3b3b3b', relief=RAISED, bd=2)
        display_frame.pack(pady=10, padx=20, fill=X)
        
        Label(display_frame, text="Display Controls", font=("Arial", 12, "bold"),
              bg='#3b3b3b', fg='white').pack(pady=5)
        
        # Video Screen Button
        self.video_button = Button(display_frame, text="Enable Video Screen", 
                                   command=self.toggle_video_screen,
                                   bg='#FF9800', fg='white', font=("Arial", 11),
                                   width=20, height=2)
        self.video_button.pack(pady=5)
        
        # Debug Screen Button
        self.debug_button = Button(display_frame, text="Enable Debug Screen", 
                                   command=self.toggle_debug_screen,
                                   bg='#9C27B0', fg='white', font=("Arial", 11),
                                   width=20, height=2)
        self.debug_button.pack(pady=5)
        
        # Status Display
        status_frame = Frame(self.root, bg='#3b3b3b', relief=RAISED, bd=2)
        status_frame.pack(pady=10, padx=20, fill=BOTH, expand=True)
        
        Label(status_frame, text="Activity Log", font=("Arial", 12, "bold"),
              bg='#3b3b3b', fg='white').pack(pady=5)
        
        self.log_text = scrolledtext.ScrolledText(status_frame, height=10, 
                                                  bg='#1e1e1e', fg='#00ff00',
                                                  font=("Courier", 9))
        self.log_text.pack(pady=5, padx=10, fill=BOTH, expand=True)
        
        self.log("Application started. Configure settings and connect devices.")
        self.log("CONSOLE LOGGING: Joystick data will be printed to terminal/console")
    
    def update_gui(self):
        """Periodically update GUI from queues (thread-safe)"""
        # Process log messages
        try:
            while True:
                message = self.log_queue.get_nowait()
                timestamp = time.strftime("%H:%M:%S")
                self.log_text.insert(END, f"[{timestamp}] {message}\n")
                self.log_text.see(END)
        except queue.Empty:
            pass
        
        # Process debug messages
        if self.debug_screen_enabled and self.debug_window and hasattr(self, 'debug_text'):
            try:
                while True:
                    message = self.debug_queue.get_nowait()
                    timestamp = time.strftime("%H:%M:%S")
                    self.debug_text.insert(END, f"[{timestamp}] {message}\n")
                    self.debug_text.see(END)
            except queue.Empty:
                pass
        
        # Process video frames
        if self.video_screen_enabled and self.video_window:
            try:
                frame = self.video_queue.get_nowait()
                if frame is not None:
                    cv2.imshow('Video Screen', frame)
                    cv2.waitKey(1)
            except queue.Empty:
                pass
        
        # Schedule next update (every 33ms = ~30 FPS)
        self.root.after(33, self.update_gui)
        
    def log(self, message):
        """Add message to log (thread-safe)"""
        try:
            self.log_queue.put_nowait(message)
        except queue.Full:
            pass  # Drop message if queue is full
        
    def toggle_joystick(self):
        """Connect/disconnect joystick"""
        if not self.joystick_connected:
            # Try to connect
            if pygame.joystick.get_count() == 0:
                messagebox.showerror("Error", "No joystick detected! Please connect a joystick/controller.")
                self.log("ERROR: No joystick found")
                return
            
            self.joystick = pygame.joystick.Joystick(0)
            self.joystick.init()
            self.joystick_connected = True
            
            self.usb_button.config(text="Disconnect USB Joystick", bg='#f44336')
            self.usb_status.config(text=f"Status: Connected - {self.joystick.get_name()}", fg='#44ff44')
            self.log(f"Joystick connected: {self.joystick.get_name()}")
            
            # Console message
            print("\n" + "="*60)
            print("JOYSTICK CONNECTED")
            print("="*60)
            print(f"Device: {self.joystick.get_name()}")
            print(f"Axes: {self.joystick.get_numaxes()}")
            print(f"Buttons: {self.joystick.get_numbuttons()}")
            print(f"Hats: {self.joystick.get_numhats()}")
            print("="*60)
            print("Joystick data will be printed below...")
            print("="*60 + "\n")
            
            # Start joystick reading thread
            self.joystick_thread = threading.Thread(target=self.read_joystick, daemon=True)
            self.joystick_thread.start()
        else:
            # Disconnect
            self.joystick_connected = False
            if self.joystick:
                self.joystick.quit()
            self.joystick = None
            
            self.usb_button.config(text="Connect USB Joystick", bg='#4CAF50')
            self.usb_status.config(text="Status: Disconnected", fg='#ff4444')
            self.log("Joystick disconnected")
            
            # Console message
            print("\n" + "="*60)
            print("JOYSTICK DISCONNECTED")
            print("="*60 + "\n")
    
    def toggle_ethernet(self):
        """Connect/disconnect ethernet (UDP)"""
        if not self.ethernet_connected:
            try:
                # Update settings from entries
                self.udp_send_ip = self.ip_entry.get()
                self.udp_send_port = int(self.send_port_entry.get())
                self.udp_receive_port = int(self.recv_port_entry.get())
                
                # Create send socket
                self.send_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                
                # Create receive socket
                self.receive_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                self.receive_socket.bind(('0.0.0.0', self.udp_receive_port))
                self.receive_socket.settimeout(1.0)
                
                self.ethernet_connected = True
                
                self.eth_button.config(text="Disconnect Ethernet", bg='#f44336')
                self.eth_status.config(text=f"Status: Connected - Port {self.udp_receive_port}", fg='#44ff44')
                self.log(f"Ethernet connected. Listening on port {self.udp_receive_port}")
                self.log(f"Sending to {self.udp_send_ip}:{self.udp_send_port}")
                
                # Console message
                print("\n" + "="*60)
                print("ETHERNET (UDP) CONNECTED")
                print("="*60)
                print(f"SENDING to: {self.udp_send_ip}:{self.udp_send_port}")
                print(f"RECEIVING on: 0.0.0.0:{self.udp_receive_port}")
                print("="*60 + "\n")
                
                # Start receive thread
                self.receive_thread = threading.Thread(target=self.receive_udp, daemon=True)
                self.receive_thread.start()
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to connect ethernet: {str(e)}")
                self.log(f"ERROR: Ethernet connection failed - {str(e)}")
        else:
            # Disconnect
            self.ethernet_connected = False
            if self.send_socket:
                self.send_socket.close()
            if self.receive_socket:
                self.receive_socket.close()
            
            self.eth_button.config(text="Connect Ethernet (UDP)", bg='#2196F3')
            self.eth_status.config(text="Status: Disconnected", fg='#ff4444')
            self.log("Ethernet disconnected")
            
            # Console message
            print("\n" + "="*60)
            print("ETHERNET DISCONNECTED")
            print("="*60 + "\n")
    
    def read_joystick(self):
        """Read joystick data and send via UDP"""
        while self.joystick_connected and self.running:
            try:
                pygame.event.pump()
                
                # Read all joystick data
                joystick_data = {
                    'axes': [],
                    'buttons': [],
                    'hats': []
                }
                
                # Read axes (analog sticks)
                for i in range(self.joystick.get_numaxes()):
                    joystick_data['axes'].append(round(self.joystick.get_axis(i), 3))
                
                # Read buttons
                for i in range(self.joystick.get_numbuttons()):
                    joystick_data['buttons'].append(self.joystick.get_button(i))
                
                # Read hats (d-pad)
                for i in range(self.joystick.get_numhats()):
                    joystick_data['hats'].append(self.joystick.get_hat(i))
                
                # Send via UDP if ethernet is connected
                if self.ethernet_connected and self.send_socket:
                    json_data = json.dumps(joystick_data)
                    self.send_socket.sendto(json_data.encode(), 
                                           (self.udp_send_ip, self.udp_send_port))
                    
                    # CONSOLE LOGGING - Print every 10th packet (to avoid spam)
                    self.joystick_log_counter += 1
                    if self.joystick_log_counter % 10 == 0:
                        print(f"[{time.strftime('%H:%M:%S')}] SENT JOYSTICK DATA → {self.udp_send_ip}:{self.udp_send_port}")
                        print(f"  Axes: {joystick_data['axes']}")
                        print(f"  Buttons: {joystick_data['buttons']}")
                        print(f"  Hats: {joystick_data['hats']}")
                        print(f"  Packet size: {len(json_data)} bytes")
                        print()
                
                time.sleep(0.02)  # 50Hz update rate
                
            except Exception as e:
                self.log(f"ERROR reading joystick: {str(e)}")
                print(f"✗ ERROR reading joystick: {str(e)}")
                time.sleep(0.1)
    
    def receive_udp(self):
        """Receive UDP data"""
        video_buffer = b''
        
        while self.ethernet_connected and self.running:
            try:
                data, addr = self.receive_socket.recvfrom(65535)
                
                # Check if this is video data (starts with specific marker)
                if data[:4] == b'VID:':
                    # Video packet
                    if self.video_screen_enabled:
                        # Extract video data
                        video_data = data[4:]
                        video_buffer += video_data
                        
                        # Try to decode frame
                        try:
                            nparr = np.frombuffer(video_buffer, np.uint8)
                            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                            if img is not None:
                                # Put frame in queue for GUI thread
                                try:
                                    self.video_queue.put_nowait(img)
                                except queue.Full:
                                    # Remove old frame and add new one
                                    try:
                                        self.video_queue.get_nowait()
                                        self.video_queue.put_nowait(img)
                                    except:
                                        pass
                                video_buffer = b''  # Clear buffer after successful decode
                        except:
                            pass
                else:
                    # Debug data
                    if self.debug_screen_enabled:
                        try:
                            message = data.decode('utf-8')
                            try:
                                self.debug_queue.put_nowait(message)
                            except queue.Full:
                                pass  # Drop message if queue full
                        except:
                            message = f"Binary data: {len(data)} bytes"
                            try:
                                self.debug_queue.put_nowait(message)
                            except queue.Full:
                                pass
                    
                    # Console logging for received data
                    print(f"[{time.strftime('%H:%M:%S')}] RECEIVED DATA ← {addr[0]}:{addr[1]} | Size: {len(data)} bytes")
                    try:
                        decoded = data.decode('utf-8')
                        print(f"  Content: {decoded[:100]}")  # Print first 100 chars
                    except:
                        print(f"  Content: [Binary data]")
                    print()
                    
                    self.log(f"Received {len(data)} bytes from {addr[0]}:{addr[1]}")
                    
            except socket.timeout:
                continue
            except Exception as e:
                if self.ethernet_connected:
                    self.log(f"ERROR receiving data: {str(e)}")
                time.sleep(0.1)
    
    def toggle_video_screen(self):
        """Enable/disable video screen"""
        if not self.video_screen_enabled:
            try:
                self.log("Creating video screen...")
                self.log(f"OpenCV version: {cv2.__version__}")
                
                # Create window immediately
                cv2.namedWindow('Video Screen', cv2.WINDOW_NORMAL)
                self.log("✓ Window created")
                
                cv2.resizeWindow('Video Screen', 640, 480)
                self.log("✓ Window resized")
                
                # Show initial waiting frame
                black_frame = np.zeros((480, 640, 3), dtype=np.uint8)
                cv2.putText(black_frame, "Waiting for video data...", (150, 240),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                cv2.putText(black_frame, "Make sure webcam sender is running", (100, 280),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
                cv2.imshow('Video Screen', black_frame)
                self.log("✓ Frame displayed")
                
                cv2.waitKey(1)
                self.log("✓ Window updated")
                
                self.video_window = True
                self.video_screen_enabled = True
                self.video_button.config(text="Disable Video Screen", bg='#f44336')
                self.log("✓✓✓ Video screen opened successfully!")
                self.log("Look for a window titled 'Video Screen'")
                
                # Console message
                print("\n" + "="*60)
                print("VIDEO SCREEN ENABLED")
                print("="*60 + "\n")
                
            except Exception as e:
                self.log(f"✗✗✗ ERROR creating video window: {str(e)}")
                print(f"✗ ERROR creating video window: {str(e)}")
                messagebox.showerror("Video Screen Error", 
                                   f"Could not create video window:\n{str(e)}")
                self.video_screen_enabled = False
                self.video_window = None
        else:
            self.video_screen_enabled = False
            self.video_window = None
            try:
                cv2.destroyWindow('Video Screen')
                self.log("Video screen closed")
                print("\n" + "="*60)
                print("VIDEO SCREEN DISABLED")
                print("="*60 + "\n")
            except Exception as e:
                self.log(f"Error closing video window: {str(e)}")
            self.video_button.config(text="Enable Video Screen", bg='#FF9800')
    
    def toggle_debug_screen(self):
        """Enable/disable debug screen"""
        if not self.debug_screen_enabled:
            self.create_debug_window()
            self.debug_screen_enabled = True
            self.debug_button.config(text="Disable Debug Screen", bg='#f44336')
            self.log("Debug screen enabled")
            
            # Console message
            print("\n" + "="*60)
            print("DEBUG SCREEN ENABLED")
            print("="*60 + "\n")
        else:
            self.debug_screen_enabled = False
            if self.debug_window:
                self.debug_window.destroy()
                self.debug_window = None
            self.debug_button.config(text="Enable Debug Screen", bg='#9C27B0')
            self.log("Debug screen disabled")
            
            # Console message
            print("\n" + "="*60)
            print("DEBUG SCREEN DISABLED")
            print("="*60 + "\n")
    
    def create_debug_window(self):
        """Create debug window"""
        self.debug_window = Toplevel(self.root)
        self.debug_window.title("Debug Screen - UDP Data")
        self.debug_window.geometry("600x400")
        self.debug_window.configure(bg='#1e1e1e')
        
        Label(self.debug_window, text="Received UDP Data", 
              font=("Arial", 14, "bold"), bg='#1e1e1e', fg='white').pack(pady=10)
        
        self.debug_text = scrolledtext.ScrolledText(self.debug_window, 
                                                    bg='#0d0d0d', fg='#00ff00',
                                                    font=("Courier", 10))
        self.debug_text.pack(pady=10, padx=10, fill=BOTH, expand=True)
        
        self.debug_window.protocol("WM_DELETE_WINDOW", self.toggle_debug_screen)
    
    def on_closing(self):
        """Cleanup on application close"""
        self.running = False
        
        if self.joystick_connected:
            self.toggle_joystick()
        
        if self.ethernet_connected:
            self.toggle_ethernet()
        
        if self.video_screen_enabled:
            try:
                cv2.destroyAllWindows()
            except:
                pass
        
        # Clear queues
        for q in [self.video_queue, self.debug_queue, self.log_queue]:
            try:
                while not q.empty():
                    q.get_nowait()
            except:
                pass
        
        # Small delay to let threads finish
        time.sleep(0.2)
        
        print("\n" + "="*60)
        print("APPLICATION CLOSED")
        print("="*60 + "\n")
        
        self.root.destroy()

if __name__ == "__main__":
    print("\n" + "="*60)
    print("JOYSTICK TO UDP CONVERTER")
    print("="*60)
    print("This console will show:")
    print("  ✓ Joystick data being SENT (outgoing)")
    print("  ✓ UDP data being RECEIVED (incoming)")
    print("  ✓ Connection status changes")
    print("="*60 + "\n")
    
    root = Tk()
    app = JoystickUDPApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()