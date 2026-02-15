# 🕉️ Shiva Anime — Turtle Graphics Art Generator

**Automated drawing animations of Lord Shiva images using Python's Turtle Graphics.**

Watch a virtual artist sketch outlines, paint regions, and add fine details — all rendered in real-time using nothing but Python's built-in `turtle` module.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-4.x-green?logo=opencv&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## 🎬 What Is This?

This project takes input images of Lord Shiva and generates **real-time turtle drawing animations** — the turtle cursor moves on screen like a painter's brush, sketching outlines and filling colours step by step.

It uses **computer vision** (OpenCV) to extract edges, contours, and colour regions from the input image, then translates them into turtle graphics commands to reproduce the image on a canvas.

---

## ✨ Features

- 🖊️ **Outline-only drawing** — Extract and animate just the silhouette outline of an image
- 🎨 **Full colour reproduction** — Painter-style 3-phase animation (sketch → paint → detail)
- 📐 **GCode visualization** — Render CNC/plotter G-code paths as turtle drawings
- ⚡ **Configurable speed** — Control animation smoothness vs. drawing speed
- 📊 **Live progress bar** — Real-time status showing drawing progress
- 🔍 **Multi-pass edge detection** — Merges multiple Canny thresholds for maximum detail
- 🧠 **Smart colour quantisation** — K-means clustering reduces colours for efficient painting
- 📏 **Auto-scaling** — Drawings automatically fit and centre in the turtle window

---

## 📁 Project Structure

```
shiva_anime/
│
├── complete_shiva.py       # 🎨 Main: Painter-style full colour drawing (3 phases)
├── shiva_3.py              # 🖊️ Outline-only animated drawing from silhouette images
├── shiva_cv.py             # 🔲 Basic OpenCV contour → turtle filled silhouette
├── shiva.py                # 📐 GCode visualizer (basic turtle renderer)
├── shiva_2.py              # 📐 Advanced GCode visualizer with Z-level segmentation
│
├── lord_shiva.jpeg         # Input image (grayscale Lord Shiva)
├── lord_shiva_2.jpg        # Input image (detailed Lord Shiva portrait)
├── shiva_3.png             # Input image (Shiva silhouette)
├── shiva_shadow.jpg        # Input image (Shiva shadow/silhouette)
├── mahadev.png             # Input image (Mahadev)
│
├── shiva_gcode.txt         # GCode data file for CNC/plotter visualization
├── shiva_test.txt          # Test data file
│
└── README.md               # You are here
```

---

## 🚀 Getting Started

### Prerequisites

- Python 3.10+
- `tkinter` (usually bundled with Python)

### Installation

```bash
# Clone the repository
git clone https://github.com/<your-username>/shiva_anime.git
cd shiva_anime

# Create a virtual environment
python -m venv .venv
source .venv/bin/activate   # Linux/macOS
# .venv\Scripts\activate    # Windows

# Install dependencies
pip install opencv-python numpy
```

### Run the Scripts

#### 🎨 Full Painter-Style Drawing (Recommended)
```bash
python complete_shiva.py
```
Animates a 3-phase painter process:
1. **✏️ Sketching** — Pencil outlines traced as closed loops
2. **🖌️ Painting** — Colour-filled regions painted largest → smallest
3. **✒️ Detailing** — Crisp black edges re-drawn on top

#### 🖊️ Outline-Only Drawing
```bash
python shiva_3.py
```
Extracts and animates just the outer contour of a silhouette image.

#### 🔲 Basic Silhouette Fill
```bash
python shiva_cv.py
```
Simple contour extraction and filled silhouette using turtle's `begin_fill`.

#### 📐 GCode Visualization
```bash
python shiva.py
python shiva_2.py
```
Renders CNC/plotter G-code paths as turtle drawings with Z-level segmentation.

---

## ⚙️ Configuration

All scripts have a `CONFIG` section at the top of the file. Key parameters:

### `complete_shiva.py`

| Parameter | Default | Description |
|---|---|---|
| `RENDER_LONG_SIDE` | `250` | Down-sample resolution (higher = more detail, slower) |
| `NUM_FILL_LEVELS` | `14` | Brightness threshold levels for colour regions |
| `SKETCH_TRACER` | `2` | Animation speed for outline phase (lower = smoother) |
| `SKETCH_DELAY` | `5` | Millisecond delay between sketch frames |
| `FILL_TRACER` | `6` | Animation speed for painting phase |
| `FILL_SIMPLIFY_EPS` | `0.002` | Contour simplification (lower = more detail) |
| `MIN_FILL_AREA` | `25` | Minimum region area to paint (filters noise) |

### `shiva_3.py`

| Parameter | Default | Description |
|---|---|---|
| `FRAME_SKIP` | `1` | Screen refresh interval (1 = every segment) |
| `FRAME_DELAY` | `5` | Millisecond delay between frames |
| `t.speed()` | `3` | Turtle movement speed (1=slowest, 0=fastest) |

---

## 🧠 How It Works

### Image Processing Pipeline

```
Input Image
    │
    ▼
┌─────────────────────┐
│  Grayscale Convert   │
│  Bilateral Filter    │  ← Preserves edges, removes noise
└─────────┬───────────┘
          │
    ┌─────┴─────┐
    ▼           ▼
┌─────────┐ ┌──────────────┐
│  Canny   │ │  Threshold   │
│  Edges   │ │  Levels      │
│ (4 pass) │ │  (14 levels) │
└────┬────┘ └──────┬───────┘
     │              │
     ▼              ▼
┌─────────┐ ┌──────────────┐
│ Edge     │ │ Fill Regions │
│ Contours │ │ + Avg Colour │
└────┬────┘ └──────┬───────┘
     │              │
     └──────┬───────┘
            ▼
    ┌───────────────┐
    │ Turtle Drawing │
    │  Phase 1: Sketch
    │  Phase 2: Paint
    │  Phase 3: Detail
    └───────────────┘
```

### Key Techniques

- **Multi-pass Canny Edge Detection** — 4 threshold pairs `(20,50)`, `(40,100)`, `(70,150)`, `(100,200)` are merged via bitwise OR to capture both faint and strong edges
- **Morphological Closing** — Connects nearby edge fragments for continuous contours
- **Brightness Thresholding** — 14 evenly-spaced thresholds create layered fill regions
- **Contour Simplification** — `cv2.approxPolyDP` reduces point count while preserving shape
- **Layer-based Painting** — Regions sorted by area (largest first) so smaller foreground details paint on top of background

---

## 📸 Using Your Own Images

To use a different image:

1. Place your image in the project directory
2. Edit the `IMG_PATH` variable at the top of the script:
   ```python
   IMG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "your_image.jpg")
   ```
3. For best results, use images with:
   - Clear subject-background contrast
   - Good lighting and detail
   - Reasonable resolution (200–1000px)

---

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| **Python 3** | Core language |
| **turtle** | Drawing & animation (built-in) |
| **OpenCV** | Image processing, edge detection, contour extraction |
| **NumPy** | Array operations, colour quantisation |

---

## 📝 License

This project is open source and available under the [MIT License](LICENSE).

---

## 🙏 Acknowledgements

- Inspired by the divine art of Lord Shiva 🕉️
- Built with Python's turtle graphics — proving that simple tools can create beautiful art

---

<p align="center">
  <i>Om Namah Shivaya</i> 🙏
</p>
