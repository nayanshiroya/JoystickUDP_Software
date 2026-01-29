# Joystick UDP Controller

A Windows application that sends joystick input via UDP to control remote devices (robots, drones, etc.).

## Features

- **Joystick Control** - Connect USB/Bluetooth gamepads (PS4, Xbox, etc.)
- **Video Receiver** - Display incoming video from remote device
- **Telemetry Display** - Show debug/sensor data from remote device

## Installation

```bash
pip install pygame opencv-python numpy
```

## Usage

```bash
python joystick_udp_app.py
```

## Building from Source (Create .exe)

To create a standalone executable:

1. Install PyInstaller:
   ```bash
   pip install pyinstaller
   ```

2. Run Build Command:
   ```bash
   pyinstaller --noconsole --onefile --name "JoystickController" joystick_udp_app.py
   ```

3. The output file will be in the `dist/` folder.

## Network Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| IP | 192.168.1.100 | Remote device IP |
| Send Port | 5000 | Port device listens on |
| Receive Port | 5001 | Port PC listens on |

## Data Format

### Joystick Data (PC → Device)
```json
{
  "axes": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
  "buttons": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
  "hats": [[0, 0]]
}
```

### Video Data (Device → PC)
```
Prefix: b'VID:'
Format: JPEG encoded bytes
Example: b'VID:' + jpeg_bytes
```

### Telemetry (Device → PC)
```
Format: UTF-8 text
Example: "Battery: 90%"
```


## Files

- `joystick_udp_app.py` - Main application
- `video_stream_sender.py` - Video streaming utility for testing
