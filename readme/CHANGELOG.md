## Unreleased

- **Clean hand interaction and adaptive hologram rendering:** landmark tracking remains active while the default camera layer hides skeleton lines and motion-trail bones. Added `H` to switch between lower-cost Fast rendering and Studio volume lighting with masked scan highlights and a projector grid.

- **Major Upgrade — 100% Keyboard-Free 3D Hologram Engine:**
  - Implemented intuitive natural hand gesture controls for all 3D hologram operations: pinch to pick up, freely drag and place anywhere on screen, and release to leave floating at that location with physics coasting.
  - Full 360° continuous tilt & rotation on all 3 axes (Pitch $R_x$, Yaw $R_y$, Roll $R_z$) driven by hand translation delta, real 3D wrist orientation vectors, and inertial momentum.
  - Multi-modal zooming: single-hand depth zoom (pull/push hand relative to camera), dual-hand spread zoom, and pinch aperture scaling.
  - Open-palm recall gesture: hold an open palm beneath the hologram to smoothly glide it back above your hand.
  - On-screen touchable/clickable Hologram Quick Bar (`[3D HOLO]`, `[<]`, `[>]`, `[RECALL]`, `[SPIN]`) with index fingertip dwell touch support.
- **Added New & Upgraded 3D Hologram Models (16 Sci-Fi Models):**
  - **Rocket (`rocket`)** [New - Requested]: Multi-stage aerodynamic rocket with nose cone, payload fairings, fuselage rings, 4 swept delta stabilizer fins, engine nozzle bell, and glowing thrust flame diamond.
  - **House (`house`)** [New - Requested]: 3D architectural house with pitched gable roof, ridge beam, chimney, front door frame, cross-pane windows, and foundation perimeter.
  - **Tesseract (`cube`)** [Upgraded]: 4D hypercube with concentric inner cube, 8 diagonal struts, and central energy core node.
  - **Globe (`globe`)** [Upgraded]: Earth sphere with latitude/longitude grid, equator ring, and tilted orbital satellite ring.
  - **Human (`human`)** [Upgraded]: Cyber android humanoid with visor helmet, chest frame, spine, pelvis, and articulated joints.
  - **Cyber Car (`car`)** [Upgraded]: Cyberpunk sports car with fastback roof, rear wing spoiler, front headlights, and 3D spoked wheel cylinders.
  - **Stealth Jet (`plane`)** [Upgraded]: Supersonic stealth fighter jet with radome nose, canopy bubble, delta wings with wingtip missiles, canted twin fins, and twin afterburners.
  - **Skyscraper (`building`)** [Upgraded]: Metropolis tower with tiered floors, diagonal lattice structural bracing, elevator shaft, crown spire, and radio antenna.
  - **Pyramid (`pyramid`)** [Upgraded]: Stepped Stargate hologram pyramid with multi-tier terraces, glowing apex capstone, and energy conduit.
  - **Quantum Atom (`atom`)** [Upgraded]: 4 tilted electron orbital rings with valence electron nodes and octahedron nucleus.
  - **Star Cruiser (`spaceship`)** [New]: Sci-fi starship with command saucer, bridge dome, secondary engineering hull, deflector dish, and twin warp nacelles.
  - **Diamond (`diamond`)** [New]: Faceted brilliant-cut 3D gemstone with table facet, crown kite facets, girdle ring, and pavilion culet.
  - **DNA Helix (`dna`)** [New]: Double-helix spiraling strand with nucleotide base-pair rungs.
  - **Cyber Heart (`heart`)** [New]: 3D faceted anatomical cyberpunk heart with ventricle curves and aortic arch.
  - **Tactical Drone (`drone`)** [New]: High-tech quadcopter with avionics fuselage, 4 arms, 4 rotor discs, landing skids, and camera gimbal.
  - **Satellite (`satellite`)** [New]: Space satellite with instrument bus, dual solar panel arrays, and high-gain dish antenna.
- **Rendering & Visual Engine Improvements (`hologram3d.py`):**
  - Full 3-axis rotation matrix math (`rotate_xyz`) for pitch, yaw, and roll.
  - Holographic projector floor disc with glowing concentric rings and ascending laser emitter beams.
  - Enhanced depth-sorted wireframe drawing (nearer edges glow brighter with white core, farther edges subtly dim).
  - Glowing magnetic tractor beam / lightning arcing from fingers to hologram while grabbed.
  - Sci-fi targeting reticle and lock-on brackets when hovering near hologram.
- **Complete Documentation Overhaul:**
  - Updated `README.md`, `FEATURES.md`, `DEVELOPMENT.md`, `CODE_STRUCTURE.md`, `PROJECT_SUMMARY.md`, `DOCUMENTATION_INDEX.md`, `QUICK_START.md`, `TROUBLESHOOTING.md`.


- **Effect #10 — Peace Sign Anime Vanish & Dissolve:**
  - Hold a ✌️ Peace Sign (8-frame debounce) to dissolve out over a clean background captured via `B` / `K` / `[ BG ]` (3-second visual/audio countdown); hold ✌️ again to fade back in while landmark tracking stays active.
- **3D Hologram Catalog Addition (`hologram3d.py`):**
  - Added `christmas_tree` (`Christmas Tree`, emerald BGR `(90, 255, 115)`) to `MODEL_ORDER`, `_BUILDERS`, `MODEL_LABELS`, and `MODEL_COLORS`, supporting both **Fast** and **Studio** rendering modes.
  - Holiday Spark snow/tree particle overlays and New Year countdown/fireworks hooks are noted as planned/in-progress enhancements.
- **Pinch Hysteresis, Rotation Smoothing, Camera Tone & Quality Presets (`main.py`):**
  - Added scale-normalized pinch hysteresis (`pinch_grab_ratio=0.28`, `pinch_release_ratio=0.38`) with frame debounce (`2` grab / `3` release).
  - Added adaptive EMA rotation smoothing, `< 0.6°/frame` deadzone, wrist spike clamping, and unbounded `rot_x` / `rot_y` angles.
  - Added `AppState.cam_tone` (`natural` vs. `dim`, toggled via `T` / `Shift+G`, shown as `CAM: NATURAL` / `CAM: DIM`) and `AppState.cam_quality` presets (`performance`, `hd`, `high`, `4k` with safe fallback via `R` / `Shift+R`) plus max-`640px` decoupled MediaPipe tracking (`prepare_tracking_rgb`).
- **Gesture-Driven Write Mode (`main.py`):**
  - Added independent **`E`** toggle (`AppState.write_mode`), clickable/dwell Write HUD Bar (`TOOL`, `COLOR`, `SIZE`, `WT`, `TYPE`, `ERASER`, `CLEAR`), 4 stroke types (`solid`, `continuous`, `grooved`, `dash`), segment-level circular erasure, and capped polyline ROI rendering.
- **Linux Setup & Run Guide:**
  - Documented CRLF cleanup (`sed -i 's/\r$//' RUN.sh && chmod +x RUN.sh`), native `./RUN.sh` usage (never `wine RUN.bat`), Omarchy Linux / Kubuntu packages, `opencv-python` vs. `opencv-contrib-python` overlap checks, and `winsound` vs. `sounddevice` notes.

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