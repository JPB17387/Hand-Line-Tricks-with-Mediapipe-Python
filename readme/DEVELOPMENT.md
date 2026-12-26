## Development & Architecture Guide

### Current Rendering Notes

`AppState.hide_hand_lines` controls only visual overlays, not MediaPipe tracking: clean mode suppresses both the debug skeleton and motion ghost bones while pinch, drag, rotation, and zoom continue to use the landmarks. `AppState.holo_quality` selects `0` Fast or `1` Studio rendering. Fast mode skips masked volume lighting and the projector grid to reduce CPU work at larger resolutions.

### Peace Sign Vanish and Background Capture

Effect 10 updates its Peace Sign debounce and alpha transition from the hand landmarks produced by the normal per-frame MediaPipe inference, including when the subject is fully vanished. A Peace Sign held for 8 frames targets alpha 0 (fade out); the next held Peace Sign targets alpha 1 (fade in). The 1.5-second transition updates `is_vanished` only after the target alpha is reached.

Press **`B`** or click/tap the on-screen **[ BG ]** button to start the clean-background capture countdown. The UI displays 3, 2, and 1 with audio beeps, then captures the current camera frame and briefly displays READY. Step out of the frame before capture. **`G`** cycles the existing glow modes.

When developing, customizing, or extending the **Hand Tricks** project, review the following architecture notes:

### 1. Codebase Structure & Modules

- **`main.py`**:
  - Core entry point, camera capture loop, and MediaPipe inference pipeline.
  - State machine (`AppState`) managing visual effects, physics velocity vectors, gesture detection, touch UI button dwell timers, and recording.
  - Interactive gesture engine: pick-up/drop placement, 360° drag rotation, 3D hand orientation tracking, depth zooming, and open-palm recall.
  - Audio synthesizer background threads (`winsound`).

- **`hologram3d.py`**:
  - Standalone, high-performance 3D holographic engine requiring only NumPy and OpenCV.
  - 16 procedural 3D model builders (Rocket, House, Tesseract, Globe, Human, Car, Plane, Building, Pyramid, Atom, Spaceship, Diamond, DNA, Heart, Drone, Satellite).
  - Full 3-axis rotation matrix math (`rotate_xyz(v, rx, ry, rz)`) for pitch, yaw, and roll.
  - Perspective camera projection (`project(v, center, pixel_size, focal)`).
  - Depth-shaded wireframe renderer with holographic projector disc base, ascending emitter laser lines, and glowing vertex hubs.

- **`ws_server.py`**:
  - Lightweight async WebSocket server broadcasting raw 3D landmark data as JSON on `ws://0.0.0.0:8765`.

---

### 2. Hologram Interaction Implementation Details

- **Pick-and-Place Physics:**
  - When the user pinches near the hologram, `state.grabbed` becomes `True` and `state.cube['is_placed']` is set to `True`.
  - While grabbed, the hologram follows hand coordinates directly.
  - On release, the hologram preserves its position $(x, y)$ with decaying inertial velocities (`cube['damping']`), staying exactly where the user placed it rather than snapping back.
  - Re-grabbing can occur anywhere on the canvas by reaching toward the hologram and pinching.

- **360° Tilt & Rotation Math:**
  - *Drag Delta:* Fingertip movement translates directly into angular velocity ($R_y$ yaw and $R_x$ pitch). Angles are stored **unbounded** in `state.cube['rot_x']` and `state.cube['rot_y']`, allowing infinite 360° continuous spinning.
  - *3D Wrist Pose:* `estimate_hand_orientation()` computes 3D Euler angles from the landmark plane (wrist, index MCP, middle MCP, pinky MCP). Tilting or twisting the hand applies delta rotations to $R_x, R_y, R_z$.
  - *Auto-spin:* When idle, `state.cube['auto_spin']` applies a gentle $+0.55^\circ/\text{frame}$ ambient revolution.

- **Zoom Scaling Modes:**
  - *Single-Hand Depth Zoom:* Compares the on-screen span of the grabbing hand (wrist to middle-fingertip) against `state.holo_grab_span`.
  - *Two-Hand Spread Zoom:* Scales dynamically based on inter-hand distance ($w_1$ to $w_2$).
  - *Desktop Wheel / Keys:* Mouse scroll-wheel and keyboard shortcuts (`=` / `-`) provide fallback scaling.

- **Adding a New 3D Hologram Model:**
  1. Write a `make_yourmodel()` builder function in `hologram3d.py` returning `(vertices, edges)` or `(vertices, edges, extra)` with vertices normalized in the range $[-1.0, 1.0]$.
  2. Register the builder in `_BUILDERS`, `MODEL_ORDER`, `MODEL_LABELS`, and `MODEL_COLORS`.
  3. No changes to `main.py` are required; it will automatically appear in the cyclic library!

---

---

## Recent Architecture Updates

### 1. Decoupled Tracking, Pinch Hysteresis & Rotation Smoothing (`main.py`)
- **`prepare_tracking_rgb(frame_bgr, max_width=640)`**: Downscales `hd`/`high`/`4k` frames to max `640px` width before MediaPipe inference so landmark latency remains decoupled from output resolution.
- **`pinch_ratio()` & `update_pinch_grab_state()`**: Scale-normalizes thumb-to-index distance by wrist-to-middle-MCP scale (`0`→`9`), applying hysteresis (`0.28` grab / `0.38` release) and frame debounce (`2` grab / `3` release) across `AppState` tracking.
- **`smooth_rotation_step()`**: Unwraps and clamps `estimate_hand_orientation()` deltas, applies adaptive EMA filtering, suppresses `< 0.6°/frame` micro-jitter, and updates unbounded `cube['rot_x']` / `cube['rot_y']`.
- **`apply_camera_tone()` & `apply_camera_quality_preset()`**: Handles `"natural"` vs. `"dim"` LUT tone curves and safe `VideoCapture` preset negotiation (`performance`, `hd`, `high`, `4k`) with fallback to negotiated `cap.get()` / frame dimensions.

### 2. Write Mode Polyline Engine & ROI Rendering (`main.py`)
- **Lightweight Storage**: Strokes are stored in `AppState.write_strokes` as normalized `(nx, ny)` polyline dicts with caps (`MAX_WRITE_STROKES=120`, `MAX_WRITE_POINTS_PER_STROKE=400`, `MAX_TOTAL_WRITE_POINTS=6000`) instead of full-frame NumPy layers.
- **Tight ROI Compositing**: `render_write_strokes()` computes each stroke's padded bounding box and blends only that ROI onto `final_image` after camera tone/quality filters and glow merging, and before HUD overlays and recording output.
- **Segment-Level Erasure**: `erase_strokes_at()` uses point-to-segment distance (`_dist_sq_point_to_segment`) to split intersecting polylines cleanly without leaving stray vertices.
- **Shared Hitboxes**: `write_hud_button_bounds()` drives HUD drawing, `mouse_callback()`, and index-fingertip dwell touch triggers (`handle_write_hud_action()`).

### 3. `christmas_tree` Registration (`hologram3d.py`)
- `make_christmas_tree()` builds a 4-tier conical bough wireframe with diagonal lattice ribs, trunk/collar, faceted star topper, and ornament hubs; registered under `'christmas_tree'` in `MODEL_ORDER`, `_BUILDERS`, `MODEL_LABELS`, and `MODEL_COLORS` (BGR `(90, 255, 115)`), supporting both Fast (`0`) and Studio (`1`) quality flags.
- **Planned / In-Progress:** Holiday Spark seasonal snow/tree particle overlays and New Year countdown/fireworks hooks.

---

## Buy me a coffee
Donate some money to support my work.  <br>Thank you! :)
<br>
<br>

>Click the button below to donate:

<a href="https://buymeacoffee.com/paulb_codebreaker" target="_blank">
  <img src="https://cdn.buymeacoffee.com/buttons/default-orange.png" alt="Buy Me A Coffee" height="41" width="174">
</a>
<br>
<br>
<br>

>Or scan this QR Code to donate:

<p align="center" >
  <img src="./public/Photos/buy-me-a-coffe-qr-code.png" alt="Centered Logo" width="400" height="400">
</p>