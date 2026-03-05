# 🖐 Handy Media

A touchless media controller built with Python, MediaPipe, and OpenCV. Control your system volume, play/pause, and skip tracks using only hand gestures — no touching required.

![Python](https://img.shields.io/badge/Python-3.9%2B-blue)
![MediaPipe](https://img.shields.io/badge/MediaPipe-0.10%2B-green)
![OpenCV](https://img.shields.io/badge/OpenCV-4.10%2B-red)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)

---

## ✋ Gestures

| Gesture | Action | How to do it |
|---|---|---|
| **Pinch** | Volume control | Bring thumb and index finger together — distance controls the level |
| **Open hand** | Play / Pause | Open your hand with 4 fingers extended |
| **Point + swipe right** | Next track | Raise only your index finger and swipe right |
| **Point + swipe left** | Previous track | Raise only your index finger and swipe left |

---

## 📁 Project Structure

```
handy-media/
├── src/
│   ├── main.py                    # Entry point — main loop
│   ├── config.py                  # Global settings and thresholds
│   ├── core/
│   │   ├── hand_detector.py       # MediaPipe wrapper — detection and landmarks
│   │   └── gesture_recognizer.py  # Interprets landmarks → gesture
│   ├── controllers/
│   │   ├── volume_controller.py   # Cross-platform volume control
│   │   └── media_controller.py    # Play/pause/next/prev via system keys
│   ├── models/
│   │   └── hand_landmarker.task   # MediaPipe hand landmark model
│   └── ui/
│       └── overlay.py             # Visual feedback on the OpenCV window
├── requirements.txt
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites

- Python 3.9 or higher
- A webcam
- Windows, macOS, or Linux

### Installation

1. Clone the repository:
```bash
git clone https://github.com/your-username/handy-media.git
cd handy-media
```

2. Create and activate a virtual environment:
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Download the MediaPipe model and place it at `src/models/hand_landmarker.task`:
   - [Download from Google](https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task)
   - Or run the app once — it will download automatically on first launch.

### Run

```bash
python src/main.py
```

Press **Q** to quit.

---

## 📦 Dependencies

| Package | Purpose | Platform |
|---|---|---|
| `mediapipe` | Hand landmark detection | All |
| `opencv-python` | Camera capture and UI overlay | All |
| `pynput` | Media key simulation | All |
| `pycaw` | System volume control | Windows only |
| `pyobjc-framework-CoreAudio` | System volume control | macOS only |
| `pulsectl` | System volume control | Linux only |

Install all at once:
```bash
pip install -r requirements.txt
```

> `pip` automatically skips packages that don't apply to your operating system.

---

## 🖥️ Platform Notes

**Windows**
- May require an antivirus exception if running the compiled `.exe`
- Volume control uses the Windows Core Audio API via `pycaw`

**macOS**
- Camera and Accessibility permissions required
- Go to **System Preferences → Privacy** and allow Terminal (or the app) access

**Linux**
- User must be in the `video` group to access the camera:
```bash
sudo usermod -aG video $USER
```
- Volume control requires PulseAudio. PipeWire users may need `pipewire-pulse`

---

## ⚙️ Configuration

Key thresholds can be tuned in `src/core/gesture_recognizer.py`:

```python
_PINCH_THRESHOLD  = 0.07   # Max distance between fingers to trigger pinch
_SWIPE_MIN_DELTA  = 0.15   # Minimum hand movement to register a swipe
_SWIPE_MAX_SECONDS = 0.4   # Max time window for a swipe to be intentional
_DEBOUNCE_FRAMES  = 5      # Frames a gesture must hold before triggering
```

And in `src/controllers/volume_controller.py`:

```python
_SMOOTH_FACTOR = 0.15  # Volume interpolation speed (0.0 = slow, 1.0 = instant)
```

---

## 📐 How It Works

Each frame goes through this pipeline:

```
Webcam frame
     ↓
HandDetector        →  21 hand landmarks (x, y, z)
     ↓
GestureRecognizer   →  Gesture type + debounce + cooldown
     ↓
Controllers         →  Adjust volume / send media key
     ↓
Overlay             →  Draw skeleton, labels, volume bar
     ↓
cv2.imshow()        →  Display to screen
```

The system uses **normalized coordinates** (0.0–1.0) for gesture logic — making detection resolution-independent — and **pixel coordinates** only for drawing on screen.

Gesture reliability is ensured by two mechanisms:
- **Debounce**: a gesture must be detected for N consecutive frames before triggering
- **Cooldown**: after triggering, the same gesture is blocked for a set duration

---

## 🏗️ Building an Executable

Requires PyInstaller:
```bash
pip install pyinstaller
pyinstaller handy-media.spec
```

The executable will be generated in `dist/`. Note that executables are platform-specific — build on Windows for `.exe`, on macOS for a `.app`, and on Linux for a Unix binary.

---

## 📄 License

MIT License — feel free to use, modify, and distribute.