import socket
import time
import cv2
import numpy as np
import sys

"""
WEBCAM UDP SENDER
This program captures video from your PC's webcam and sends it via UDP
Use this to test real camera video with your main application
"""

# Configuration
SEND_IP = "127.0.0.1"  # localhost for testing (change to your robot's IP for real use)
VIDEO_PORT = 5001      # Port your main app is listening on
FPS = 30               # Frames per second
JPEG_QUALITY = 80      # JPEG compression quality (1-100, higher = better quality)

def list_cameras():
    """List available cameras"""
    print("\n" + "="*60)
    print("DETECTING CAMERAS...")
    print("="*60)
    
    available_cameras = []
    for i in range(10):  # Check first 10 camera indices
        cap = cv2.VideoCapture(i)
        if cap.isOpened():
            ret, frame = cap.read()
            if ret:
                available_cameras.append(i)
                print(f"✓ Camera {i} found - Resolution: {int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))}x{int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))}")
            cap.release()
    
    if not available_cameras:
        print("✗ No cameras found!")
        return None
    
    print("="*60)
    return available_cameras

def send_webcam_video(camera_index=0):
    """Send webcam video via UDP"""
    
    # Create socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    
    # Open webcam
    print(f"\nOpening camera {camera_index}...")
    cap = cv2.VideoCapture(camera_index)
    
    if not cap.isOpened():
        print(f"✗ ERROR: Could not open camera {camera_index}")
        return
    
    # Set camera properties
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_FPS, FPS)
    
    actual_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    actual_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    print("="*60)
    print("WEBCAM UDP SENDER - STARTED")
    print("="*60)
    print(f"Camera: {camera_index}")
    print(f"Resolution: {actual_width}x{actual_height}")
    print(f"Target FPS: {FPS}")
    print(f"JPEG Quality: {JPEG_QUALITY}")
    print(f"Sending to: {SEND_IP}:{VIDEO_PORT}")
    print("="*60)
    print("Press 'q' to quit")
    print("Press 's' to show preview window")
    print("="*60 + "\n")
    
    frame_count = 0
    show_preview = False
    start_time = time.time()
    last_fps_time = start_time
    fps_counter = 0
    current_fps = 0
    
    try:
        while True:
            # Capture frame
            ret, frame = cap.read()
            
            if not ret:
                print("✗ Failed to grab frame")
                break
            
            # Add overlay information
            overlay_frame = frame.copy()
            cv2.putText(overlay_frame, f"Frame: {frame_count}", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(overlay_frame, f"FPS: {current_fps:.1f}", (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(overlay_frame, f"Time: {time.strftime('%H:%M:%S')}", (10, 90),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
            cv2.putText(overlay_frame, f"Camera {camera_index}", (10, 120),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            # Encode frame as JPEG
            encode_param = [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY]
            _, buffer = cv2.imencode('.jpg', overlay_frame, encode_param)
            
            # Add video marker (same format as test sender)
            video_data = b'VID:' + buffer.tobytes()
            
            # Send UDP packet
            sock.sendto(video_data, (SEND_IP, VIDEO_PORT))
            
            # Calculate FPS
            fps_counter += 1
            current_time = time.time()
            if current_time - last_fps_time >= 1.0:
                current_fps = fps_counter / (current_time - last_fps_time)
                fps_counter = 0
                last_fps_time = current_time
            
            # Print status every 30 frames
            if frame_count % 30 == 0:
                elapsed = time.time() - start_time
                print(f"[{time.strftime('%H:%M:%S')}] Frame {frame_count:5d} | "
                      f"Size: {len(video_data):6d} bytes | "
                      f"FPS: {current_fps:5.1f} | "
                      f"Runtime: {elapsed:.1f}s")
            
            # Show preview if enabled
            if show_preview:
                cv2.imshow('Webcam Preview (Press Q to close)', overlay_frame)
            
            # Handle keyboard input
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                print("\n✓ Quit requested")
                break
            elif key == ord('s'):
                show_preview = not show_preview
                if show_preview:
                    print("\n✓ Preview window enabled")
                    cv2.namedWindow('Webcam Preview (Press Q to close)', cv2.WINDOW_NORMAL)
                else:
                    print("\n✓ Preview window disabled")
                    cv2.destroyAllWindows()
            
            frame_count += 1
            
            # Control frame rate
            time.sleep(1.0 / FPS)
            
    except KeyboardInterrupt:
        print("\n\n✓ Stopped by user (Ctrl+C)")
    except Exception as e:
        print(f"\n✗ ERROR: {str(e)}")
    finally:
        # Cleanup
        print("\n" + "="*60)
        print("SHUTTING DOWN...")
        print("="*60)
        elapsed = time.time() - start_time
        print(f"Total frames sent: {frame_count}")
        print(f"Total runtime: {elapsed:.1f} seconds")
        if elapsed > 0:
            print(f"Average FPS: {frame_count/elapsed:.1f}")
        print("="*60)
        
        cap.release()
        cv2.destroyAllWindows()
        sock.close()
        print("✓ Cleanup complete")

def main():
    """Main function"""
    print("\n" + "="*60)
    print("WEBCAM UDP SENDER")
    print("="*60)
    
    # List available cameras
    cameras = list_cameras()
    
    if cameras is None or len(cameras) == 0:
        print("\n✗ No cameras detected!")
        print("\nTroubleshooting:")
        print("1. Make sure your webcam is connected")
        print("2. Check if other applications are using the camera")
        print("3. Try unplugging and replugging your webcam")
        print("4. Restart your computer")
        return
    
    # Select camera
    if len(cameras) == 1:
        camera_index = cameras[0]
        print(f"\n✓ Using camera {camera_index}")
    else:
        print(f"\nMultiple cameras found: {cameras}")
        try:
            camera_index = int(input("Enter camera index to use: ").strip())
            if camera_index not in cameras:
                print(f"✗ Invalid camera index. Using camera {cameras[0]}")
                camera_index = cameras[0]
        except:
            camera_index = cameras[0]
            print(f"✗ Invalid input. Using camera {camera_index}")
    
    # Start sending
    send_webcam_video(camera_index)

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n✗ FATAL ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        input("\nPress Enter to exit...")