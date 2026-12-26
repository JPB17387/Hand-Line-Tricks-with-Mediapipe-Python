### Recent Enhancements

- Interactive toggles for outline hiding, the holographic 3D object overlay (`M`, cycle objects with `N`), pinch zoom, and a WebSocket broadcaster. See `main.py`, `hologram3d.py`, and `ws_server.py` for implementation details.

- Hologram refinements: 8 objects, unbounded 360-degree X/Y rotation, single-hand pull-to-zoom, two-hand pinch-spread zoom, inertia/damping, snap-to-palm, depth-shaded wireframe rendering. See `readme/DEVELOPMENT.md` for implementation notes.

- Current interaction: clean hand rendering is enabled by default while gesture tracking remains active. Press `O` for the debug skeleton and `H` to switch Fast/Studio hologram quality.

---


- **Recent Updates (`README.md`, `FEATURES.md`, `DEVELOPMENT.md`, `QUICK_START.md`)**:
  - Effect #10 (Peace Sign Anime Vanish + `B`/`K` 3-second clean-background capture).
  - `christmas_tree` 3D hologram model (`hologram3d.py`, emerald `(90, 255, 115)` BGR) and planned/in-progress Holiday Spark & New Year countdown hooks.
  - Scale-normalized pinch hysteresis, EMA/deadzone 360° rotation smoothing, `cam_tone` (`T` / `Shift+G`: `natural` vs. `dim`), `cam_quality` presets (`R` / `Shift+R`: `performance`, `hd`, `high`, `4k` with fallback), and `640px`-capped decoupled MediaPipe tracking.
  - Gesture-driven Air Pen & Eraser Write Mode (`E`) with clickable/dwell HUD controls (`TOOL`, `COLOR`, `SIZE`, `WT`, `TYPE`, `ERASER`, `CLEAR`).
  - Linux setup notes for Omarchy Linux & Kubuntu (`sed -i 's/\r$//' RUN.sh && chmod +x RUN.sh`, `./RUN.sh`, fresh `.venv`, OpenCV wheel overlap check).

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