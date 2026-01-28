"""
OPENCV VIDEO WINDOW TEST
Run this to check if OpenCV can create windows on your system
"""

import cv2
import numpy as np
import time

print("=" * 60)
print("OPENCV WINDOW TEST")
print("=" * 60)
print()

# Test 1: Check if opencv is installed
print("Test 1: Checking if OpenCV is installed...")
try:
    print(f"✓ OpenCV version: {cv2.__version__}")
except Exception as e:
    print(f"✗ ERROR: OpenCV not found: {e}")
    print("Install with: pip install opencv-python")
    exit()

print()

# Test 2: Try to create a window
print("Test 2: Creating a test window...")
try:
    cv2.namedWindow('Test Window', cv2.WINDOW_NORMAL)
    print("✓ Window created successfully")
except Exception as e:
    print(f"✗ ERROR creating window: {e}")
    exit()

print()

# Test 3: Try to display an image
print("Test 3: Displaying a test image...")
print("Look for a window with colorful bars!")
print()

try:
    # Create a colorful test pattern
    for i in range(10):  # Show for 10 seconds
        # Create test image
        img = np.zeros((480, 640, 3), dtype=np.uint8)
        
        # Add colored bars
        img[0:160, :] = [0, 0, 255]    # Red
        img[160:320, :] = [0, 255, 0]  # Green
        img[320:480, :] = [255, 0, 0]  # Blue
        
        # Add text
        cv2.putText(img, f"OpenCV Test - Frame {i+1}/10", (150, 50),
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        cv2.putText(img, "If you see this, OpenCV works!", (120, 250),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
        cv2.putText(img, "Press 'q' to quit early", (180, 450),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 1)
        
        # Display
        cv2.imshow('Test Window', img)
        
        # Wait and check for key press
        key = cv2.waitKey(1000)  # Wait 1 second
        if key == ord('q'):
            print("Quit early by user")
            break
    
    print("✓ Image display successful!")
    
except Exception as e:
    print(f"✗ ERROR displaying image: {e}")
    cv2.destroyAllWindows()
    exit()

print()

# Test 4: Clean up
print("Test 4: Closing window...")
try:
    cv2.destroyAllWindows()
    print("✓ Window closed successfully")
except Exception as e:
    print(f"✗ ERROR closing window: {e}")

print()
print("=" * 60)
print("ALL TESTS PASSED! ✓")
print("=" * 60)
print()
print("OpenCV is working correctly on your system.")
print("Your video screen should work in the main application.")
print()
print("If the window didn't appear, possible issues:")
print("1. Window might be hidden behind other windows")
print("2. Display driver issues")
print("3. Remote desktop / VM limitations")
print()