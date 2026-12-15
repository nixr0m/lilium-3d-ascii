# 🌸 3D ASCII Lilium

An interactive 3D ASCII blooming lilium simulation built with Python, NumPy, and Tkinter. Features real-time 3D surface normal shading, dynamic orbiting light, wind physics, glowing pollen particles, and ASCII snapshot exports.

## 🎥 Demo
*(Drag & drop your short `.mp4` demo video here on GitHub)*

## ✨ Features
- **Real-time 3D Math & Shading:** Parametric `meshgrid` flower petals and stem shaded dynamically via 3D surface normal dot-products (`.:-=+*#%@`).
- **Color Palettes:** Switch between Classic White/Silver, Asiatic Pink/Violet, and Neon Cyberpunk themes.
- **Wind & Sway Physics:** Harmonic sine-wave bending across the stem and petals synchronized with accelerated starfield particles.
- **Glowing Pollen / Fireflies:** Emits golden-to-lime glowing ASCII particles from the flower center that drift with air currents.
- **Clean Toggleable HUD:** Minimalist overlay menu that keeps the canvas 100% clutter-free by default.
- **ASCII Snapshot Export:** Save the exact current frame as both plain-text (`.txt`) and color-preserved `.html`.

## ⌨️ Controls

| Key | Action |
| :--- | :--- |
| **`M`** | Toggle controls overlay menu (`Esc` to hide) |
| **`1` - `3`** | Switch color themes |
| **`L`** | Toggle dynamic orbiting light source |
| **`W`** | Toggle wind & sway physics |
| **`P`** | Toggle glowing pollen particles |
| **`S`** | Save ASCII snapshot (`.txt` & `.html` in `snapshots/`) |

## 🚀 Installation & Run

```bash
git clone [https://github.com/nixr0m/lilium-3d-ascii.git](https://github.com/nixr0m/lilium-3d-ascii.git)
cd lilium-3d-ascii
pip install -r requirements.txt
python lilium_v2.py