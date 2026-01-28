import socket
import time
import cv2
import numpy as np

"""
TEST UDP SENDER
This program simulates sending video and debug data to your main application
Use this to test if your application is receiving data correctly
"""

# Configuration
SEND_IP = "127.0.0.1"  # localhost for testing
VIDEO_PORT = 5001      # Port your main app is listening on
DEBUG_PORT = 5001      # Same port, different data format

def send_test_video():
    """Send test video frames"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    
    print(f"Sending test video to {SEND_IP}:{VIDEO_PORT}")
    print("Press Ctrl+C to stop")
    
    frame_count = 0
    
    try:
        while True:
            # Create a test frame (colorful pattern)
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            
            # Create animated pattern
            offset = frame_count % 255
            frame[:, :, 0] = (np.arange(640) + offset) % 255  # Blue channel
            frame[:, :, 1] = (np.arange(480).reshape(-1, 1) + offset) % 255  # Green channel
            frame[:, :, 2] = ((np.arange(640) + np.arange(480).reshape(-1, 1)) + offset) % 255  # Red channel
            
            # Add text
            cv2.putText(frame, f"Test Frame {frame_count}", (50, 50), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            cv2.putText(frame, f"Time: {time.strftime('%H:%M:%S')}", (50, 100), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
            
            # Encode frame as JPEG
            _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
            
            # Add video marker
            video_data = b'VID:' + buffer.tobytes()
            
            # Send video packet
            sock.sendto(video_data, (SEND_IP, VIDEO_PORT))
            
            print(f"Sent frame {frame_count} ({len(video_data)} bytes)")
            
            frame_count += 1
            time.sleep(0.033)  # ~30 FPS
            
    except KeyboardInterrupt:
        print("\nStopped sending video")
    finally:
        sock.close()

def send_test_debug_data():
    """Send test debug messages"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    
    print(f"Sending test debug data to {SEND_IP}:{DEBUG_PORT}")
    print("Press Ctrl+C to stop")
    
    message_count = 0
    
    try:
        while True:
            # Create test debug message
            messages = [
                f"Debug message #{message_count}",
                f"Temperature: {20 + (message_count % 15)}°C",
                f"Pressure: {1013 + (message_count % 50)} hPa",
                f"Status: System operational",
                f"Uptime: {message_count * 2} seconds"
            ]
            
            for msg in messages:
                sock.sendto(msg.encode('utf-8'), (SEND_IP, DEBUG_PORT))
                print(f"Sent: {msg}")
                time.sleep(0.5)
            
            message_count += 1
            time.sleep(2)
            
    except KeyboardInterrupt:
        print("\nStopped sending debug data")
    finally:
        sock.close()

def send_combined_test():
    """Send both video and debug data"""
    import threading
    
    print("=" * 60)
    print("COMBINED TEST SENDER")
    print("=" * 60)
    print(f"Target IP: {SEND_IP}")
    print(f"Target Port: {VIDEO_PORT}")
    print("This will send both video frames and debug messages")
    print("Press Ctrl+C to stop")
    print("=" * 60)
    
    # Start video thread
    video_thread = threading.Thread(target=send_test_video, daemon=True)
    video_thread.start()
    
    # Small delay
    time.sleep(1)
    
    # Run debug in main thread
    send_test_debug_data()

if __name__ == "__main__":
    print("UDP Test Sender")
    print("=" * 60)
    print("Choose test mode:")
    print("1. Send test video only")
    print("2. Send debug data only")
    print("3. Send both (combined)")
    print("=" * 60)
    
    choice = input("Enter choice (1-3): ").strip()
    
    if choice == "1":
        send_test_video()
    elif choice == "2":
        send_test_debug_data()
    elif choice == "3":
        send_combined_test()
    else:
        print("Invalid choice!")