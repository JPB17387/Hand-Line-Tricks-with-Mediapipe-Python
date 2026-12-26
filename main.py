import sys

missing_packages = []
try:
    import cv2
except ModuleNotFoundError:
    cv2 = None
    missing_packages.append('opencv-python')

try:
    import mediapipe as mp
except ModuleNotFoundError:
    mp = None
    missing_packages.append('mediapipe')

try:
    from mediapipe.tasks import python
    from mediapipe.tasks.python import vision
except Exception:
    python = None
    vision = None
    if mp is None:
        pass
    else:
        print('Error importing MediaPipe tasks. Ensure MediaPipe is installed and compatible with your Python version.')
        sys.exit(1)

try:
    import numpy as np
except ModuleNotFoundError:
    np = None
    missing_packages.append('numpy')

import math
import time
import tkinter as tk
from tkinter import ttk
import threading
import random
import os

if sys.platform == "win32":
    try:
        import winsound
    except ModuleNotFoundError:
        winsound = None
else:
    winsound = None

# Optional WebSocket broadcaster for remote 3D control
try:
    import ws_server
except Exception:
    ws_server = None

# Holographic 3D object engine (real rotation matrices + perspective projection)
try:
    import hologram3d
except Exception:
    hologram3d = None

if missing_packages:
    print('Missing required Python package(s):', ', '.join(missing_packages))
    print('Install them using: pip install -r requirements.txt')
    print('If using a virtual environment, activate it first and make sure the correct interpreter is selected.')
    sys.exit(1)

# Indices corresponding to MediaPipe Hand landmarks
FINGER_TIPS = [4, 8, 12, 16, 20]     # THUMB_TIP, INDEX_FINGER_TIP, etc.
FINGER_JOINTS = [3, 7, 11, 15, 19]   # THUMB_IP, INDEX_FINGER_DIP, etc.

# Internal skeletal connections within a single hand
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),      # Thumb
    (0, 5), (5, 6), (6, 7), (7, 8),      # Index
    (5, 9), (9, 10), (10, 11), (11, 12), # Middle
    (9, 13), (13, 14), (14, 15), (15, 16), # Ring
    (13, 17), (17, 18), (18, 19), (19, 20), # Pinky
    (0, 17)                              # Palm base
]

# Palm-related landmark indices used to suppress palm lines when hologram/zoom active
PALM_INDICES = {0, 1, 5, 9, 13, 17}

EFFECT_NAMES = {
    0: "Standard Glow",
    1: "Inversion Portal",
    2: "Energy Pulse",
    3: "Motion Ghost Trail",
    4: "Particle Shower",
    5: "Ripple Distortion",
    6: "Thermal Vision",
    7: "Particle Orbit",
    8: "Digital Rain Aura",
    9: "Goku Power Core",
    10: "Peace Sign Vanish"
}

CAM_TONES = ("natural", "dim")

CAM_QUALITY_PRESETS = {
    "performance": {"width": 640, "height": 360, "label": "Performance"},
    "hd": {"width": 1280, "height": 720, "label": "HD"},
    "high": {"width": 1920, "height": 1080, "label": "High Quality"},
    "4k": {"width": 3840, "height": 2160, "label": "4K"},
}
CAM_QUALITY_ORDER = ["performance", "hd", "high", "4k"]

_DIM_LUT = np.clip(
    ((np.arange(256, dtype=np.float32) / 255.0) ** 1.35) * 0.42 * 255.0, 0, 255
).astype(np.uint8)
_NATURAL_RECOVERY_LUT = np.clip(
    ((np.arange(256, dtype=np.float32) / 255.0) ** 0.86) * 255.0, 0, 255
).astype(np.uint8)

WRITE_COLORS = [
    ("CYAN", (255, 225, 60)),
    ("AMBER", (40, 185, 255)),
    ("GREEN", (90, 255, 110)),
    ("MAGENTA", (235, 80, 255)),
    ("WHITE", (250, 250, 255)),
    ("CRIMSON", (75, 65, 255)),
]
WRITE_SIZES = ("S", "M", "L")
WRITE_SIZE_RADII = {"S": 2, "M": 4, "L": 8}
WRITE_WEIGHTS = ("LIGHT", "MED", "BOLD")
WRITE_WEIGHT_PARAMS = {
    "LIGHT": {"alpha": 0.55, "core": 0.45},
    "MED":   {"alpha": 0.80, "core": 0.72},
    "BOLD":  {"alpha": 0.96, "core": 1.00},
}
WRITE_TYPES = ("solid", "continuous", "grooved", "dash")
WRITE_ERASER_SIZES = ("S", "M", "L")
WRITE_ERASER_RADII = {"S": 18, "M": 34, "L": 54}
MAX_WRITE_STROKES = 120
MAX_WRITE_POINTS_PER_STROKE = 400
MAX_TOTAL_WRITE_POINTS = 6000

def choose_camera():
    selected_camera = [0]
    
    root = tk.Tk()
    root.title("Antigravity - Select Camera")
    root.geometry("380x350")
    root.configure(bg="#121214")
    root.eval('tk::PlaceWindow . center')
    
    # Custom dark styling
    style = ttk.Style(root)
    style.theme_use('clam')
    style.configure(".", background="#121214", foreground="#FFFFFF")
    style.configure("TLabel", background="#121214", foreground="#E4E4E7", font=("Segoe UI", 11))
    style.configure("Title.TLabel", background="#121214", foreground="#6366F1", font=("Segoe UI", 14, "bold"))
    style.configure("TFrame", background="#121214")
    style.configure("TButton", background="#312E81", foreground="#FFFFFF", borderwidth=0, focuscolor="none", font=("Segoe UI", 10, "bold"))
    style.map("TButton", 
              background=[("active", "#4338CA"), ("pressed", "#3730A3")],
              foreground=[("active", "#FFFFFF")])
    
    lbl_title = ttk.Label(root, text="Hand Tricks Launcher", style="Title.TLabel")
    lbl_title.pack(pady=(25, 10))
    
    lbl = ttk.Label(root, text="Scanning for available cameras...", font=("Segoe UI", 10))
    lbl.pack(pady=10)
    
    btn_frame = ttk.Frame(root)
    btn_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=10)
    
    def on_select(idx):
        selected_camera[0] = idx
        root.destroy()
        
    def scan_cams():
        available = []
        for i in range(5):
            cap = cv2.VideoCapture(i)
            if cap.isOpened():
                ret, _ = cap.read()
                if ret:
                    available.append(i)
                cap.release()
            else:
                cap.release()
        root.after(0, build_ui, available)
        
    def build_ui(available):
        lbl.config(text="Select the camera to use:")
        if not available:
            lbl.config(text="No cameras found! Trying default (Camera 0)...")
            btn = ttk.Button(btn_frame, text="Continue (Camera 0)", command=lambda: on_select(0))
            btn.pack(pady=10, fill=tk.X)
            return
            
        for idx in available:
            name = f"Camera {idx}"
            if idx == 0:
                name += " (Built-in Camera)"
            else:
                name += " (Webcam / External)"
            btn = ttk.Button(btn_frame, text=name, command=lambda i=idx: on_select(i))
            btn.pack(pady=5, fill=tk.X)
            
    threading.Thread(target=scan_cams, daemon=True).start()
    root.protocol("WM_DELETE_WINDOW", lambda: on_select(0))
    root.mainloop()
    return selected_camera[0]

def get_dynamic_color(distance, max_distance=1000):
    clipped_dist = max(0, min(distance, max_distance))
    hue = int(140 - (clipped_dist / max_distance) * 110)
    hue = max(0, min(hue, 179))
    
    hsv_color = np.uint8([[[hue, 255, 255]]])
    bgr_color = cv2.cvtColor(hsv_color, cv2.COLOR_HSV2BGR)
    
    color = bgr_color[0][0]
    return (int(color[0]), int(color[1]), int(color[2]))

def draw_hud_corners(img, pt1, pt2, color, thickness=2, length=15):
    x1, y1 = pt1
    x2, y2 = pt2
    thickness = max(1, thickness)
    # Top-left corner
    cv2.line(img, (x1, y1), (x1 + length, y1), color, thickness)
    cv2.line(img, (x1, y1), (x1, y1 + length), color, thickness)
    # Top-right corner
    cv2.line(img, (x2, y1), (x2 - length, y1), color, thickness)
    cv2.line(img, (x2, y1), (x2, y1 + length), color, thickness)
    # Bottom-left corner
    cv2.line(img, (x1, y2), (x1 + length, y2), color, thickness)
    cv2.line(img, (x1, y2), (x1, y2 - length), color, thickness)
    # Bottom-right corner
    cv2.line(img, (x2, y2), (x2 - length, y2), color, thickness)
    cv2.line(img, (x2, y2), (x2, y2 - length), color, thickness)

def draw_lightning(img, pt1, pt2, color, thickness=1, segments=5, displace=12):
    x1, y1 = pt1
    x2, y2 = pt2
    dx = x2 - x1
    dy = y2 - y1
    dist = math.hypot(dx, dy)
    if dist < 5:
        return
        
    points = [pt1]
    nx = -dy / dist
    ny = dx / dist
    
    for i in range(1, segments):
        t = i / segments
        px = x1 + dx * t
        py = y1 + dy * t
        
        disp = np.random.uniform(-displace, displace)
        px += nx * disp
        py += ny * disp
        
        points.append((int(px), int(py)))
        
    points.append(pt2)
    
    for i in range(len(points) - 1):
        cv2.line(img, points[i], points[i+1], color, thickness, cv2.LINE_AA)

class AppState:
    def __init__(self, w, h):
        self.active_effect = 0  # 0 to 10
        self.show_hud = True
        self.w = w
        self.h = h
        self.bg_frame = None
        self.vanish_alpha = 1.0
        self.is_vanished = False
        self.peace_sign_frames = 0
        self.peace_sign_latched = False
        self.vanish_target_alpha = 1.0
        self.capturing_bg = False
        self.bg_capture_started_at = 0.0
        self.bg_capture_last_tick = 0
        self.bg_capture_ready_until = 0.0
        self.dissolve_noise = None
        self.glow_mode = 0  # 0: Optimized, 1: Standard, 2: Off
        self.holo_quality = 1  # 0: Fast geometry, 1: Volumetric studio render
        self.fullscreen = False
        self.cam_tone = "natural"        # "natural" (default) or "dim"
        self.cam_quality = "performance"  # "performance", "hd", "high", "4k"
        self.requested_resolution = (w, h)
        self.actual_resolution = (w, h)
        self.tracking_resolution = (
            min(w, 640),
            h if w <= 640 else max(1, int(round(h * 640.0 / max(1, w)))),
        )
        
        # Interactive toggles
        # Keep the camera image natural by default.  Landmarks are still tracked,
        # they are simply not painted over the user's hand.
        self.hide_hand_lines = True   # Toggle with O when a landmark debug view is useful
        self.enable_cube = False      # Toggle holographic 3D object overlay ("Iron Man" mode)
        self.zoom_enabled = True      # Whether pinch zoom is active
        self.zoom_factor = 1.0        # Current smooth zoom factor (1.0 = normal)
        self.grabbed = False          # Whether the hologram is currently grabbed by hand
        self.grab_hand_idx = None     # Index of hand holding the hologram
        self.hover_near_holo = False  # Whether hand is near hologram and ready to grab
        
        # Active holographic 3D object. See hologram3d.MODEL_ORDER for full list (16 models).
        self.holo_model = 'rocket'
        self.cube = {
            'pos': (w // 2, h // 2),
            'size': max(50, min(w, h) // 5),
            'base_size': max(50, min(w, h) // 5),
            'angle': 0.0,
            'rot_x': 18.0,
            'rot_y': 35.0,
            'rot_z': 0.0,
            'scale': 1.0,
            'vel': {'x': 0.0, 'y': 0.0, 'rot_x': 0.0, 'rot_y': 0.0, 'rot_z': 0.0},
            'damping': 0.92,
            'snap_threshold': max(24, min(w, h) // 12),
            'snap_speed': 0.18,
            'auto_spin': True,        # Gentle ambient rotation when idle
            'is_placed': False,       # True once user moves and places the hologram
        }
        
        self.prev_grab_pos = None     # (x, y) of grabbing hand in previous frame
        self.prev_hand_pose = None    # 3D hand orientation (pitch, yaw, roll) in previous frame
        self.smoothed_hand_pose = None
        self.smoothed_rot_delta = {'x': 0.0, 'y': 0.0, 'z': 0.0}
        self.rot_deadzone_deg = 0.6
        self.pinch_grab_ratio = 0.28
        self.pinch_release_ratio = 0.38
        self.pinch_grab_debounce = 2
        self.pinch_release_debounce = 3
        self.pinch_grab_frames = 0
        self.pinch_release_frames = 0
        self.prev_index_pos = None    # Legacy fallback pointer
        self.holo_grab_span = None    # Baseline hand span for single-hand depth zoom
        self.holo_phase = 0.0         # Animation clock for the volumetric renderer
        
        # Touch UI button dwell counters: {btn_name: dwell_frames}
        self.touch_dwell = {}
        self.holo_ui_action = None

        # Air Pen & Eraser Write Mode state (independent of 3D HOLO)
        self.write_mode = False
        self.write_tool = "pen"          # "pen" or "erase"
        self.write_color_idx = 0         # Index into WRITE_COLORS
        self.write_size = "M"            # "S", "M", "L"
        self.write_weight = "MED"        # "LIGHT", "MED", "BOLD"
        self.write_type = "solid"        # "solid", "continuous", "grooved", "dash"
        self.write_eraser_size = "M"     # "S", "M", "L"
        self.write_strokes = []          # List of lightweight polyline stroke dicts
        self.write_active_stroke = None
        self.write_smoothed_pt = None    # EMA-smoothed normalized (x, y) pen point
        self.write_cursor = None         # {'mode': 'pen'|'erase_preview'|'erase_active', 'pos': (x, y), 'radius': int}
        
        self.ws_running = False
        self.ws_port = 8765
        
        # Velocity Tracking
        self.prev_wrists = {}  # {hand_idx: (x, y)}
        self.hand_velocities = {}  # {hand_idx: float}
        
        # Ghost Trail
        self.ghost_buffer = []
        
        # Particle System
        self.particles = []
        
        # Particle Orbit System
        self.orbit_particles = []
        
        # Digital Rain Aura Characters
        self.digital_chars = []
        
        # Goku Power Aura System
        self.goku_particles = []
        self.goku_sound_cooldown = 0
        
        # Capture & Record Flags
        self.trigger_capture = False
        self.trigger_record = False
        self.is_recording = False
        self.video_writer = None
        self.notification_text = ""
        self.notification_time = 0.0
        
        # Ripple Distortion Pre-allocated Maps
        self.map_x = None
        self.map_y = None
        self.init_ripple_maps(w, h)
        
    def init_ripple_maps(self, w, h):
        self.w = w
        self.h = h
        self.map_x = np.zeros((h, w), dtype=np.float32)
        self.map_y = np.zeros((h, w), dtype=np.float32)
        for y in range(h):
            self.map_x[y, :] = np.arange(w, dtype=np.float32)
        for x in range(w):
            self.map_y[:, x] = np.arange(h, dtype=np.float32)

    def set_notification(self, text):
        self.notification_text = text
        self.notification_time = time.time() + 2.0

    def set_background_frame(self, frame):
        self.bg_frame = frame.copy()
        noise_h = (self.h + 5) // 6
        noise_w = (self.w + 5) // 6
        coarse_noise = np.random.random((noise_h, noise_w)).astype(np.float32)
        self.dissolve_noise = cv2.resize(
            coarse_noise, (self.w, self.h), interpolation=cv2.INTER_NEAREST
        )

def vanish_button_bounds(state):
    return (10, state.h - 62, 110, state.h - 32)

def background_capture_button_bounds(state):
    return (120, state.h - 62, 220, state.h - 32)

def select_effect(state, effect_index):
    if effect_index not in EFFECT_NAMES:
        raise ValueError(f"Unknown effect index: {effect_index}")

    state.active_effect = effect_index
    if effect_index != 10:
        state.is_vanished = False
        state.vanish_alpha = 1.0
        state.vanish_target_alpha = 1.0
        state.peace_sign_frames = 0
        state.peace_sign_latched = False
    state.set_notification(f"Effect {effect_index}: {EFFECT_NAMES[effect_index]}")

def start_background_capture(state):
    if state.capturing_bg:
        return
    state.capturing_bg = True
    state.bg_capture_started_at = time.perf_counter()
    state.bg_capture_last_tick = 3
    state.bg_capture_ready_until = 0.0
    state.set_notification("Step out of frame - capturing clean background in 3 seconds")
    play_beep_async(850, 90)

def update_background_capture(state, frame, now=None):
    if not state.capturing_bg:
        return

    now = time.perf_counter() if now is None else now
    elapsed = max(0.0, now - state.bg_capture_started_at)
    if elapsed >= 3.0:
        state.set_background_frame(frame)
        state.capturing_bg = False
        state.bg_capture_last_tick = 0
        state.bg_capture_ready_until = now + 0.8
        state.set_notification("Clean background captured")
        play_beep_async(1200, 150)
        return

    countdown = 3 - int(elapsed)
    if countdown < state.bg_capture_last_tick:
        state.bg_capture_last_tick = countdown
        play_beep_async(850, 90)

def draw_background_capture_overlay(image, state, now=None):
    now = time.perf_counter() if now is None else now
    if state.capturing_bg:
        elapsed = max(0.0, now - state.bg_capture_started_at)
        countdown = max(1, 3 - int(elapsed))
        message = f"[ CAPTURING BACKGROUND IN {countdown}... ]"
    elif now < state.bg_capture_ready_until:
        message = "[ READY! ]"
    else:
        return

    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = 0.8
    thickness = 2
    (text_w, text_h), baseline = cv2.getTextSize(message, font, scale, thickness)
    x = max(10, (image.shape[1] - text_w) // 2)
    y = max(text_h + 20, image.shape[0] // 2)
    cv2.rectangle(image, (x - 14, y - text_h - 12),
                  (x + text_w + 14, y + baseline + 10), (18, 18, 25), -1)
    cv2.rectangle(image, (x - 14, y - text_h - 12),
                  (x + text_w + 14, y + baseline + 10), (180, 130, 255), 2)
    cv2.putText(image, message, (x, y), font, scale, (235, 220, 255),
                thickness, cv2.LINE_AA)

def track_hands(landmarks, prev_wrists, w, h):
    current_wrists = {}
    velocities = {}
    
    for i, hand in enumerate(landmarks):
        wx = int(hand[0].x * w)
        wy = int(hand[0].y * h)
        
        # Match with closest wrist from last frame
        best_id = None
        min_dist = float('inf')
        for prev_id, prev_loc in prev_wrists.items():
            dist = math.hypot(wx - prev_loc[0], wy - prev_loc[1])
            if dist < min_dist and dist < 180:
                min_dist = dist
                best_id = prev_id
                
        if best_id is not None:
            current_wrists[best_id] = (wx, wy)
            velocities[best_id] = min_dist
        else:
            new_id = i
            while new_id in current_wrists or new_id in prev_wrists:
                new_id += 1
            current_wrists[new_id] = (wx, wy)
            velocities[new_id] = 0.0
            
    return current_wrists, velocities

def draw_semi_transparent_rect(img, pt1, pt2, color, alpha):
    x1, y1 = max(0, pt1[0]), max(0, pt1[1])
    x2, y2 = min(img.shape[1], pt2[0]), min(img.shape[0], pt2[1])
    if x2 <= x1 or y2 <= y1:
        return
    sub_img = img[y1:y2, x1:x2]
    rect = np.zeros_like(sub_img)
    rect[:] = color
    blend = cv2.addWeighted(sub_img, 1.0 - alpha, rect, alpha, 0)
    img[y1:y2, x1:x2] = blend

def _draw_fallback_cube(canvas, center, size, rot_x_deg, rot_y_deg, color=(200, 180, 255)):
    """Simple faux 3D cube drawn using projected offsets. Only used if the
    hologram3d module failed to import."""
    cx, cy = center
    s = int(size)
    rx = math.radians(rot_x_deg)
    ry = math.radians(rot_y_deg)
    half = s // 2
    p1 = (cx - half, cy - half)
    p2 = (cx + half, cy - half)
    p3 = (cx + half, cy + half)
    p4 = (cx - half, cy + half)

    ox = int(math.sin(ry) * half * 0.6)
    oy = int(-math.sin(rx) * half * 0.45) - int(half * 0.25)

    q1 = (p1[0] + ox, p1[1] + oy)
    q2 = (p2[0] + ox, p2[1] + oy)
    q3 = (p3[0] + ox, p3[1] + oy)
    q4 = (p4[0] + ox, p4[1] + oy)

    faces = [(p1, p2, p3, p4), (q1, q2, q3, q4)]
    try:
        shadow = canvas.copy()
        sx = int(size * 0.9)
        sy = int(size * 0.45)
        cv2.ellipse(shadow, (cx, cy + int(size * 0.6)), (sx, sy), 0, 0, 360, (10, 10, 10), -1)
        cv2.GaussianBlur(shadow, (21, 21), 0, dst=shadow)
        cv2.addWeighted(shadow, 0.18, canvas, 0.82, 0, canvas)
    except Exception:
        pass

    try:
        overlay = canvas.copy()
        cv2.fillPoly(overlay, [np.array(faces[0], np.int32)], (int(color[0] * 0.45), int(color[1] * 0.45), int(color[2] * 0.45)))
        cv2.fillPoly(overlay, [np.array(faces[1], np.int32)], (min(255, int(color[0] * 0.9)), min(255, int(color[1] * 0.9)), min(255, int(color[2] * 0.9))))
        cv2.addWeighted(overlay, 0.28, canvas, 0.72, 0, canvas)
    except Exception:
        pass

    cv2.polylines(canvas, [np.array(faces[0], np.int32)], True, (40, 40, 45), 2, cv2.LINE_AA)
    cv2.polylines(canvas, [np.array(faces[1], np.int32)], True, (210, 210, 230), 2, cv2.LINE_AA)
    for pa, qa in zip(faces[0], faces[1]):
        cv2.line(canvas, pa, qa, (140, 130, 180), 2, cv2.LINE_AA)

def draw_hologram_object(canvas, model_key, center, size, rot_x_deg, rot_y_deg, rot_z_deg=0.0, grabbed=False, quality=1):
    """Render the current holographic 3D object with real 3-axis rotation,
    perspective projection, depth glow shading, and projector beam lines."""
    if hologram3d is not None:
        color = hologram3d.MODEL_COLORS.get(model_key)
        alpha_boost = 1.35 if grabbed else 1.0
        hologram3d.render_hologram(canvas, model_key, center, rot_x_deg, rot_y_deg, size,
                                    color=color, alpha_boost=alpha_boost, rot_z_deg=rot_z_deg,
                                    quality=quality)
    else:
        _draw_fallback_cube(canvas, center, size, rot_x_deg, rot_y_deg)

def pinch_distance(hand):
    """Compute distance between thumb tip (4) and index tip (8) in normalized coordinates."""
    if not hand or len(hand) <= 8:
        return None
    x1, y1 = hand[4].x, hand[4].y
    x2, y2 = hand[8].x, hand[8].y
    return math.hypot(x1 - x2, y1 - y2)

def pinch_ratio(hand, w=1.0, h=1.0):
    """Compute thumb-tip (4) to index-tip (8) distance normalized by palm scale (wrist 0 to middle-MCP 9)."""
    if not hand or len(hand) <= 9:
        return None
    palm_scale = math.hypot((hand[9].x - hand[0].x) * w, (hand[9].y - hand[0].y) * h)
    if palm_scale < 1e-4:
        return None
    tip_dist = math.hypot((hand[4].x - hand[8].x) * w, (hand[4].y - hand[8].y) * h)
    return tip_dist / palm_scale

def angle_delta_deg(cur_deg, prev_deg):
    """Return shortest signed angular delta in (-180, 180] degrees."""
    return ((cur_deg - prev_deg + 180.0) % 360.0) - 180.0

def reset_holo_grab_tracking(state):
    """Clear active grab smoothing and debounce state on release."""
    state.grabbed = False
    state.grab_hand_idx = None
    state.pinch_grab_frames = 0
    state.pinch_release_frames = 0
    state.prev_grab_pos = None
    state.prev_hand_pose = None
    state.smoothed_hand_pose = None
    state.smoothed_rot_delta = {'x': 0.0, 'y': 0.0, 'z': 0.0}
    state.holo_grab_span = None

def update_pinch_grab_state(state, hands):
    """Scale-normalized pinch hysteresis with frame debounce and hover detection.

    Returns (is_grabbed, active_hand, active_hand_idx, pinch_midpoint).
    """
    hx, hy = state.cube['pos']
    h_size = state.cube.get('size', 80)
    hit_radius = max(90, int(h_size * 1.35))

    state.hover_near_holo = False
    candidates = []
    for h_idx, hand in enumerate(hands):
        tx = int(hand[4].x * state.w)
        ty = int(hand[4].y * state.h)
        ix = int(hand[8].x * state.w)
        iy = int(hand[8].y * state.h)
        p_mid = ((tx + ix) // 2, (ty + iy) // 2)
        d_holo = math.hypot(p_mid[0] - hx, p_mid[1] - hy)
        if d_holo < hit_radius:
            state.hover_near_holo = True
        ratio = pinch_ratio(hand, state.w, state.h)
        candidates.append((h_idx, hand, p_mid, d_holo, ratio))

    if state.grabbed:
        held = None
        if state.grab_hand_idx is not None and state.grab_hand_idx < len(candidates):
            held = candidates[state.grab_hand_idx]
        if held is None and state.prev_grab_pos is not None and candidates:
            held = min(
                candidates,
                key=lambda item: math.hypot(
                    item[2][0] - state.prev_grab_pos[0],
                    item[2][1] - state.prev_grab_pos[1],
                ),
            )

        if held is not None and held[4] is not None and held[4] <= state.pinch_release_ratio:
            state.pinch_release_frames = 0
            state.grab_hand_idx = held[0]
            return True, held[1], held[0], held[2]

        state.pinch_release_frames += 1
        if state.pinch_release_frames < state.pinch_release_debounce:
            if held is not None:
                state.grab_hand_idx = held[0]
                return True, held[1], held[0], held[2]
            return True, None, state.grab_hand_idx, state.prev_grab_pos

        reset_holo_grab_tracking(state)
        return False, None, None, None

    # Not currently grabbed: require pinch below grab_ratio near hologram
    grab_candidate = None
    for item in candidates:
        _, _, _, d_holo, ratio = item
        if ratio is not None and ratio < state.pinch_grab_ratio and d_holo < hit_radius:
            grab_candidate = item
            break

    if grab_candidate is not None:
        state.pinch_grab_frames += 1
        if state.pinch_grab_frames >= state.pinch_grab_debounce:
            state.grabbed = True
            state.grab_hand_idx = grab_candidate[0]
            state.pinch_release_frames = 0
            return True, grab_candidate[1], grab_candidate[0], grab_candidate[2]
    else:
        state.pinch_grab_frames = 0

    return False, None, None, None

def smooth_rotation_step(state, dx, dy, active_hand):
    """Apply EMA smoothing, wrist spike clamping, and deadzone to hologram rotation."""
    scale_ref = 640.0 / max(1, state.w)
    raw_rx = dy * scale_ref * 0.55
    raw_ry = dx * scale_ref * 0.70
    raw_rz = 0.0

    cur_pitch, cur_yaw, cur_roll = estimate_hand_orientation(active_hand, state.w, state.h)
    if state.smoothed_hand_pose is None:
        state.smoothed_hand_pose = (cur_pitch, cur_yaw, cur_roll)
    else:
        sp, sy, sr = state.smoothed_hand_pose
        sp = sp + angle_delta_deg(cur_pitch, sp) * 0.45
        sy = sy + angle_delta_deg(cur_yaw, sy) * 0.45
        sr = sr + angle_delta_deg(cur_roll, sr) * 0.45
        state.smoothed_hand_pose = (sp, sy, sr)

    if state.prev_hand_pose is not None:
        dp = angle_delta_deg(state.smoothed_hand_pose[0], state.prev_hand_pose[0])
        dy_p = angle_delta_deg(state.smoothed_hand_pose[1], state.prev_hand_pose[1])
        dr = angle_delta_deg(state.smoothed_hand_pose[2], state.prev_hand_pose[2])

        # Reject wrap/tracking glitches (>60 deg) and clamp wrist spikes
        if abs(dp) < 60.0:
            raw_rx += max(-12.0, min(12.0, dp)) * 0.35
        if abs(dy_p) < 60.0:
            raw_ry += max(-12.0, min(12.0, dy_p)) * 0.35
        if abs(dr) < 60.0:
            raw_rz += max(-12.0, min(12.0, dr)) * 0.45
    state.prev_hand_pose = state.smoothed_hand_pose

    deadzone = state.rot_deadzone_deg
    applied = {}
    for axis, raw_val in (('x', raw_rx), ('y', raw_ry), ('z', raw_rz)):
        alpha = min(0.72, max(0.28, 0.28 + abs(raw_val) * 0.04))
        prev_s = state.smoothed_rot_delta.get(axis, 0.0)
        smoothed = prev_s * (1.0 - alpha) + raw_val * alpha
        state.smoothed_rot_delta[axis] = smoothed
        applied[axis] = 0.0 if abs(smoothed) < deadzone else smoothed

    # Keep rot_x and rot_y unbounded for continuous 360-degree spins
    state.cube['rot_x'] = state.cube.get('rot_x', 0.0) + applied['x']
    state.cube['rot_y'] = state.cube.get('rot_y', 0.0) + applied['y']
    state.cube['rot_z'] = state.cube.get('rot_z', 0.0) + applied['z']
    state.cube['vel']['rot_x'] = applied['x'] * 1.15
    state.cube['vel']['rot_y'] = applied['y'] * 1.15
    state.cube['vel']['rot_z'] = applied['z'] * 0.85

def apply_camera_tone(frame, cam_tone):
    """Render natural balanced webcam output or moody dim low-key backdrop."""
    if cam_tone == "dim":
        return cv2.LUT(frame, _DIM_LUT)
    # Natural mode: pass through balanced frame; gently lift shadows only if underexposed
    sample = frame[::16, ::16]
    if sample.size > 0 and float(np.mean(sample)) < 72.0:
        return cv2.LUT(frame, _NATURAL_RECOVERY_LUT)
    return frame

def apply_camera_quality_filter(frame, cam_quality):
    """Apply optional crispness/denoise polish for High Quality and 4K modes."""
    if cam_quality == "high":
        smooth = cv2.GaussianBlur(frame, (3, 3), 0.7)
        detail = cv2.GaussianBlur(smooth, (0, 0), 1.4)
        return cv2.addWeighted(smooth, 1.24, detail, -0.24, 0)
    if cam_quality == "4k":
        detail = cv2.GaussianBlur(frame, (0, 0), 1.2)
        return cv2.addWeighted(frame, 1.18, detail, -0.18, 0)
    return frame

def prepare_tracking_rgb(frame_bgr, max_width=640):
    """Build a downscaled RGB buffer for MediaPipe so high/4K capture stays responsive."""
    h, w = frame_bgr.shape[:2]
    if w > max_width:
        scale = max_width / float(w)
        track_w = max_width
        track_h = max(1, int(round(h * scale)))
        track_bgr = cv2.resize(frame_bgr, (track_w, track_h), interpolation=cv2.INTER_AREA)
    else:
        track_w, track_h = w, h
        track_bgr = frame_bgr
    return cv2.cvtColor(track_bgr, cv2.COLOR_BGR2RGB), track_w, track_h

def apply_camera_quality_preset(cap, camera_index, preset_key, state, window_name):
    """Switch camera capture preset with safe hardware resolution negotiation and fallback."""
    preset = CAM_QUALITY_PRESETS[preset_key]
    req_w, req_h = preset["width"], preset["height"]
    label = preset["label"]

    if state.is_recording:
        state.is_recording = False
        if state.video_writer:
            state.video_writer.release()
            state.video_writer = None
        play_rec_stop()

    cap.release()

    # Try requested resolution, then progressively safer fallbacks if driver rejects frames
    fallback_chain = [(req_w, req_h)]
    for cand in [(1920, 1080), (1280, 720), (640, 360)]:
        if cand[0] < req_w and cand not in fallback_chain:
            fallback_chain.append(cand)

    new_cap = None
    actual_w, actual_h = req_w, req_h
    for cand_w, cand_h in fallback_chain:
        attempt = cv2.VideoCapture(camera_index)
        if not attempt.isOpened():
            attempt.release()
            continue
        attempt.set(cv2.CAP_PROP_FRAME_WIDTH, cand_w)
        attempt.set(cv2.CAP_PROP_FRAME_HEIGHT, cand_h)
        attempt.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        got_w = int(attempt.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        got_h = int(attempt.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        test_frame = None
        for _ in range(5):
            ret, frm = attempt.read()
            if ret and frm is not None and frm.size > 0:
                test_frame = frm
                break
        if test_frame is not None:
            actual_h, actual_w = test_frame.shape[:2]
            new_cap = attempt
            break
        if got_w > 0 and got_h > 0:
            actual_w, actual_h = got_w, got_h
        attempt.release()

    if new_cap is None:
        new_cap = cv2.VideoCapture(camera_index)
        actual_w = int(new_cap.get(cv2.CAP_PROP_FRAME_WIDTH) or state.w)
        actual_h = int(new_cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or state.h)

    state.cam_quality = preset_key
    state.requested_resolution = (req_w, req_h)
    state.actual_resolution = (actual_w, actual_h)
    state.w = actual_w
    state.h = actual_h
    state.init_ripple_maps(actual_w, actual_h)
    if state.bg_frame is not None:
        state.set_background_frame(
            cv2.resize(state.bg_frame, (actual_w, actual_h), interpolation=cv2.INTER_LINEAR)
        )
    state.ghost_buffer.clear()
    state.particles.clear()
    state.orbit_particles.clear()
    state.digital_chars.clear()
    state.goku_particles.clear()
    cv2.setMouseCallback(window_name, mouse_callback, state)

    if (actual_w, actual_h) != (req_w, req_h):
        state.set_notification(f"{label}: fallback {actual_w}x{actual_h}")
    else:
        state.set_notification(f"Quality: {label} ({actual_w}x{actual_h})")
    return new_cap, actual_w, actual_h

def estimate_hand_orientation(hand, w, h):
    """Estimate 3D orientation (pitch, yaw, roll) in degrees from 21 MediaPipe hand landmarks."""
    if not hand or len(hand) < 18:
        return 0.0, 0.0, 0.0
    
    # 0: Wrist, 5: Index MCP, 9: Middle MCP, 17: Pinky MCP
    p0 = np.array([hand[0].x * w, hand[0].y * h, getattr(hand[0], 'z', 0.0) * w], dtype=np.float32)
    p5 = np.array([hand[5].x * w, hand[5].y * h, getattr(hand[5], 'z', 0.0) * w], dtype=np.float32)
    p9 = np.array([hand[9].x * w, hand[9].y * h, getattr(hand[9], 'z', 0.0) * w], dtype=np.float32)
    p17 = np.array([hand[17].x * w, hand[17].y * h, getattr(hand[17], 'z', 0.0) * w], dtype=np.float32)
    
    v_length = p9 - p0
    v_width = p17 - p5
    
    pitch_deg = math.degrees(math.atan2(v_length[1], -v_length[2] if abs(v_length[2]) > 1e-3 else -1.0))
    yaw_deg = math.degrees(math.atan2(v_length[0], -v_length[2] if abs(v_length[2]) > 1e-3 else -1.0))
    roll_deg = math.degrees(math.atan2(v_width[1], v_width[0]))
    
    return pitch_deg, yaw_deg, roll_deg

def is_open_palm(hand):
    """Check if hand is an open flat palm (all 5 fingertips extended outwards)."""
    if not hand or len(hand) < 21:
        return False
    # Check if finger tips are farther from wrist than joint IP/DIP
    wx, wy = hand[0].x, hand[0].y
    for tip_idx, joint_idx in zip([8, 12, 16, 20], [6, 10, 14, 18]):
        d_tip = math.hypot(hand[tip_idx].x - wx, hand[tip_idx].y - wy)
        d_joint = math.hypot(hand[joint_idx].x - wx, hand[joint_idx].y - wy)
        if d_tip < d_joint * 1.15:
            return False
    return True

def detect_air_pen_gesture(hand):
    """Return True when index (8) is extended while middle (12), ring (16), and pinky (20) are curled."""
    if not hand or len(hand) < 21:
        return False

    def dist(a, b):
        return math.hypot(hand[a].x - hand[b].x, hand[a].y - hand[b].y)

    palm_len = dist(0, 9)
    if palm_len < 1e-4:
        return False

    index_extended = dist(0, 8) > dist(0, 6) * 1.12
    middle_curled = dist(0, 12) < dist(0, 10) * 1.08
    ring_curled = dist(0, 16) < dist(0, 14) * 1.08
    pinky_curled = dist(0, 20) < dist(0, 18) * 1.08
    return index_extended and middle_curled and ring_curled and pinky_curled

def detect_fist_gesture(hand):
    """Return True when all four fingers (index through pinky) are curled into a fist."""
    if not hand or len(hand) < 21:
        return False

    def dist(a, b):
        return math.hypot(hand[a].x - hand[b].x, hand[a].y - hand[b].y)

    if dist(0, 9) < 1e-4:
        return False

    return all(dist(0, tip) < dist(0, pip) * 1.08 for tip, pip in ((8, 6), (12, 10), (16, 14), (20, 18)))

def finish_active_write_stroke(state):
    """Commit the active air-pen stroke into persisted strokes and break continuity."""
    if state.write_active_stroke is not None:
        if len(state.write_active_stroke['points']) >= 2:
            state.write_strokes.append(state.write_active_stroke)
            _trim_write_history(state)
        state.write_active_stroke = None
    state.write_smoothed_pt = None

def _trim_write_history(state):
    """Cap persisted stroke count and total point count for modest hardware."""
    while len(state.write_strokes) > MAX_WRITE_STROKES:
        state.write_strokes.pop(0)
    total_pts = sum(len(s['points']) for s in state.write_strokes)
    while total_pts > MAX_TOTAL_WRITE_POINTS and state.write_strokes:
        removed = state.write_strokes.pop(0)
        total_pts -= len(removed['points'])

def append_write_point(state, nx, ny):
    """Append a smoothed normalized point to the active stroke, capping per-stroke size."""
    nx = max(0.0, min(1.0, float(nx)))
    ny = max(0.0, min(1.0, float(ny)))
    if state.write_smoothed_pt is None:
        sx, sy = nx, ny
    else:
        sx = state.write_smoothed_pt[0] * 0.45 + nx * 0.55
        sy = state.write_smoothed_pt[1] * 0.45 + ny * 0.55
    state.write_smoothed_pt = (sx, sy)

    if state.write_active_stroke is None:
        _, color_bgr = WRITE_COLORS[state.write_color_idx]
        state.write_active_stroke = {
            'points': [(sx, sy)],
            'color': color_bgr,
            'size': state.write_size,
            'weight': state.write_weight,
            'type': state.write_type,
        }
        return

    pts = state.write_active_stroke['points']
    last_x, last_y = pts[-1]
    if math.hypot((sx - last_x) * state.w, (sy - last_y) * state.h) < 2.5:
        return

    pts.append((sx, sy))
    if len(pts) >= MAX_WRITE_POINTS_PER_STROKE:
        tail = pts[-1]
        finish_active_write_stroke(state)
        state.write_smoothed_pt = tail
        _, color_bgr = WRITE_COLORS[state.write_color_idx]
        state.write_active_stroke = {
            'points': [tail],
            'color': color_bgr,
            'size': state.write_size,
            'weight': state.write_weight,
            'type': state.write_type,
        }

def _dist_sq_point_to_segment(px, py, ax, ay, bx, by):
    """Return squared Euclidean distance from point (px, py) to segment (a, b)."""
    abx = bx - ax
    aby = by - ay
    ab_len_sq = abx * abx + aby * aby
    if ab_len_sq <= 1e-6:
        return (px - ax) ** 2 + (py - ay) ** 2
    t = max(0.0, min(1.0, ((px - ax) * abx + (py - ay) * aby) / ab_len_sq))
    proj_x = ax + t * abx
    proj_y = ay + t * aby
    return (px - proj_x) ** 2 + (py - proj_y) ** 2

def erase_strokes_at(state, cx, cy, radius_px):
    """Remove stroke segments intersecting the circular eraser and split cleanly."""
    finish_active_write_stroke(state)
    if not state.write_strokes:
        return False

    r_sq = float(radius_px * radius_px)
    w, h = max(1, state.w), max(1, state.h)
    new_strokes = []
    erased_any = False

    for stroke in state.write_strokes:
        pts = stroke['points']
        if len(pts) == 1:
            px, py = pts[0][0] * w, pts[0][1] * h
            if (px - cx) ** 2 + (py - cy) ** 2 > r_sq:
                new_strokes.append(stroke)
            else:
                erased_any = True
            continue

        current_run = []
        for i in range(len(pts) - 1):
            p1, p2 = pts[i], pts[i + 1]
            d_sq = _dist_sq_point_to_segment(
                cx, cy, p1[0] * w, p1[1] * h, p2[0] * w, p2[1] * h
            )
            if d_sq > r_sq:
                if not current_run:
                    current_run.append(p1)
                current_run.append(p2)
            else:
                erased_any = True
                if len(current_run) >= 2:
                    split_stroke = dict(stroke)
                    split_stroke['points'] = current_run
                    new_strokes.append(split_stroke)
                current_run = []

        if len(current_run) >= 2:
            split_stroke = dict(stroke)
            split_stroke['points'] = current_run
            new_strokes.append(split_stroke)

    if erased_any:
        state.write_strokes = new_strokes
        _trim_write_history(state)
    return erased_any

def write_eraser_radius_px(state):
    """Return circular eraser radius in pixels scaled cleanly for the active resolution."""
    base_r = WRITE_ERASER_RADII.get(state.write_eraser_size, 34)
    return max(10, int(round(base_r * max(1.0, state.w / 640.0))))

def write_hud_button_bounds(state):
    """Return ordered list of (btn_name, (x1, y1, x2, y2)) for the Write HUD Bar."""
    widths = [
        ('write_tool', 86),
        ('write_color', 82),
        ('write_size', 64),
        ('write_weight', 88),
        ('write_type', 116),
        ('write_eraser_size', 76),
        ('write_clear', 54),
    ]
    gap = 4
    total_w = sum(w for _, w in widths) + gap * (len(widths) - 1)
    x = max(8, (state.w - total_w) // 2)
    y1 = max(54, state.h - 100)
    y2 = y1 + 30
    buttons = []
    for name, bw in widths:
        buttons.append((name, (x, y1, x + bw, y2)))
        x += bw + gap
    return buttons

def handle_write_hud_action(state, btn_name):
    """Execute a Write HUD Bar button action cleanly across mouse and touch dwell."""
    if btn_name == 'write_tool':
        finish_active_write_stroke(state)
        state.write_tool = "erase" if state.write_tool == "pen" else "pen"
        state.set_notification(f"Write Tool: {state.write_tool.upper()}")
    elif btn_name == 'write_color':
        state.write_color_idx = (state.write_color_idx + 1) % len(WRITE_COLORS)
        cname, _ = WRITE_COLORS[state.write_color_idx]
        state.set_notification(f"Pen Color: {cname}")
    elif btn_name == 'write_size':
        idx = WRITE_SIZES.index(state.write_size)
        state.write_size = WRITE_SIZES[(idx + 1) % len(WRITE_SIZES)]
        state.set_notification(f"Pen Size: {state.write_size}")
    elif btn_name == 'write_weight':
        idx = WRITE_WEIGHTS.index(state.write_weight)
        state.write_weight = WRITE_WEIGHTS[(idx + 1) % len(WRITE_WEIGHTS)]
        state.set_notification(f"Pen Weight: {state.write_weight}")
    elif btn_name == 'write_type':
        idx = WRITE_TYPES.index(state.write_type)
        state.write_type = WRITE_TYPES[(idx + 1) % len(WRITE_TYPES)]
        state.set_notification(f"Stroke Type: {state.write_type.upper()}")
    elif btn_name == 'write_eraser_size':
        idx = WRITE_ERASER_SIZES.index(state.write_eraser_size)
        state.write_eraser_size = WRITE_ERASER_SIZES[(idx + 1) % len(WRITE_ERASER_SIZES)]
        state.set_notification(f"Eraser Size: {state.write_eraser_size}")
    elif btn_name == 'write_clear':
        state.write_strokes.clear()
        state.write_active_stroke = None
        state.write_smoothed_pt = None
        state.set_notification("Canvas Cleared")
    else:
        return False
    play_ui_click()
    return True

def _chaikin_smooth(pts, passes=1):
    """Apply Chaikin corner-cutting for smooth continuous ribbons."""
    cur = pts
    for _ in range(passes):
        if len(cur) < 3:
            break
        nxt = [cur[0]]
        for i in range(len(cur) - 1):
            ax, ay = cur[i]
            bx, by = cur[i + 1]
            nxt.append((0.75 * ax + 0.25 * bx, 0.75 * ay + 0.25 * by))
            nxt.append((0.25 * ax + 0.75 * bx, 0.25 * ay + 0.75 * by))
        nxt.append(cur[-1])
        cur = nxt
    return cur

def _draw_arc_length_dashes(img, pts, color, thickness, dash_len, gap_len):
    """Draw uniform arc-length spaced dashes along a polyline."""
    period = dash_len + gap_len
    acc = 0.0
    for i in range(len(pts) - 1):
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        seg_len = math.hypot(bx - ax, by - ay)
        if seg_len < 1e-4:
            continue
        pos = 0.0
        while pos < seg_len:
            phase = acc % period
            if phase < dash_len:
                take = min(seg_len - pos, dash_len - phase)
                t0 = pos / seg_len
                t1 = (pos + take) / seg_len
                p0 = (int(round(ax + (bx - ax) * t0)), int(round(ay + (by - ay) * t0)))
                p1 = (int(round(ax + (bx - ax) * t1)), int(round(ay + (by - ay) * t1)))
                cv2.line(img, p0, p1, color, thickness, cv2.LINE_AA)
            else:
                take = min(seg_len - pos, max(1e-3, period - phase))
            take = max(1e-3, take)
            pos += take
            acc += take

def render_write_strokes(img, state):
    """Composite persisted and active air-pen strokes onto img using tight ROI blending."""
    strokes = list(state.write_strokes)
    if state.write_active_stroke is not None and len(state.write_active_stroke['points']) >= 2:
        strokes.append(state.write_active_stroke)
    if not strokes:
        return

    h, w = img.shape[:2]
    scale_res = max(1.0, w / 640.0)

    for stroke in strokes:
        pts_norm = stroke['points']
        if len(pts_norm) < 2:
            continue

        base_r = WRITE_SIZE_RADII.get(stroke.get('size', 'M'), 4)
        thickness = max(2, int(round(base_r * 2 * scale_res)))
        w_params = WRITE_WEIGHT_PARAMS.get(stroke.get('weight', 'MED'), WRITE_WEIGHT_PARAMS['MED'])
        alpha = w_params['alpha']
        core_scale = w_params['core']
        color = stroke.get('color', (255, 225, 60))
        stype = stroke.get('type', 'solid')

        pts_px = [(p[0] * w, p[1] * h) for p in pts_norm]
        xs = [p[0] for p in pts_px]
        ys = [p[1] for p in pts_px]
        pad = thickness * 2 + 12
        x0 = max(0, int(math.floor(min(xs))) - pad)
        y0 = max(0, int(math.floor(min(ys))) - pad)
        x1 = min(w, int(math.ceil(max(xs))) + pad)
        y1 = min(h, int(math.ceil(max(ys))) + pad)
        if x1 <= x0 or y1 <= y0:
            continue

        local_pts = [(px - x0, py - y0) for px, py in pts_px]
        roi_orig = img[y0:y1, x0:x1]
        roi_draw = roi_orig.copy()
        core_color = (
            min(255, int(color[0] + (255 - color[0]) * core_scale * 0.7)),
            min(255, int(color[1] + (255 - color[1]) * core_scale * 0.7)),
            min(255, int(color[2] + (255 - color[2]) * core_scale * 0.7)),
        )

        if stype == 'solid':
            arr = np.array([(int(round(px)), int(round(py))) for px, py in local_pts], dtype=np.int32)
            cv2.polylines(roi_draw, [arr], False, color, thickness, cv2.LINE_AA)
            if core_scale > 0.55 and thickness >= 4:
                cv2.polylines(roi_draw, [arr], False, core_color, max(1, thickness // 3), cv2.LINE_AA)

        elif stype == 'continuous':
            smooth_pts = _chaikin_smooth(local_pts, passes=1)
            n_seg = max(1, len(smooth_pts) - 1)
            for i in range(n_seg):
                t = (i + 0.5) / n_seg
                taper = 0.65 + 0.35 * math.sin(math.pi * t)
                seg_w = max(2, int(round(thickness * taper)))
                p0 = (int(round(smooth_pts[i][0])), int(round(smooth_pts[i][1])))
                p1 = (int(round(smooth_pts[i + 1][0])), int(round(smooth_pts[i + 1][1])))
                cv2.line(roi_draw, p0, p1, color, seg_w, cv2.LINE_AA)
                if core_scale > 0.5 and seg_w >= 4:
                    cv2.line(roi_draw, p0, p1, core_color, max(1, seg_w // 2), cv2.LINE_AA)

        elif stype == 'grooved':
            arr = np.array([(int(round(px)), int(round(py))) for px, py in local_pts], dtype=np.int32)
            trench_w = thickness + max(6, thickness)
            bevel_w = thickness + 2
            channel_w = max(2, int(round(thickness * (0.35 + 0.25 * core_scale))))
            bevel_col = (int(color[0] * 0.45), int(color[1] * 0.45), int(color[2] * 0.45))
            cv2.polylines(roi_draw, [arr], False, (10, 12, 16), trench_w, cv2.LINE_AA)
            cv2.polylines(roi_draw, [arr], False, bevel_col, bevel_w, cv2.LINE_AA)
            cv2.polylines(roi_draw, [arr], False, core_color, channel_w, cv2.LINE_AA)

        elif stype == 'dash':
            dash_len = max(8.0, thickness * 3.0)
            gap_len = max(6.0, thickness * 2.2)
            _draw_arc_length_dashes(roi_draw, local_pts, color, thickness, dash_len, gap_len)
            if core_scale > 0.55 and thickness >= 4:
                _draw_arc_length_dashes(roi_draw, local_pts, core_color, max(1, thickness // 3), dash_len, gap_len)

        cv2.addWeighted(roi_draw, alpha, roi_orig, 1.0 - alpha, 0.0, dst=img[y0:y1, x0:x1])

def update_write_mode_interaction(state, hands, blocked_boxes):
    """Process Air Pen drawing and Eraser gestures while Write Mode is active."""
    state.write_cursor = None
    if not state.write_mode or not hands:
        finish_active_write_stroke(state)
        return

    hand = hands[0]
    fx = int(hand[8].x * state.w)
    fy = int(hand[8].y * state.h)
    over_hud = any(x1 <= fx <= x2 and y1 <= fy <= y2 for (x1, y1, x2, y2) in blocked_boxes)

    if state.write_tool == "erase":
        finish_active_write_stroke(state)
        r_px = write_eraser_radius_px(state)
        if over_hud:
            return
        if is_open_palm(hand):
            px, py = int(hand[9].x * state.w), int(hand[9].y * state.h)
            state.write_cursor = {'mode': 'erase_preview', 'pos': (px, py), 'radius': r_px}
            return
        ratio = pinch_ratio(hand, state.w, state.h)
        is_fist = detect_fist_gesture(hand)
        is_pinch = ratio is not None and ratio < 0.30
        if is_fist:
            cx, cy = int(hand[9].x * state.w), int(hand[9].y * state.h)
        else:
            cx, cy = fx, fy
        if detect_air_pen_gesture(hand) or is_pinch or is_fist:
            erase_strokes_at(state, cx, cy, r_px)
            state.write_cursor = {'mode': 'erase_active', 'pos': (cx, cy), 'radius': r_px}
        else:
            state.write_cursor = {'mode': 'erase_preview', 'pos': (cx, cy), 'radius': r_px}
        return

    # Pen tool active
    if over_hud:
        finish_active_write_stroke(state)
        return

    if detect_fist_gesture(hand):
        # Optional fist quick-erase while inside write_mode
        r_px = write_eraser_radius_px(state)
        cx, cy = int(hand[9].x * state.w), int(hand[9].y * state.h)
        erase_strokes_at(state, cx, cy, r_px)
        state.write_cursor = {'mode': 'erase_active', 'pos': (cx, cy), 'radius': r_px}
    elif detect_air_pen_gesture(hand):
        append_write_point(state, hand[8].x, hand[8].y)
        sx, sy = state.write_smoothed_pt
        state.write_cursor = {
            'mode': 'pen',
            'pos': (int(round(sx * state.w)), int(round(sy * state.h))),
            'radius': max(4, int(round(WRITE_SIZE_RADII[state.write_size] * max(1.0, state.w / 640.0)))),
        }
    else:
        finish_active_write_stroke(state)

def draw_write_hud_bar(img, state):
    """Render the dedicated Write Mode HUD Bar and active pen/eraser reticle."""
    if state.write_cursor is not None:
        c_mode = state.write_cursor['mode']
        cx, cy = state.write_cursor['pos']
        cr = state.write_cursor['radius']
        if c_mode == 'pen':
            _, pen_col = WRITE_COLORS[state.write_color_idx]
            cv2.circle(img, (cx, cy), cr + 3, (255, 255, 255), 1, cv2.LINE_AA)
            cv2.circle(img, (cx, cy), max(2, cr), pen_col, -1, cv2.LINE_AA)
        else:
            ring_col = (80, 120, 255) if c_mode == 'erase_active' else (220, 235, 255)
            ring_thick = 2 if c_mode == 'erase_active' else 1
            cv2.circle(img, (cx, cy), cr, ring_col, ring_thick, cv2.LINE_AA)
            cv2.circle(img, (cx, cy), 3, ring_col, -1, cv2.LINE_AA)
            cv2.putText(img, f"ERASE {state.write_eraser_size}", (cx - 28, max(16, cy - cr - 8)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.36, ring_col, 1, cv2.LINE_AA)

    if not state.write_mode:
        return

    color_name, color_bgr = WRITE_COLORS[state.write_color_idx]
    labels = {
        'write_tool': f"TOOL: {'ERASE' if state.write_tool == 'erase' else 'PEN'}",
        'write_color': f"  {color_name}",
        'write_size': f"SIZE: {state.write_size}",
        'write_weight': f"WT: {state.write_weight}",
        'write_type': f"TYPE: {state.write_type.upper()}",
        'write_eraser_size': f"ERASER: {state.write_eraser_size}",
        'write_clear': "CLEAR",
    }

    for btn_name, (x1, y1, x2, y2) in write_hud_button_bounds(state):
        if btn_name == 'write_tool':
            bg = (85, 45, 55) if state.write_tool == 'erase' else (35, 75, 90)
            border = (120, 150, 255) if state.write_tool == 'erase' else (120, 230, 255)
        elif btn_name == 'write_clear':
            bg = (55, 30, 35)
            border = (120, 100, 190)
        else:
            bg = (30, 32, 42)
            border = (120, 125, 150)

        draw_semi_transparent_rect(img, (x1, y1), (x2, y2), bg, 0.85)
        cv2.rectangle(img, (x1, y1), (x2, y2), border, 1, cv2.LINE_AA)

        dwell = state.touch_dwell.get(btn_name, 0)
        if dwell > 0:
            req = 20.0 if btn_name == 'write_clear' else 14.0
            frac = min(1.0, dwell / req)
            bar_x2 = x1 + max(2, int((x2 - x1) * frac))
            cv2.line(img, (x1 + 1, y2 - 2), (bar_x2 - 1, y2 - 2), (120, 240, 255), 2)

        if btn_name == 'write_color':
            cv2.circle(img, (x1 + 12, (y1 + y2) // 2), 5, color_bgr, -1, cv2.LINE_AA)
            cv2.circle(img, (x1 + 12, (y1 + y2) // 2), 5, (235, 235, 240), 1, cv2.LINE_AA)

        cv2.putText(img, labels[btn_name], (x1 + 6, y1 + 19),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.33, (235, 240, 250), 1, cv2.LINE_AA)

def detect_peace_sign(landmarks):
    """Return True for an extended index/middle V with ring and pinky curled."""
    if not landmarks or len(landmarks) < 21:
        return False

    def distance(first, second):
        return math.hypot(
            landmarks[first].x - landmarks[second].x,
            landmarks[first].y - landmarks[second].y,
        )

    palm_length = distance(0, 9)
    if palm_length < 1e-4:
        return False

    index_extended = distance(0, 8) > distance(0, 6) * 1.12
    middle_extended = distance(0, 12) > distance(0, 10) * 1.12
    fingers_separated = distance(8, 12) > palm_length * 0.18
    ring_folded = distance(13, 16) < distance(13, 14) * 1.1
    pinky_folded = distance(17, 20) < distance(17, 18) * 1.1

    return (
        index_extended
        and middle_extended
        and fingers_separated
        and ring_folded
        and pinky_folded
    )

def update_vanish_state(state, hands, delta_seconds):
    """Debounce the peace-sign toggle and advance the dissolve transition."""
    peace_sign_detected = any(detect_peace_sign(hand) for hand in hands)
    if peace_sign_detected:
        state.peace_sign_frames += 1
        if state.peace_sign_frames >= 8 and not state.peace_sign_latched:
            state.peace_sign_latched = True
            state.vanish_target_alpha = 1.0 - state.vanish_target_alpha
            state.set_notification(
                "Fading " + ("in" if state.vanish_target_alpha == 1.0 else "out")
            )
    else:
        state.peace_sign_frames = 0
        state.peace_sign_latched = False

    target_alpha = state.vanish_target_alpha
    transition_step = max(0.0, delta_seconds) / 1.5
    if state.vanish_alpha < target_alpha:
        state.vanish_alpha = min(target_alpha, state.vanish_alpha + transition_step)
    elif state.vanish_alpha > target_alpha:
        state.vanish_alpha = max(target_alpha, state.vanish_alpha - transition_step)
    if state.vanish_alpha == target_alpha:
        state.is_vanished = target_alpha == 0.0

def apply_vanish_effect(camera_frame, state):
    """Composite the live subject over a clean background with a pixel dissolve."""
    if state.bg_frame is None or state.dissolve_noise is None:
        return camera_frame
    if not state.is_vanished and state.vanish_alpha >= 1.0:
        return camera_frame

    difference = cv2.absdiff(camera_frame, state.bg_frame)
    difference_gray = cv2.cvtColor(difference, cv2.COLOR_BGR2GRAY)
    foreground = cv2.threshold(difference_gray, 24, 255, cv2.THRESH_BINARY)[1]
    kernel = np.ones((5, 5), dtype=np.uint8)
    foreground = cv2.morphologyEx(foreground, cv2.MORPH_CLOSE, kernel)
    foreground = cv2.dilate(foreground, np.ones((3, 3), dtype=np.uint8), iterations=1)

    visible_pixels = (foreground != 0) & (state.dissolve_noise <= state.vanish_alpha)
    composite = state.bg_frame.copy()
    composite[visible_pixels] = camera_frame[visible_pixels]
    return composite

# Sound Synthesizer Functions (native, background-threaded)
def play_beep_async(freq, duration):
    def play():
        try:
            if sys.platform == "win32" and winsound:
                winsound.Beep(freq, duration)
        except Exception:
            pass
    threading.Thread(target=play, daemon=True).start()

def play_shutter_sound():
    play_beep_async(1800, 60)

def play_rec_start():
    def play():
        try:
            if sys.platform == "win32" and winsound:
                winsound.Beep(880, 80)
                winsound.Beep(1100, 80)
        except Exception:
            pass
    threading.Thread(target=play, daemon=True).start()

def play_rec_stop():
    def play():
        try:
            if sys.platform == "win32" and winsound:
                winsound.Beep(1100, 80)
                winsound.Beep(880, 80)
        except Exception:
            pass
    threading.Thread(target=play, daemon=True).start()

def play_ui_click():
    play_beep_async(1250, 45)

def play_kamehameha_charge():
    def play():
        try:
            if sys.platform == "win32" and winsound:
                for f in range(120, 520, 15):
                    winsound.Beep(f, 15)
                for _ in range(3):
                    winsound.Beep(random.randint(550, 750), 30)
        except Exception:
            pass
    threading.Thread(target=play, daemon=True).start()

# Click callbacks for UI buttons
def mouse_callback(event, x, y, flags, param):
    state = param
    if event == cv2.EVENT_LBUTTONDOWN:
        bg_x1, bg_y1, bg_x2, bg_y2 = background_capture_button_bounds(state)
        if bg_x1 <= x <= bg_x2 and bg_y1 <= y <= bg_y2:
            start_background_capture(state)
            play_ui_click()
            return

        vanish_x1, vanish_y1, vanish_x2, vanish_y2 = vanish_button_bounds(state)
        if vanish_x1 <= x <= vanish_x2 and vanish_y1 <= y <= vanish_y2:
            select_effect(state, 10)
            play_ui_click()
            return

        if state.write_mode:
            for b_name, (bx1, by1, bx2, by2) in write_hud_button_bounds(state):
                if bx1 <= x <= bx2 and by1 <= y <= by2:
                    handle_write_hud_action(state, b_name)
                    return

        # Camera / Photo Button: [w - 110, 15] to [w - 65, 45]
        elif state.w - 110 <= x <= state.w - 65 and 15 <= y <= 45:
            state.trigger_capture = True
        # Recording / Video Button: [w - 55, 15] to [w - 10, 45]
        elif state.w - 55 <= x <= state.w - 10 and 15 <= y <= 45:
            state.trigger_record = True
        # Hologram Quick Bar Buttons (at top center/left)
        elif state.enable_cube:
            # Prev Model: [w//2 - 130, 15] to [w//2 - 80, 45]
            if state.w // 2 - 130 <= x <= state.w // 2 - 80 and 15 <= y <= 45:
                if hologram3d:
                    state.holo_model = hologram3d.prev_model(state.holo_model)
                    label = hologram3d.MODEL_LABELS.get(state.holo_model, state.holo_model)
                    state.set_notification(f"Hologram: {label}")
                    play_ui_click()
            # Next Model: [w//2 + 80, 15] to [w//2 + 130, 45]
            elif state.w // 2 + 80 <= x <= state.w // 2 + 130 and 15 <= y <= 45:
                if hologram3d:
                    state.holo_model = hologram3d.next_model(state.holo_model)
                    label = hologram3d.MODEL_LABELS.get(state.holo_model, state.holo_model)
                    state.set_notification(f"Hologram: {label}")
                    play_ui_click()
            # Recall / Reset Center: [w//2 + 140, 15] to [w//2 + 190, 45]
            elif state.w // 2 + 140 <= x <= state.w // 2 + 190 and 15 <= y <= 45:
                state.cube['pos'] = (state.w // 2, state.h // 2)
                state.cube['vel'] = {'x': 0.0, 'y': 0.0, 'rot_x': 0.0, 'rot_y': 0.0, 'rot_z': 0.0}
                state.cube['is_placed'] = False
                state.set_notification("Hologram Recalled & Centered")
                play_ui_click()
            # Auto-spin Toggle: [w//2 + 200, 15] to [w//2 + 250, 45]
            elif state.w // 2 + 200 <= x <= state.w // 2 + 250 and 15 <= y <= 45:
                state.cube['auto_spin'] = not state.cube.get('auto_spin', True)
                state.set_notification(f"Auto-Spin {'Enabled' if state.cube['auto_spin'] else 'Disabled'}")
                play_ui_click()
            # Toggle Hologram Off: [w//2 - 210, 15] to [w//2 - 140, 45]
            elif state.w // 2 - 210 <= x <= state.w // 2 - 140 and 15 <= y <= 45:
                state.enable_cube = False
                state.set_notification("3D Hologram Disabled")
                play_ui_click()
        else:
            # When Hologram is OFF, click [w//2 - 210, 15] to [w//2 - 140, 45] to turn ON!
            if state.w // 2 - 210 <= x <= state.w // 2 - 140 and 15 <= y <= 45:
                state.enable_cube = True
                label = hologram3d.MODEL_LABELS.get(state.holo_model, state.holo_model) if hologram3d else state.holo_model
                state.set_notification(f"3D Hologram ({label}) Enabled")
                play_ui_click()

    elif event == cv2.EVENT_MOUSEWHEEL and state.enable_cube:
        try:
            delta = cv2.getMouseWheelDelta(flags)
        except Exception:
            delta = flags
        factor = 1.08 if delta > 0 else (1 / 1.08)
        state.cube['scale'] = max(0.3, min(4.5, state.cube.get('scale', 1.0) * factor))

def main():
    camera_index = choose_camera()
    cap = cv2.VideoCapture(camera_index)
    
    # Start at 640x360 for high performance out of the box
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 360)
    # A one-frame queue prevents interaction from feeling "behind" on USB cameras.
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    # Let camera adjust and grab initial frame dimensions
    image = None
    for _ in range(5):
        success, frm = cap.read()
        if success and frm is not None and frm.size > 0:
            image = frm
    if image is None:
        print("Error: Unable to capture initial frame from camera.")
        cap.release()
        return

    h, w, _ = image.shape
    state = AppState(w, h)
    state.requested_resolution = (640, 360)
    state.actual_resolution = (w, h)
    state.set_background_frame(cv2.flip(image, 1))

    # Create folder for saving captures if it doesn't exist
    if not os.path.exists('captures'):
        os.makedirs('captures')

    window_name = 'MediaPipe Hand Tricks - Press Q to Exit'
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    cv2.setMouseCallback(window_name, mouse_callback, state)

    base_options = python.BaseOptions(model_asset_path='hand_landmarker.task')
    options = vision.HandLandmarkerOptions(
        base_options=base_options,
        num_hands=2,
        min_hand_detection_confidence=0.55,
        min_hand_presence_confidence=0.55,
        min_tracking_confidence=0.6,
        running_mode=vision.RunningMode.VIDEO
    )

    with vision.HandLandmarker.create_from_options(options) as landmarker:
        print("Starting camera... Controls:")
        print("  0-9   : Select visual effects 0 through 9")
        print("  X     : Select Effect 10 (Peace Sign Vanish)")
        print("  R / Shift+R : Cycle Camera Quality Preset (Performance / HD / High Quality / 4K)")
        print("  B     : Capture clean background (step out of frame for 3 seconds)")
        print("  G     : Toggle Glow Mode (Optimized / Standard / Off)")
        print("  T / Shift+G : Toggle Camera Brightness (Natural / Dim)")
        print("  Peace : Hold a Peace Sign for 8 frames to toggle Anime Vanish")
        print("  H     : Toggle Hologram Quality (Fast / Studio)")
        print("  D     : Toggle Diagnostic HUD")
        print("  F     : Toggle Fullscreen Window")
        print("  C     : Capture Image screenshot")
        print("  V     : Toggle Video Recording")
        print("  O     : Toggle hand outline/skeleton lines")
        print("  E     : Toggle Air Pen / Eraser Write Mode")
        print("  M     : Toggle 3D Hologram (100% Keyboard-Free: pinch to grab, move & place anywhere, 360° tilt & rotate, pull/pinch zoom)")
        print("  N     : Next 3D object (Shift+N: previous) - 16 sci-fi models available!")
        print("  P     : Toggle pinch-to-zoom (digital camera zoom)")
        print("  W     : Toggle WebSocket landmark broadcaster (port 8765)")
        print("  Q     : Quit")
        
        canvas = np.zeros((h, w, 3), dtype=np.uint8)
        
        fps_prev_time = time.time()
        fps_frame_count = 0
        current_fps = 0.0
        previous_frame_time = time.perf_counter()
        last_timestamp_ms = 0
        
        while cap.isOpened():
            success, image = cap.read()
            if not success:
                print("Ignoring empty camera frame.")
                break

            image = cv2.flip(image, 1)
            frame_time = time.perf_counter()
            delta_seconds = frame_time - previous_frame_time
            previous_frame_time = frame_time
            frame_h, frame_w, _ = image.shape
            
            # Re-initialize state sizes dynamically if camera resolution changes
            if frame_w != state.w or frame_h != state.h:
                resized_background = None
                if state.bg_frame is not None:
                    resized_background = cv2.resize(
                        state.bg_frame, (frame_w, frame_h), interpolation=cv2.INTER_LINEAR
                    )
                state.init_ripple_maps(frame_w, frame_h)
                state.actual_resolution = (frame_w, frame_h)
                if resized_background is not None:
                    state.set_background_frame(resized_background)
                canvas = np.zeros((frame_h, frame_w, 3), dtype=np.uint8)
                state.ghost_buffer.clear()
                state.particles.clear()
                state.orbit_particles.clear()
                state.digital_chars.clear()
                state.goku_particles.clear()
                if state.is_recording:
                    state.is_recording = False
                    if state.video_writer:
                        state.video_writer.release()
                        state.video_writer = None
                    state.set_notification("Record Stopped (Resolution Changed)")
                    play_rec_stop()

            update_background_capture(state, image)

            # Decouple MediaPipe tracking resolution (max 640px wide) before optional polish filters
            image_rgb, track_w, track_h = prepare_tracking_rgb(image, max_width=640)
            state.tracking_resolution = (track_w, track_h)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=image_rgb)

            image = apply_camera_quality_filter(image, state.cam_quality)
            canvas.fill(0)
            background = apply_camera_tone(image, state.cam_tone)
            
            now_ms = int(time.time() * 1000)
            timestamp_ms = max(last_timestamp_ms + 1, now_ms)
            last_timestamp_ms = timestamp_ms
            inference_start = time.perf_counter()
            results = landmarker.detect_for_video(mp_image, timestamp_ms)
            inference_time = (time.perf_counter() - inference_start) * 1000
            
            # Publish landmarks to WebSocket broadcaster (if running)
            try:
                if ws_server is not None and state.ws_running:
                    hands_data = []
                    if results.hand_landmarks:
                        for hand in results.hand_landmarks:
                            hand_list = []
                            for lm in hand:
                                hand_list.append({'x': float(lm.x), 'y': float(lm.y), 'z': float(getattr(lm, 'z', 0.0))})
                            hands_data.append(hand_list)
                    ws_server.latest_landmarks = hands_data
            except Exception:
                pass
            
            # Hand tracking and velocity calculations
            num_detected = len(results.hand_landmarks) if results.hand_landmarks else 0
            if results.hand_landmarks:
                state.prev_wrists, state.hand_velocities = track_hands(
                    results.hand_landmarks, state.prev_wrists, state.w, state.h
                )
            else:
                state.prev_wrists.clear()
                state.hand_velocities.clear()
                
            color = (130, 255, 120)  # default green
            hands_distance = 0.0
            
            if num_detected == 2:
                hand1 = results.hand_landmarks[0]
                hand2 = results.hand_landmarks[1]
                h1_wrist = (int(hand1[0].x * state.w), int(hand1[0].y * state.h))
                h2_wrist = (int(hand2[0].x * state.w), int(hand2[0].y * state.h))
                hands_distance = math.hypot(h1_wrist[0] - h2_wrist[0], h1_wrist[1] - h2_wrist[1])
                color = get_dynamic_color(hands_distance, max_distance=state.w * 0.7)
            elif num_detected == 1:
                color = get_dynamic_color(200, max_distance=state.w)

            if state.active_effect == 10:
                update_vanish_state(
                    state, results.hand_landmarks or [], delta_seconds
                )
                image = apply_vanish_effect(image, state)
                background = apply_camera_tone(image, state.cam_tone)
                
            effect_render_start = time.perf_counter()
            
            # --- EFFECT 1: Inversion Portal (Negative Box) ---
            if state.active_effect == 1 and results.hand_landmarks:
                pulse_thickness = max(1, int(2 + math.sin(time.time() * 10) * 1.2))
                for hand in results.hand_landmarks:
                    xs = [lm.x * state.w for lm in hand]
                    ys = [lm.y * state.h for lm in hand]
                    xmin, xmax = int(min(xs)) - 30, int(max(xs)) + 30
                    ymin, ymax = int(min(ys)) - 30, int(max(ys)) + 30
                    
                    xmin, xmax = max(0, xmin), min(state.w, xmax)
                    ymin, ymax = max(0, ymin), min(state.h, ymax)
                    
                    if xmax > xmin and ymax > ymin:
                        image[ymin:ymax, xmin:xmax] = cv2.bitwise_not(image[ymin:ymax, xmin:xmax])
                        draw_hud_corners(canvas, (xmin, ymin), (xmax, ymax), color, thickness=pulse_thickness, length=20)

            # --- EFFECT 2: Energy Pulse (Lightning) ---
            elif state.active_effect == 2 and results.hand_landmarks:
                for hand_idx, hand in enumerate(results.hand_landmarks):
                    vel = 0.0
                    wx = int(hand[0].x * state.w)
                    wy = int(hand[0].y * state.h)
                    for prev_id, prev_loc in state.prev_wrists.items():
                        dist = math.hypot(wx - prev_loc[0], wy - prev_loc[1])
                        if dist < 180:
                            vel = dist
                            break
                    
                    sparks_count = int(2 + min(vel * 0.2, 5))
                    disp = int(6 + min(vel * 0.6, 20))
                    
                    for tip_idx in FINGER_TIPS:
                        tx = int(hand[tip_idx].x * state.w)
                        ty = int(hand[tip_idx].y * state.h)
                        
                        for s in range(sparks_count):
                            angle = np.random.uniform(0, 2 * math.pi)
                            length = int(18 + vel * np.random.uniform(0.8, 2.4))
                            end_x = int(tx + math.cos(angle) * length)
                            end_y = int(ty + math.sin(angle) * length)
                            
                            draw_lightning(canvas, (tx, ty), (end_x, end_y), color=color, thickness=2, displace=disp)
                            draw_lightning(canvas, (tx, ty), (end_x, end_y), color=(255, 255, 255), thickness=1, displace=disp)

            # --- EFFECT 3: Motion Ghost Trail ---
            elif state.active_effect == 3:
                if results.hand_landmarks:
                    current_lms = []
                    for hand in results.hand_landmarks:
                        current_lms.append([(int(lm.x * state.w), int(lm.y * state.h)) for lm in hand])
                    state.ghost_buffer.append(current_lms)
                else:
                    state.ghost_buffer.append([])
                    
                state.ghost_buffer = state.ghost_buffer[-7:]
                
                ghost_canvas = np.zeros_like(canvas)
                for age, frame_hands in enumerate(state.ghost_buffer[:-1]):
                    alpha = (age + 1) / len(state.ghost_buffer) * 0.5
                    ghost_color = (240, 100, 70) if age % 2 == 0 else (170, 70, 240)
                    
                    for hand in frame_hands:
                        if not state.hide_hand_lines:
                            for pt in hand:
                                cv2.circle(ghost_canvas, pt, 4, ghost_color, -1)
                            for start_idx, end_idx in HAND_CONNECTIONS:
                                pt1 = hand[start_idx]
                                pt2 = hand[end_idx]
                                cv2.line(ghost_canvas, pt1, pt2, ghost_color, 2, cv2.LINE_AA)
                            
                canvas = cv2.addWeighted(canvas, 1.0, ghost_canvas, 1.0, 0)

            # --- EFFECT 4: Particle Shower ---
            elif state.active_effect == 4:
                if results.hand_landmarks:
                    for hand_id, vel in state.hand_velocities.items():
                        hand_idx = min(hand_id, num_detected - 1)
                        if hand_idx >= 0:
                            hand = results.hand_landmarks[hand_idx]
                            for tip_idx in FINGER_TIPS:
                                tx = int(hand[tip_idx].x * state.w)
                                ty = int(hand[tip_idx].y * state.h)
                                
                                spawn_n = int(1 + min(vel * 0.25, 4))
                                for _ in range(spawn_n):
                                    vx = np.random.uniform(-4.5, 4.5)
                                    vy = np.random.uniform(-7.0, -2.0)
                                    life = np.random.uniform(0.3, 0.7)
                                    state.particles.append([tx, ty, vx, vy, life, color])
                                    
                new_particles = []
                for p in state.particles:
                    px, py, p_vx, p_vy, p_life, p_color = p
                    px += p_vx
                    py += p_vy
                    p_vy += 0.35
                    p_life -= 0.033
                    
                    if p_life > 0 and 0 <= px < state.w and 0 <= py < state.h:
                        r = int(p_life * 7) + 1
                        cv2.circle(canvas, (int(px), int(py)), r, p_color, -1)
                        new_particles.append([px, py, p_vx, p_vy, p_life, p_color])
                state.particles = new_particles[-180:]

            # --- EFFECT 5: Ripple Distortion ---
            elif state.active_effect == 5 and results.hand_landmarks:
                curr_map_x = state.map_x.copy()
                curr_map_y = state.map_y.copy()
                
                for hand_id, vel in state.hand_velocities.items():
                    hand_idx = min(hand_id, num_detected - 1)
                    if hand_idx >= 0:
                        hand = results.hand_landmarks[hand_idx]
                        cx = int(hand[9].x * state.w)
                        cy = int(hand[9].y * state.h)
                        
                        amp = int(4.0 + min(vel * 1.5, 32.0))
                        radius = int(state.w * 0.22)
                        
                        x_min = max(0, cx - radius)
                        x_max = min(state.w, cx + radius)
                        y_min = max(0, cy - radius)
                        y_max = min(state.h, cy + radius)
                        
                        if x_max > x_min and y_max > y_min:
                            lx = state.map_x[y_min:y_max, x_min:x_max] - cx
                            ly = state.map_y[y_min:y_max, x_min:x_max] - cy
                            r = np.sqrt(lx**2 + ly**2)
                            r_safe = np.where(r == 0, 1.0, r)
                            
                            pulse = time.time() * 8.5
                            displacement = amp * np.sin(r / 10.0 - pulse) * np.exp(-r / (radius * 0.6))
                            
                            dx = (lx / r_safe) * displacement
                            dy = (ly / r_safe) * displacement
                            
                            curr_map_x[y_min:y_max, x_min:x_max] += dx.astype(np.float32)
                            curr_map_y[y_min:y_max, x_min:x_max] += dy.astype(np.float32)
                            
                image = cv2.remap(image, curr_map_x, curr_map_y, cv2.INTER_LINEAR)
                background = apply_camera_tone(image, state.cam_tone)

            # --- EFFECT 6: Thermal Vision ---
            elif state.active_effect == 6 and results.hand_landmarks:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
                thermal = cv2.applyColorMap(gray, cv2.COLORMAP_JET)
                
                sw, sh = state.w // 4, state.h // 4
                small_mask = np.zeros((sh, sw), dtype=np.uint8)
                for hand in results.hand_landmarks:
                    for lm in hand:
                        lx = int(lm.x * sw)
                        ly = int(lm.y * sh)
                        cv2.circle(small_mask, (lx, ly), 9, 255, -1)
                        
                small_mask_blurred = cv2.GaussianBlur(small_mask, (13, 13), 0)
                mask = cv2.resize(small_mask_blurred, (state.w, state.h), interpolation=cv2.INTER_LINEAR)
                mask_f = mask.astype(np.float32) / 255.0
                
                bg_cool = cv2.convertScaleAbs(image, alpha=0.4, beta=0)
                bg_cool[:, :, 0] = cv2.add(bg_cool[:, :, 0], 25)
                
                mask_f_expanded = mask_f[:, :, np.newaxis]
                image = (bg_cool * (1.0 - mask_f_expanded) + thermal * mask_f_expanded).astype(np.uint8)
                background = apply_camera_tone(image, state.cam_tone)

            # --- EFFECT 7: Particle Orbit ---
            elif state.active_effect == 7 and results.hand_landmarks:
                for hand_idx, hand in enumerate(results.hand_landmarks):
                    cx = int(hand[9].x * state.w)
                    cy = int(hand[9].y * state.h)
                    
                    vel = 0.0
                    for prev_id, prev_loc in state.prev_wrists.items():
                        dist = math.hypot(cx - prev_loc[0], cy - prev_loc[1])
                        if dist < 180:
                            vel = dist
                            break
                            
                    pulse_r = int(12 + math.sin(time.time() * 12) * 5)
                    cv2.circle(canvas, (cx, cy), pulse_r, color, 1, cv2.LINE_AA)
                    cv2.circle(canvas, (cx, cy), pulse_r + 6, color, 2, cv2.LINE_AA)
                    
                    if len(state.orbit_particles) < 120:
                        for _ in range(3):
                            angle = np.random.uniform(0, 2 * math.pi)
                            radius = np.random.uniform(25, 90)
                            speed = np.random.uniform(0.04, 0.12) + (vel * 0.003)
                            if np.random.rand() > 0.5:
                                speed = -speed
                            life = np.random.uniform(0.5, 1.0)
                            color_offset = np.random.randint(-20, 20)
                            state.orbit_particles.append([cx, cy, angle, radius, speed, life, color_offset])
                
                new_orbit_parts = []
                for op in state.orbit_particles:
                    cx, cy, o_angle, o_radius, o_speed, o_life, o_offset = op
                    o_angle += o_speed
                    o_life -= 0.02
                    o_radius += math.sin(time.time() * 3) * 0.5
                    
                    px = int(cx + math.cos(o_angle) * o_radius)
                    py = int(cy + math.sin(o_angle) * o_radius)
                    
                    if o_life > 0 and 0 <= px < state.w and 0 <= py < state.h:
                        p_color = (max(0, min(255, color[0] + o_offset)),
                                   max(0, min(255, color[1] + o_offset)),
                                   max(0, min(255, color[2] + o_offset)))
                        
                        r = int(o_life * 5) + 1
                        cv2.circle(canvas, (px, py), r, p_color, -1)
                        cv2.circle(canvas, (px, py), r + 2, (255, 255, 255), 1, cv2.LINE_AA)
                        new_orbit_parts.append([cx, cy, o_angle, o_radius, o_speed, o_life, o_offset])
                state.orbit_particles = new_orbit_parts[-150:]

            # --- EFFECT 8: Digital Rain Aura ---
            elif state.active_effect == 8 and results.hand_landmarks:
                for hand in results.hand_landmarks:
                    if np.random.rand() > 0.25:
                        joint_idx = np.random.randint(0, 21)
                        jx = int(hand[joint_idx].x * state.w)
                        jy = int(hand[joint_idx].y * state.h)
                        
                        char = random.choice("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ#@$%&*")
                        speed = np.random.uniform(1.5, 4.0)
                        life = np.random.uniform(0.6, 1.2)
                        g_color = (np.random.randint(50, 100), np.random.randint(200, 255), np.random.randint(50, 150))
                        state.digital_chars.append([jx, jy, char, speed, life, g_color])
                
                new_chars = []
                for dc in state.digital_chars:
                    dx, dy, d_char, d_speed, d_life, d_color = dc
                    dy -= d_speed
                    d_life -= 0.03
                    
                    if d_life > 0 and dy > 0:
                        scale = d_life * 0.45
                        cv2.putText(canvas, d_char, (int(dx), int(dy)), 
                                    cv2.FONT_HERSHEY_SIMPLEX, scale, d_color, 1, cv2.LINE_AA)
                        new_chars.append([dx, dy, d_char, d_speed, d_life, d_color])
                state.digital_chars = new_chars[-120:]

            # --- EFFECT 9: Goku Power Core (Super Saiyan & Kamehameha) ---
            elif state.active_effect == 9 and results.hand_landmarks:
                for hand in results.hand_landmarks:
                    for lm in hand:
                        lx = int(lm.x * state.w)
                        ly = int(lm.y * state.h)
                        
                        if np.random.rand() > 0.4:
                            vx = np.random.uniform(-1.5, 1.5)
                            vy = np.random.uniform(-5.0, -2.0)
                            life = np.random.uniform(0.4, 0.8)
                            f_color = (0, np.random.randint(120, 220), 255)
                            state.goku_particles.append([lx, ly, vx, vy, life, f_color])
                            
                new_goku_parts = []
                for gp in state.goku_particles:
                    gx, gy, g_vx, g_vy, g_life, g_color = gp
                    gx += g_vx
                    gy += g_vy
                    g_life -= 0.03
                    
                    if g_life > 0 and 0 <= gx < state.w and 0 <= gy < state.h:
                        r = int(g_life * 8) + 1
                        if g_life < 0.3:
                            current_color = (130, 230, 255)
                        elif g_life < 0.15:
                            current_color = (255, 255, 255)
                        else:
                            current_color = g_color
                        cv2.circle(canvas, (int(gx), int(gy)), r, current_color, -1)
                        new_goku_parts.append([gx, gy, g_vx, g_vy, g_life, g_color])
                state.goku_particles = new_goku_parts[-200:]

                if num_detected == 2:
                    hand1 = results.hand_landmarks[0]
                    hand2 = results.hand_landmarks[1]
                    cx1 = int(hand1[9].x * state.w)
                    cy1 = int(hand1[9].y * state.h)
                    cx2 = int(hand2[9].x * state.w)
                    cy2 = int(hand2[9].y * state.h)
                    
                    mid_x = (cx1 + cx2) // 2
                    mid_y = (cy1 + cy2) // 2
                    dist = math.hypot(cx1 - cx2, cy1 - cy2)
                    
                    if dist < 240:
                        energy_radius = int((240 - dist) * 0.35 + math.sin(time.time() * 20) * 8)
                        energy_radius = max(10, energy_radius)
                        
                        cv2.circle(canvas, (mid_x, mid_y), energy_radius, (255, 255, 255), -1)
                        cv2.circle(canvas, (mid_x, mid_y), energy_radius + 4, (255, 220, 160), 2, cv2.LINE_AA)
                        cv2.circle(canvas, (mid_x, mid_y), energy_radius + 12, (255, 180, 80), 1, cv2.LINE_AA)
                        
                        for _ in range(3):
                            rx = mid_x + random.randint(-energy_radius, energy_radius)
                            ry = mid_y + random.randint(-energy_radius, energy_radius)
                            cv2.circle(canvas, (rx, ry), random.randint(2, 5), (255, 255, 255), -1)
                            
                        h1_tip = (int(hand1[8].x * state.w), int(hand1[8].y * state.h))
                        h2_tip = (int(hand2[8].x * state.w), int(hand2[8].y * state.h))
                        
                        draw_lightning(canvas, h1_tip, (mid_x, mid_y), color=(255, 200, 100), thickness=2, displace=10)
                        draw_lightning(canvas, h1_tip, (mid_x, mid_y), color=(255, 255, 255), thickness=1, displace=10)
                        draw_lightning(canvas, h2_tip, (mid_x, mid_y), color=(255, 200, 100), thickness=2, displace=10)
                        draw_lightning(canvas, h2_tip, (mid_x, mid_y), color=(255, 255, 255), thickness=1, displace=10)

                        if state.goku_sound_cooldown <= 0:
                            play_kamehameha_charge()
                            state.goku_sound_cooldown = 45
                            state.set_notification("✨ KAMEHAMEHA! ✨")
                
                if state.goku_sound_cooldown > 0:
                    state.goku_sound_cooldown -= 1
            elif state.active_effect == 10:
                pass

            # --- OPTIONAL LANDMARK DEBUG OVERLAY ---
            # Hologram mode deliberately leaves the real hand clean.  Gesture
            # tracking runs independently of this drawing pass.
            if state.active_effect != 6:
                if results.hand_landmarks:
                    for hand in results.hand_landmarks:
                        if not state.hide_hand_lines:
                            for start_idx, end_idx in HAND_CONNECTIONS:
                                pt1 = (int(hand[start_idx].x * state.w), int(hand[start_idx].y * state.h))
                                pt2 = (int(hand[end_idx].x * state.w), int(hand[end_idx].y * state.h))
                                cv2.line(canvas, pt1, pt2, color=(255, 255, 255), thickness=1, lineType=cv2.LINE_AA)
                                cv2.line(canvas, pt1, pt2, color=color, thickness=2, lineType=cv2.LINE_AA)

                            for landmark in hand:
                                x, y = int(landmark.x * state.w), int(landmark.y * state.h)
                                cv2.circle(canvas, (x, y), 2, (255, 255, 255), -1)
                                cv2.circle(canvas, (x, y), 5, color, 1, cv2.LINE_AA)

            # =========================================================================
            # KEYBOARD-FREE 3D HOLOGRAM INTERACTION ENGINE (IRON-MAN GESTURES)
            # =========================================================================
            if state.enable_cube and results.hand_landmarks:
                is_pinching, active_hand, active_hand_idx, pinch_midpoint = update_pinch_grab_state(
                    state, results.hand_landmarks
                )

                # --- STATE: GRABBED (PICK UP, MOVE, PLACE ANYWHERE, ROTATE & TILT 360°, ZOOM) ---
                if is_pinching:
                    state.grabbed = True
                    state.grab_hand_idx = active_hand_idx
                    state.cube['is_placed'] = True
                    gx, gy = pinch_midpoint if pinch_midpoint is not None else state.cube['pos']

                    if active_hand is not None:
                        # 1. Natural Pick-and-Place: Hologram moves with hand
                        dx = 0.0
                        dy = 0.0
                        if state.prev_grab_pos is not None:
                            dx = gx - state.prev_grab_pos[0]
                            dy = gy - state.prev_grab_pos[1]
                            state.cube['vel']['x'] = dx * 0.75
                            state.cube['vel']['y'] = dy * 0.75

                        state.cube['pos'] = (gx, gy)
                        state.prev_grab_pos = (gx, gy)

                        # 2. Smoothed 360° Drag + 3D Wrist Orientation with Deadzone & Spike Clamp
                        smooth_rotation_step(state, dx, dy, active_hand)

                        # 3. Single-Hand "Pull to Zoom" Depth Gesture
                        hx1, hy1 = active_hand[0].x * state.w, active_hand[0].y * state.h
                        hx2, hy2 = active_hand[12].x * state.w, active_hand[12].y * state.h
                        hand_span = max(1.0, math.hypot(hx2 - hx1, hy2 - hy1))
                        if state.holo_grab_span is None:
                            state.holo_grab_span = hand_span
                        else:
                            span_ratio = hand_span / state.holo_grab_span
                            span_ratio = max(0.96, min(1.04, span_ratio))
                            state.cube['scale'] = max(0.3, min(4.5, state.cube.get('scale', 1.0) * span_ratio))
                            state.holo_grab_span = state.holo_grab_span * 0.88 + hand_span * 0.12

                    # A compact pinch cursor confirms the grab without drawing
                    # distracting traces across the user's hand or camera image.
                    cv2.circle(canvas, (gx, gy), 9, (245, 255, 255), 1, cv2.LINE_AA)
                    cv2.circle(canvas, (gx, gy), 14, (255, 210, 90), 1, cv2.LINE_AA)

                # --- STATE: RELEASED (STAYS PLACED WHERE DROPPED, INERTIA COASTING) ---
                else:
                    reset_holo_grab_tracking(state)
                    
                    # Apply smooth inertial physics to position and 360° spin
                    px, py = state.cube['pos']
                    px += state.cube['vel']['x']
                    py += state.cube['vel']['y']
                    state.cube['vel']['x'] *= state.cube.get('damping', 0.92)
                    state.cube['vel']['y'] *= state.cube.get('damping', 0.92)
                    
                    state.cube['rot_x'] = state.cube.get('rot_x', 0.0) + state.cube['vel']['rot_x']
                    state.cube['rot_y'] = state.cube.get('rot_y', 0.0) + state.cube['vel']['rot_y']
                    state.cube['rot_z'] = state.cube.get('rot_z', 0.0) + state.cube['vel']['rot_z']
                    state.cube['vel']['rot_x'] *= state.cube.get('damping', 0.92)
                    state.cube['vel']['rot_y'] *= state.cube.get('damping', 0.92)
                    state.cube['vel']['rot_z'] *= state.cube.get('damping', 0.92)
                    
                    # Ambient continuous 360° revolution when idle
                    if state.cube.get('auto_spin', True) and abs(state.cube['vel']['rot_y']) < 0.08:
                        state.cube['rot_y'] = state.cube.get('rot_y', 0.0) + 0.55
                        
                    # Keep hologram safely on screen
                    px = max(45, min(state.w - 45, px))
                    py = max(45, min(state.h - 45, py))
                    state.cube['pos'] = (int(px), int(py))
                    
                    # If not yet placed by user, float nicely above primary palm
                    if not state.cube.get('is_placed', False) and len(results.hand_landmarks) > 0:
                        first_h = results.hand_landmarks[0]
                        palm_x = int(first_h[9].x * state.w)
                        palm_y = int(first_h[9].y * state.h) - 75
                        state.cube['pos'] = (int(px * 0.85 + palm_x * 0.15), int(py * 0.85 + palm_y * 0.15))
                        
                    # Open Palm Recall Gesture: Hold open palm beneath hologram to smoothly recall it
                    for hand in results.hand_landmarks:
                        if is_open_palm(hand):
                            plm_x = int(hand[9].x * state.w)
                            plm_y = int(hand[9].y * state.h)
                            d_plm = math.hypot(px - plm_x, py - (plm_y - 75))
                            if d_plm < 90:
                                state.cube['pos'] = (int(px * 0.82 + plm_x * 0.18), int(py * 0.82 + (plm_y - 75) * 0.18))
                                state.cube['vel']['x'] *= 0.5
                                state.cube['vel']['y'] *= 0.5
                                cv2.circle(canvas, (plm_x, plm_y), 32, (100, 255, 200), 1, cv2.LINE_AA)

                # --- TWO-HAND DUAL MANIPULATION (SPREAD TO ZOOM) ---
                if num_detected == 2:
                    h1 = results.hand_landmarks[0]
                    h2 = results.hand_landmarks[1]
                    x1, y1 = int(h1[0].x * state.w), int(h1[0].y * state.h)
                    x2, y2 = int(h2[0].x * state.w), int(h2[0].y * state.h)
                    hands_dist = math.hypot(x2 - x1, y2 - y1)
                    target_scale = max(0.4, min(3.8, hands_dist / (state.w * 0.32)))
                    state.cube['scale'] = state.cube.get('scale', 1.0) * 0.90 + target_scale * 0.10

                # Compute dynamic render size
                desired_size = int(state.cube['base_size'] * state.cube.get('scale', 1.0))
                state.cube['size'] = max(24, int(state.cube.get('size', desired_size) * 0.85 + desired_size * 0.15))

                # Visual Targeting Reticle when hovering near hologram
                if state.hover_near_holo and not state.grabbed:
                    cx_h, cy_h = state.cube['pos']
                    r_h = state.cube['size']
                    draw_hud_corners(canvas, (cx_h - r_h, cy_h - r_h), (cx_h + r_h, cy_h + r_h),
                                     (255, 220, 100), thickness=1, length=14)
                    cv2.putText(canvas, "PINCH TO GRAB", (cx_h - 45, cy_h - r_h - 8),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.38, (255, 230, 150), 1, cv2.LINE_AA)

                # Draw the 3D Holographic Object with full 3-axis rotation and depth glow
                draw_hologram_object(canvas, state.holo_model, state.cube['pos'], state.cube['size'],
                                      state.cube.get('rot_x', 0.0), state.cube.get('rot_y', 0.0),
                                      rot_z_deg=state.cube.get('rot_z', 0.0), grabbed=state.grabbed,
                                      quality=state.holo_quality)
                state.holo_phase += 0.075

            # Keep a placed hologram visible when hands briefly leave the camera.
            # This avoids the distracting pop-out/pop-in behaviour of the old loop.
            elif state.enable_cube:
                if state.grabbed:
                    state.pinch_release_frames += 1
                    if state.pinch_release_frames >= state.pinch_release_debounce:
                        reset_holo_grab_tracking(state)
                if not state.grabbed and state.cube.get('auto_spin', True):
                    state.cube['rot_y'] = state.cube.get('rot_y', 0.0) + 0.55
                draw_hologram_object(canvas, state.holo_model, state.cube['pos'], state.cube['size'],
                                     state.cube.get('rot_x', 0.0), state.cube.get('rot_y', 0.0),
                                     rot_z_deg=state.cube.get('rot_z', 0.0), grabbed=state.grabbed,
                                     quality=state.holo_quality)

            # --- RENDER GLOW & MERGE IMAGES ---
            glow_start = time.perf_counter()
            if state.glow_mode == 0:
                small_canvas = cv2.resize(canvas, (state.w // 4, state.h // 4), interpolation=cv2.INTER_LINEAR)
                glow_small = cv2.GaussianBlur(small_canvas, (5, 5), 0)
                glow = cv2.resize(glow_small, (state.w, state.h), interpolation=cv2.INTER_LINEAR)
                canvas_glow = cv2.addWeighted(canvas, 0.8, glow, 1.2, 0)
                final_image = cv2.addWeighted(background, 1.0, canvas_glow, 1.0, 0)
            elif state.glow_mode == 1:
                glow = cv2.GaussianBlur(canvas, (19, 19), 0)
                canvas_glow = cv2.addWeighted(canvas, 0.8, glow, 1.2, 0)
                final_image = cv2.addWeighted(background, 1.0, canvas_glow, 1.0, 0)
            else:
                final_image = cv2.addWeighted(background, 1.0, canvas, 1.0, 0)
                
            glow_time = (time.perf_counter() - glow_start) * 1000
            effect_time = (time.perf_counter() - effect_render_start) * 1000

            # Build interactive touch hitboxes before Write Mode gesture check
            bx = state.w // 2 - 210
            by = 15
            touch_map = {
                'holo_toggle': (bx, by, bx + 75, by + 30),
                'prev_model': (bx + 80, by, bx + 125, by + 30),
                'next_model': (bx + 290, by, bx + 335, by + 30),
                'recall': (bx + 340, by, bx + 395, by + 30),
                'spin_toggle': (bx + 400, by, bx + 450, by + 30),
                'photo': (state.w - 110, 15, state.w - 65, 45),
                'record': (state.w - 55, 15, state.w - 10, 45),
                'vanish_effect': vanish_button_bounds(state),
                'background_capture': background_capture_button_bounds(state),
            }
            if state.write_mode:
                for wb_name, wb_box in write_hud_button_bounds(state):
                    touch_map[wb_name] = wb_box

            update_write_mode_interaction(
                state, results.hand_landmarks or [], list(touch_map.values())
            )
            render_write_strokes(final_image, state)

            # =========================================================================
            # ON-SCREEN TOUCHABLE & CLICKABLE HUD CONTROLS
            # =========================================================================
            
            # 1. Camera Snapshot Button: [w - 110, 15] to [w - 65, 45]
            draw_semi_transparent_rect(final_image, (state.w - 110, 15), (state.w - 65, 45), (40, 40, 45), 0.7)
            cv2.rectangle(final_image, (state.w - 110, 15), (state.w - 65, 45), (150, 150, 170), 1, cv2.LINE_AA)
            cv2.rectangle(final_image, (state.w - 100, 24), (state.w - 75, 40), (220, 220, 230), 1, cv2.LINE_AA)
            cv2.circle(final_image, (state.w - 87, 32), 4, (120, 240, 120), -1, cv2.LINE_AA)
            
            # 2. Video Record Button: [w - 55, 15] to [w - 10, 45]
            draw_semi_transparent_rect(final_image, (state.w - 55, 15), (state.w - 10, 45), (40, 40, 45), 0.7)
            cv2.rectangle(final_image, (state.w - 55, 15), (state.w - 10, 45), (150, 150, 170), 1, cv2.LINE_AA)
            if state.is_recording:
                dot_color = (0, 0, 255) if int(time.time() * 2) % 2 == 0 else (50, 50, 80)
                cv2.circle(final_image, (state.w - 32, 30), 6, dot_color, -1, cv2.LINE_AA)
            else:
                cv2.circle(final_image, (state.w - 32, 30), 6, (0, 0, 150), -1, cv2.LINE_AA)

            # 3. Interactive Hologram Quick Bar (Top Center)
            # (bx, by already defined above for touch_map)
            # [HOLO ON/OFF] Toggle Button
            holo_bg = (40, 90, 50) if state.enable_cube else (35, 35, 42)
            holo_border = (80, 220, 100) if state.enable_cube else (110, 110, 125)
            draw_semi_transparent_rect(final_image, (bx, by), (bx + 75, by + 30), holo_bg, 0.8)
            cv2.rectangle(final_image, (bx, by), (bx + 75, by + 30), holo_border, 1, cv2.LINE_AA)
            cv2.putText(final_image, "3D HOLO", (bx + 8, by + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.40,
                        (255, 255, 255) if state.enable_cube else (170, 170, 185), 1, cv2.LINE_AA)
            
            if state.enable_cube:
                # [ ◀ PREV ] Button
                draw_semi_transparent_rect(final_image, (bx + 80, by), (bx + 125, by + 30), (35, 35, 45), 0.8)
                cv2.rectangle(final_image, (bx + 80, by), (bx + 125, by + 30), (120, 120, 140), 1, cv2.LINE_AA)
                cv2.putText(final_image, "<", (bx + 98, by + 21), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (240, 240, 250), 1, cv2.LINE_AA)
                
                # Active Model Name Display Pill
                model_lbl = hologram3d.MODEL_LABELS.get(state.holo_model, state.holo_model) if hologram3d else state.holo_model
                draw_semi_transparent_rect(final_image, (bx + 130, by), (bx + 285, by + 30), (25, 25, 35), 0.85)
                cv2.rectangle(final_image, (bx + 130, by), (bx + 285, by + 30), (99, 102, 241), 1, cv2.LINE_AA)
                cv2.putText(final_image, f"{model_lbl}", (bx + 140, by + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 220, 100), 1, cv2.LINE_AA)
                
                # [ NEXT ▶ ] Button
                draw_semi_transparent_rect(final_image, (bx + 290, by), (bx + 335, by + 30), (35, 35, 45), 0.8)
                cv2.rectangle(final_image, (bx + 290, by), (bx + 335, by + 30), (120, 120, 140), 1, cv2.LINE_AA)
                cv2.putText(final_image, ">", (bx + 308, by + 21), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (240, 240, 250), 1, cv2.LINE_AA)
                
                # [ ⟲ RESET / RECALL ] Button
                draw_semi_transparent_rect(final_image, (bx + 340, by), (bx + 395, by + 30), (35, 35, 45), 0.8)
                cv2.rectangle(final_image, (bx + 340, by), (bx + 395, by + 30), (120, 120, 140), 1, cv2.LINE_AA)
                cv2.putText(final_image, "RECALL", (bx + 344, by + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (200, 240, 255), 1, cv2.LINE_AA)
                
                # [ ⚡ SPIN ] Auto-spin toggle button
                spin_bg = (50, 45, 80) if state.cube.get('auto_spin', True) else (30, 30, 35)
                draw_semi_transparent_rect(final_image, (bx + 400, by), (bx + 450, by + 30), spin_bg, 0.8)
                cv2.rectangle(final_image, (bx + 400, by), (bx + 450, by + 30), (150, 130, 240), 1, cv2.LINE_AA)
                cv2.putText(final_image, "SPIN", (bx + 408, by + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.38,
                            (255, 230, 120) if state.cube.get('auto_spin', True) else (140, 140, 150), 1, cv2.LINE_AA)

            # Fingertip Hover-Touch Interaction for On-Screen Buttons
            if results.hand_landmarks:
                for hand in results.hand_landmarks:
                    fx, fy = int(hand[8].x * state.w), int(hand[8].y * state.h)
                    for b_name, (x1, y1, x2, y2) in touch_map.items():
                        if x1 <= fx <= x2 and y1 <= fy <= y2:
                            cv2.circle(final_image, (fx, fy), 8, (255, 255, 255), 2, cv2.LINE_AA)
                            state.touch_dwell[b_name] = state.touch_dwell.get(b_name, 0) + 1
                            dwell_target = 20 if b_name == 'write_clear' else 14
                            if state.touch_dwell[b_name] == dwell_target:  # Trigger on dwell
                                if b_name.startswith('write_'):
                                    handle_write_hud_action(state, b_name)
                                    continue
                                if b_name == 'holo_toggle':
                                    state.enable_cube = not state.enable_cube
                                    state.set_notification(f"3D Hologram {'Enabled' if state.enable_cube else 'Disabled'}")
                                elif b_name == 'prev_model' and state.enable_cube and hologram3d:
                                    state.holo_model = hologram3d.prev_model(state.holo_model)
                                    state.set_notification(f"Hologram: {hologram3d.MODEL_LABELS.get(state.holo_model, state.holo_model)}")
                                elif b_name == 'next_model' and state.enable_cube and hologram3d:
                                    state.holo_model = hologram3d.next_model(state.holo_model)
                                    state.set_notification(f"Hologram: {hologram3d.MODEL_LABELS.get(state.holo_model, state.holo_model)}")
                                elif b_name == 'recall' and state.enable_cube:
                                    state.cube['pos'] = (state.w // 2, state.h // 2)
                                    state.cube['is_placed'] = False
                                    state.set_notification("Hologram Recalled")
                                elif b_name == 'spin_toggle' and state.enable_cube:
                                    state.cube['auto_spin'] = not state.cube.get('auto_spin', True)
                                    state.set_notification(f"Auto-Spin {'Enabled' if state.cube['auto_spin'] else 'Disabled'}")
                                elif b_name == 'photo':
                                    state.trigger_capture = True
                                elif b_name == 'record':
                                    state.trigger_record = True
                                elif b_name == 'vanish_effect':
                                    select_effect(state, 10)
                                elif b_name == 'background_capture':
                                    start_background_capture(state)
                                play_ui_click()
                        else:
                            state.touch_dwell[b_name] = max(0, state.touch_dwell.get(b_name, 0) - 1)

            draw_write_hud_bar(final_image, state)

            # --- DIAGNOSTIC HUD OVERLAY ---
            if state.show_hud:
                draw_semi_transparent_rect(final_image, (10, 10), (330, 200), (18, 18, 22), 0.75)
                cv2.rectangle(final_image, (10, 10), (330, 200), (80, 80, 95), 1, cv2.LINE_AA)
                
                effect_name = EFFECT_NAMES.get(state.active_effect, "None")
                cv2.putText(final_image, f"Effect: {state.active_effect} - {effect_name}", (20, 32),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.38, (99, 102, 241), 1, cv2.LINE_AA)
                
                cv2.putText(final_image, f"FPS: {current_fps:.1f} Hz", (20, 52), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (230, 230, 240), 1, cv2.LINE_AA)
                cv2.putText(final_image, f"Inference: {inference_time:.1f} ms", (20, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200, 200, 210), 1, cv2.LINE_AA)
                cv2.putText(final_image, f"Effect/Blur: {effect_time:.1f} / {glow_time:.1f} ms", (20, 88), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200, 200, 210), 1, cv2.LINE_AA)
                
                glow_status = "Downsampled Blur" if state.glow_mode == 0 else ("Direct Blur" if state.glow_mode == 1 else "Glow Disabled")
                cv2.putText(final_image, f"Glow: {glow_status}", (20, 108), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (170, 230, 180), 1, cv2.LINE_AA)
                holo_quality_status = "Studio" if state.holo_quality else "Fast"
                cv2.putText(final_image, f"Hologram: {holo_quality_status}", (20, 126), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (180, 220, 240), 1, cv2.LINE_AA)
                preset_label = CAM_QUALITY_PRESETS.get(state.cam_quality, {}).get("label", state.cam_quality)
                req_w, req_h = state.requested_resolution
                res_suffix = " (Fallback)" if (state.w, state.h) != (req_w, req_h) else ""
                cv2.putText(final_image, f"Quality: {preset_label}{res_suffix}", (20, 144), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (180, 220, 240), 1, cv2.LINE_AA)
                cv2.putText(final_image, f"Resolution: {state.w}x{state.h} (Track {state.tracking_resolution[0]}x{state.tracking_resolution[1]})", (20, 162), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (180, 220, 240), 1, cv2.LINE_AA)
                tone_color = (140, 240, 180) if state.cam_tone == "natural" else (160, 190, 255)
                cv2.putText(final_image, f"CAM: {state.cam_tone.upper()}", (20, 182), cv2.FONT_HERSHEY_SIMPLEX, 0.45, tone_color, 1, cv2.LINE_AA)
                
                # Bottom info instruction text bar
                draw_semi_transparent_rect(final_image, (0, final_image.shape[0] - 25), (final_image.shape[1], final_image.shape[0]), (10, 10, 12), 0.85)
                cv2.putText(final_image, "Controls: [0-9] FX [X] FX10 | [E] Write | [R] Quality | [T/Shift+G] Tone | [G] Glow | [M] Holo | [Q] Exit",
                            (12, final_image.shape[0] - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.34, (200, 200, 210), 1, cv2.LINE_AA)

            vanish_x1, vanish_y1, vanish_x2, vanish_y2 = vanish_button_bounds(state)
            vanish_color = (65, 45, 115) if state.active_effect == 10 else (38, 38, 50)
            vanish_border = (190, 130, 255) if state.active_effect == 10 else (120, 120, 145)
            draw_semi_transparent_rect(
                final_image, (vanish_x1, vanish_y1), (vanish_x2, vanish_y2), vanish_color, 0.82
            )
            cv2.rectangle(final_image, (vanish_x1, vanish_y1), (vanish_x2, vanish_y2),
                          vanish_border, 1, cv2.LINE_AA)
            cv2.putText(final_image, "[ FX 10 ]", (vanish_x1 + 16, vanish_y1 + 20),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.42, (235, 220, 255), 1, cv2.LINE_AA)

            bg_x1, bg_y1, bg_x2, bg_y2 = background_capture_button_bounds(state)
            bg_button_color = (45, 70, 95) if state.capturing_bg else (38, 38, 50)
            bg_button_border = (120, 200, 255) if state.capturing_bg else (120, 120, 145)
            draw_semi_transparent_rect(
                final_image, (bg_x1, bg_y1), (bg_x2, bg_y2), bg_button_color, 0.82
            )
            cv2.rectangle(final_image, (bg_x1, bg_y1), (bg_x2, bg_y2),
                          bg_button_border, 1, cv2.LINE_AA)
            cv2.putText(final_image, "[ BG ]", (bg_x1 + 28, bg_y1 + 20),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.42, (220, 240, 255), 1, cv2.LINE_AA)

            # --- POPUP NOTIFICATIONS SYSTEM ---
            if time.time() < state.notification_time:
                cv2.putText(final_image, state.notification_text, 
                            (state.w // 2 - 140, 75), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.65, (50, 255, 120), 2, cv2.LINE_AA)

            draw_background_capture_overlay(final_image, state)

            # --- VIDEO WRITER FRAME CAPTURE ---
            if state.is_recording and state.video_writer:
                state.video_writer.write(final_image)
                cv2.putText(final_image, "● RECORDING", (state.w - 145, final_image.shape[0] - 38),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1, cv2.LINE_AA)

            # --- PHOTO CAPTURE TRIGGER ---
            if state.trigger_capture:
                state.trigger_capture = False
                timestamp = time.strftime("%Y%m%d_%H%M%S")
                filename = f"captures/capture_{timestamp}.png"
                cv2.imwrite(filename, final_image)
                state.set_notification("Photo Saved!")
                play_shutter_sound()

            # --- VIDEO RECORDING TRIGGER ---
            if state.trigger_record:
                state.trigger_record = False
                state.is_recording = not state.is_recording
                if state.is_recording:
                    timestamp = time.strftime("%Y%m%d_%H%M%S")
                    filename = f"captures/recording_{timestamp}.avi"
                    fourcc = cv2.VideoWriter_fourcc(*'XVID')
                    state.video_writer = cv2.VideoWriter(filename, fourcc, 22.0, (state.w, state.h))
                    state.set_notification("Recording Started!")
                    play_rec_start()
                else:
                    if state.video_writer:
                        state.video_writer.release()
                        state.video_writer = None
                    state.set_notification("Video Saved!")
                    play_rec_stop()

            # Render output (apply digital pinch-zoom if active)
            display_image = final_image
            try:
                if state.zoom_enabled and state.zoom_factor > 1.02:
                    cx, cy = state.cube.get('pos', (state.w // 2, state.h // 2))
                    crop_w = int(state.w / state.zoom_factor)
                    crop_h = int(state.h / state.zoom_factor)
                    x1 = max(0, int(cx - crop_w // 2))
                    y1 = max(0, int(cy - crop_h // 2))
                    x2 = min(state.w, x1 + crop_w)
                    y2 = min(state.h, y1 + crop_h)
                    crop = final_image[y1:y2, x1:x2]
                    if crop.shape[0] > 0 and crop.shape[1] > 0:
                        display_image = cv2.resize(crop, (state.w, state.h), interpolation=cv2.INTER_LINEAR)
            except Exception:
                display_image = final_image

            cv2.imshow(window_name, display_image)
            
            # --- KEYBOARD CONTROLS PROCESSING (SECONDARY FALLBACKS) ---
            key = cv2.waitKey(5) & 0xFF
            if key == ord('q'):
                break
            elif key in (ord('x'), ord('X')):
                select_effect(state, 10)
            elif key == ord('d'):
                state.show_hud = not state.show_hud
            elif key == ord('g'):
                state.glow_mode = (state.glow_mode + 1) % 3
            elif key in (ord('G'), ord('t'), ord('T')):
                state.cam_tone = "dim" if state.cam_tone == "natural" else "natural"
                state.set_notification(f"CAM: {state.cam_tone.upper()}")
            elif key in (ord('b'), ord('B')):
                start_background_capture(state)
            elif key in (ord('k'), ord('K')):
                start_background_capture(state)
            elif key == ord('h'):
                state.holo_quality = 1 - state.holo_quality
                state.set_notification(f"Hologram Quality: {'Studio' if state.holo_quality else 'Fast'}")
            elif key == ord('f'):
                state.fullscreen = not state.fullscreen
                if state.fullscreen:
                    cv2.setWindowProperty(window_name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
                else:
                    cv2.setWindowProperty(window_name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_NORMAL)
            elif key == ord('c'):
                state.trigger_capture = True
            elif key == ord('v'):
                state.trigger_record = True
            elif key in (ord('r'), ord('R')):
                idx = CAM_QUALITY_ORDER.index(state.cam_quality) if state.cam_quality in CAM_QUALITY_ORDER else 0
                step = -1 if key == ord('R') else 1
                next_preset = CAM_QUALITY_ORDER[(idx + step) % len(CAM_QUALITY_ORDER)]
                cap, new_w, new_h = apply_camera_quality_preset(cap, camera_index, next_preset, state, window_name)
                canvas = np.zeros((new_h, new_w, 3), dtype=np.uint8)
            elif key == ord('o'):
                state.hide_hand_lines = not state.hide_hand_lines
                state.set_notification(f"Hand overlay {'Clean camera' if state.hide_hand_lines else 'Debug skeleton'}")
            elif key in (ord('e'), ord('E')):
                finish_active_write_stroke(state)
                state.write_mode = not state.write_mode
                state.write_cursor = None
                state.set_notification(f"Write Mode {'Enabled' if state.write_mode else 'Disabled'}")
            elif key == ord('m'):
                state.enable_cube = not state.enable_cube
                label = hologram3d.MODEL_LABELS.get(state.holo_model, state.holo_model) if hologram3d else state.holo_model
                state.set_notification(f"3D Hologram ({label}) {'Enabled' if state.enable_cube else 'Disabled'}")
            elif key in (ord('n'), ord('N')):
                if hologram3d is not None:
                    if key == ord('N'):
                        state.holo_model = hologram3d.prev_model(state.holo_model)
                    else:
                        state.holo_model = hologram3d.next_model(state.holo_model)
                    label = hologram3d.MODEL_LABELS.get(state.holo_model, state.holo_model)
                    state.set_notification(f"Hologram: {label}")
            elif key == ord('p'):
                state.zoom_enabled = not state.zoom_enabled
                state.set_notification(f"Pinch Zoom {'Enabled' if state.zoom_enabled else 'Disabled'}")
            elif key == ord('w'):
                if ws_server is not None:
                    if not state.ws_running:
                        try:
                            ws_server.start(host='0.0.0.0', port=state.ws_port)
                            state.ws_running = True
                            state.set_notification(f"WebSocket server started on :{state.ws_port}")
                        except Exception as e:
                            state.set_notification(f"WS start failed: {e}")
                    else:
                        state.ws_running = False
                        ws_server.latest_landmarks = None
                        state.set_notification("WebSocket server stopped")
                else:
                    state.set_notification("WebSocket module unavailable")
            elif key == ord('['):
                state.cube['rot_y'] = state.cube.get('rot_y', 0.0) - 10
            elif key == ord(']'):
                state.cube['rot_y'] = state.cube.get('rot_y', 0.0) + 10
            elif key == ord(';'):
                state.cube['rot_x'] = state.cube.get('rot_x', 0.0) - 10
            elif key == ord('\''):
                state.cube['rot_x'] = state.cube.get('rot_x', 0.0) + 10
            elif key == ord('='):
                state.cube['scale'] = min(4.5, state.cube.get('scale', 1.0) * 1.12)
            elif key == ord('-'):
                state.cube['scale'] = max(0.3, state.cube.get('scale', 1.0) / 1.12)
            elif ord('0') <= key <= ord('9'):
                select_effect(state, key - ord('0'))

            fps_frame_count += 1
            elapsed = time.time() - fps_prev_time
            if elapsed >= 0.5:
                current_fps = fps_frame_count / elapsed
                fps_frame_count = 0
                fps_prev_time = time.time()
                
    cap.release()
    if state.video_writer:
        state.video_writer.release()
    cv2.destroyAllWindows()

if __name__ == '__main__':
    main()
