"""
complete_shiva.py — Painter-style turtle drawing of lord_shiva_2.jpg

Like a real painter:
  Phase 1 — SKETCHING: The turtle traces all outlines as closed loops,
            like a pencil sketch. You see the full drawing take shape.
  Phase 2 — PAINTING:  The turtle revisits each outlined region and fills
            it with colour using begin_fill/end_fill, painting from the
            largest (background) to smallest (foreground) regions — just
            like an artist painting layer by layer with a brush.
  Phase 3 — DETAILING: Fine edge lines are re-drawn on top for crisp detail.
"""

import turtle
import cv2
import numpy as np
import os
import sys

# ═══════════════════════════════════════════════════════════════════════════════
# CONFIG
# ═══════════════════════════════════════════════════════════════════════════════
WINDOW_W, WINDOW_H = 1050, 900
MARGIN = 50

# Down-sample longest side for fill regions (higher = more detail, slower)
RENDER_LONG_SIDE = 250

# Number of brightness threshold levels for creating fill regions
# More levels = smoother tonal gradients, more regions to paint
NUM_FILL_LEVELS = 14

# Edge detection
EDGE_SIMPLIFY_EPS = 0.001
MIN_CONTOUR_LEN   = 8

# Contour simplification for fill regions
FILL_SIMPLIFY_EPS = 0.002
MIN_FILL_AREA     = 25            # ignore tiny fill regions

# Animation speeds
SKETCH_TRACER   = 2               # tracer for outline phase (lower = smoother)
SKETCH_DELAY    = 5               # ms delay for sketch animation
FILL_TRACER     = 6               # tracer for fill phase (higher = faster)
FILL_DELAY      = 0
DETAIL_TRACER   = 4               # tracer for final detail edges
DETAIL_DELAY    = 0
TURTLE_SPEED    = 0

# ═══════════════════════════════════════════════════════════════════════════════
# 1. LOAD IMAGE
# ═══════════════════════════════════════════════════════════════════════════════
IMG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lord_shiva_2.jpg")

img_bgr = cv2.imread(IMG_PATH)
if img_bgr is None:
    print(f"ERROR: Cannot open '{IMG_PATH}'")
    sys.exit(1)

img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
gray_full = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
h_orig, w_orig = gray_full.shape
print(f"Original image: {w_orig}×{h_orig}")

# Down-sample for fill regions
ratio = RENDER_LONG_SIDE / max(h_orig, w_orig)
w_ds = max(1, int(w_orig * ratio))
h_ds = max(1, int(h_orig * ratio))
gray_small = cv2.resize(gray_full, (w_ds, h_ds), interpolation=cv2.INTER_AREA)
rgb_small  = cv2.resize(img_rgb,   (w_ds, h_ds), interpolation=cv2.INTER_AREA)
print(f"Render resolution: {w_ds}×{h_ds}")

# ═══════════════════════════════════════════════════════════════════════════════
# 2. EDGE EXTRACTION — outlines for the sketch phase (original resolution)
# ═══════════════════════════════════════════════════════════════════════════════
print("Extracting edges...")
filtered = cv2.bilateralFilter(gray_full, 7, 50, 50)

edge_map = np.zeros_like(gray_full)
for lo, hi in [(20, 50), (40, 100), (70, 150), (100, 200)]:
    edge_map = cv2.bitwise_or(edge_map, cv2.Canny(filtered, lo, hi))

kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2, 2))
edge_map = cv2.morphologyEx(edge_map, cv2.MORPH_CLOSE, kernel)

raw_contours, _ = cv2.findContours(edge_map, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)

edge_contours = []
for c in raw_contours:
    arc = cv2.arcLength(c, closed=False)
    if arc < MIN_CONTOUR_LEN:
        continue
    eps = EDGE_SIMPLIFY_EPS * arc
    approx = cv2.approxPolyDP(c, eps, closed=True)
    edge_contours.append(approx)

# Sort longest first → major features sketched first
edge_contours.sort(key=lambda c: cv2.arcLength(c, True), reverse=True)
edge_total_pts = sum(len(c) for c in edge_contours)
print(f"Edge contours: {len(edge_contours)} ({edge_total_pts} points)")

# ═══════════════════════════════════════════════════════════════════════════════
# 3. FILL REGIONS — closed contours at multiple brightness thresholds
#    Each region knows its average colour from the original image.
#    Sorted largest-first so we paint background → foreground (like a painter).
# ═══════════════════════════════════════════════════════════════════════════════
print("Building fill regions...")

blurred = cv2.GaussianBlur(gray_small, (5, 5), 0)
thresholds = np.linspace(240, 20, NUM_FILL_LEVELS).astype(int)

fill_regions = []  # list of (contour_pts, (r, g, b), area)

for thresh in thresholds:
    _, bw = cv2.threshold(blurred, int(thresh), 255, cv2.THRESH_BINARY_INV)
    cnts, _ = cv2.findContours(bw, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    for c in cnts:
        area = cv2.contourArea(c)
        if area < MIN_FILL_AREA:
            continue

        eps = FILL_SIMPLIFY_EPS * cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, eps, True)
        if len(approx) < 3:
            continue

        # Sample average colour inside this contour from the original image
        mask = np.zeros((h_ds, w_ds), dtype=np.uint8)
        cv2.drawContours(mask, [c], -1, 255, -1)
        mean_bgr = cv2.mean(rgb_small, mask=mask)[:3]
        colour = (int(mean_bgr[0]), int(mean_bgr[1]), int(mean_bgr[2]))

        # Skip near-white regions (background)
        if colour[0] > 248 and colour[1] > 248 and colour[2] > 248:
            continue

        fill_regions.append((approx.squeeze(), colour, area))

# Sort by area DESCENDING → paint big background areas first, details on top
fill_regions.sort(key=lambda r: r[2], reverse=True)

fill_total_pts = sum(len(r[0]) for r in fill_regions)
print(f"Fill regions: {len(fill_regions)} ({fill_total_pts} points)")

# ═══════════════════════════════════════════════════════════════════════════════
# 4. SCALING
# ═══════════════════════════════════════════════════════════════════════════════
draw_w = WINDOW_W - 2 * MARGIN
draw_h = WINDOW_H - 2 * MARGIN

# Edge contours use original image coords
scale_edge = min(draw_w / w_orig, draw_h / h_orig)
cx_edge, cy_edge = w_orig / 2, h_orig / 2

# Fill regions use down-sampled coords
scale_fill = min(draw_w / w_ds, draw_h / h_ds)
cx_fill, cy_fill = w_ds / 2, h_ds / 2


def edge_to_turtle(px, py):
    return (px - cx_edge) * scale_edge, -(py - cy_edge) * scale_edge


def fill_to_turtle(px, py):
    return (px - cx_fill) * scale_fill, -(py - cy_fill) * scale_fill


# ═══════════════════════════════════════════════════════════════════════════════
# 5. TURTLE SETUP
# ═══════════════════════════════════════════════════════════════════════════════
total_ops = edge_total_pts + fill_total_pts + edge_total_pts  # sketch + fill + detail
print(f"\nTotal operations: {total_ops}")
print("Starting painter animation...\n")

screen = turtle.Screen()
screen.setup(WINDOW_W, WINDOW_H)
screen.title("Lord Shiva — Painter-Style Turtle Drawing")
screen.bgcolor("white")
screen.colormode(255)

# ── Sketch turtle (pencil) ──
t_sketch = turtle.Turtle()
t_sketch.shape("classic")
t_sketch.shapesize(0.7, 0.7)
t_sketch.color("#444444")
t_sketch.pensize(1)
t_sketch.speed(TURTLE_SPEED)

# ── Fill turtle (brush) ──
t_brush = turtle.Turtle()
t_brush.shape("classic")
t_brush.shapesize(0.9, 0.9)
t_brush.speed(TURTLE_SPEED)
t_brush.hideturtle()

# ── Detail turtle ──
t_detail = turtle.Turtle()
t_detail.shape("classic")
t_detail.shapesize(0.6, 0.6)
t_detail.color("black")
t_detail.pensize(1)
t_detail.speed(TURTLE_SPEED)
t_detail.hideturtle()

# ── Status bar ──
status = turtle.Turtle()
status.hideturtle()
status.penup()
status.goto(0, -WINDOW_H / 2 + 20)
STATUS_FONT = ("Courier", 12, "bold")

ops_done = 0


def update_status(label):
    pct = min(100, int(ops_done / total_ops * 100)) if total_ops else 100
    bar_len = 30
    filled = int(bar_len * pct / 100)
    bar = "█" * filled + "░" * (bar_len - filled)
    status.clear()
    status.write(f"  {label}   [{bar}] {pct}%",
                 align="center", font=STATUS_FONT)


# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 1: SKETCHING — trace all outlines like a pencil sketch
# ═══════════════════════════════════════════════════════════════════════════════
print("Phase 1: Sketching outlines...")
screen.tracer(SKETCH_TRACER, SKETCH_DELAY)

t_sketch.pensize(1)
t_sketch.color("#555555")        # light grey pencil

for idx, cnt in enumerate(edge_contours):
    pts = cnt.squeeze()
    if pts.ndim < 2 or len(pts) < 2:
        continue

    # Move to first point (pen up)
    sx, sy = edge_to_turtle(pts[0][0], pts[0][1])
    t_sketch.penup()
    t_sketch.goto(sx, sy)
    t_sketch.pendown()

    # Draw the closed loop
    for pt in pts[1:]:
        tx, ty = edge_to_turtle(pt[0], pt[1])
        t_sketch.goto(tx, ty)
        ops_done += 1

    # Close back to start
    t_sketch.goto(sx, sy)

    if idx % 5 == 0:
        update_status(f"✏️  Sketching {idx+1}/{len(edge_contours)}")

screen.update()
t_sketch.hideturtle()
print("  Sketch done")

# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 2: PAINTING — fill each region with colour (largest → smallest)
# ═══════════════════════════════════════════════════════════════════════════════
print("Phase 2: Painting colours...")
screen.tracer(FILL_TRACER, FILL_DELAY)

t_brush.showturtle()
t_brush.pensize(1)

for idx, (pts, colour, area) in enumerate(fill_regions):
    if pts.ndim < 2 or len(pts) < 3:
        continue

    r, g, b = colour
    t_brush.color((r, g, b), (r, g, b))   # pen colour = fill colour

    # Move to first point
    sx, sy = fill_to_turtle(pts[0][0], pts[0][1])
    t_brush.penup()
    t_brush.goto(sx, sy)
    t_brush.pendown()

    # Begin fill → trace the closed contour → end fill
    t_brush.begin_fill()
    for pt in pts[1:]:
        tx, ty = fill_to_turtle(pt[0], pt[1])
        t_brush.goto(tx, ty)
        ops_done += 1
    t_brush.goto(sx, sy)    # close the loop
    t_brush.end_fill()

    if idx % 3 == 0:
        update_status(f"🖌️  Painting {idx+1}/{len(fill_regions)}")

screen.update()
t_brush.hideturtle()
print("  Painting done")

# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 3: DETAILING — re-draw crisp black edges on top of colour
# ═══════════════════════════════════════════════════════════════════════════════
print("Phase 3: Adding detail edges...")
screen.tracer(DETAIL_TRACER, DETAIL_DELAY)

t_detail.showturtle()
t_detail.pensize(1)
t_detail.color("black")

for idx, cnt in enumerate(edge_contours):
    pts = cnt.squeeze()
    if pts.ndim < 2 or len(pts) < 2:
        continue

    sx, sy = edge_to_turtle(pts[0][0], pts[0][1])
    t_detail.penup()
    t_detail.goto(sx, sy)
    t_detail.pendown()

    for pt in pts[1:]:
        tx, ty = edge_to_turtle(pt[0], pt[1])
        t_detail.goto(tx, ty)
        ops_done += 1

    t_detail.goto(sx, sy)

    if idx % 8 == 0:
        update_status(f"✒️  Detailing {idx+1}/{len(edge_contours)}")

screen.update()
t_detail.hideturtle()
print("  Details done")

# ═══════════════════════════════════════════════════════════════════════════════
# DONE
# ═══════════════════════════════════════════════════════════════════════════════
status.clear()
status.write("  ✓  Painting complete!  (Close window to exit)",
             align="center", font=("Courier", 14, "bold"))
screen.tracer(1)
screen.update()
print("\nPainting complete! Close the turtle window to exit.")
screen.mainloop()
