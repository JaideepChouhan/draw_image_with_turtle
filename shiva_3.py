"""
Draw the outline of shiva_3.png using Python's turtle graphics.
Only the contour outlines are drawn — everything else stays hollow/blank.
"""

import turtle
import cv2
import numpy as np
import os

# ── 1. Load image & extract outer contours ─────────────────────────────────

IMG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shiva_shadow.jpg")

img = cv2.imread(IMG_PATH, cv2.IMREAD_GRAYSCALE)
if img is None:
    raise FileNotFoundError(f"Cannot open '{IMG_PATH}'")

# Threshold to binary (the image is a dark silhouette on white)
_, binary = cv2.threshold(img, 127, 255, cv2.THRESH_BINARY_INV)

# Find only the external outlines (no inner holes)
contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)

# Keep only significant contours (filter noise specks)
MIN_AREA = 200
contours = [c for c in contours if cv2.contourArea(c) >= MIN_AREA]

# ── 2. Simplify contours slightly so turtle doesn't need millions of moves ──

simplified = []
for cnt in contours:
    # approxPolyDP reduces the point count while keeping the shape
    # Slightly larger epsilon → fewer points → faster animation
    epsilon = 0.0025 * cv2.arcLength(cnt, closed=True)
    approx = cv2.approxPolyDP(cnt, epsilon, closed=True)
    simplified.append(approx)

contours = simplified

# ── 3. Compute scaling so the drawing fits nicely in the turtle window ───────

WINDOW_W, WINDOW_H = 1000, 850
MARGIN = 60  # px padding on each side

# Bounding box of all contour points
all_pts = np.vstack(contours).squeeze()
min_x, min_y = all_pts.min(axis=0)
max_x, max_y = all_pts.max(axis=0)

img_w = max_x - min_x
img_h = max_y - min_y

scale = min((WINDOW_W - 2 * MARGIN) / img_w,
            (WINDOW_H - 2 * MARGIN) / img_h)

# Centre offsets (image coords → turtle coords)
cx = (min_x + max_x) / 2
cy = (min_y + max_y) / 2


def img_to_turtle(px, py):
    """Convert image pixel (x, y) → turtle (x, y).
    Image y-axis points DOWN, turtle y-axis points UP, so we flip y.
    """
    tx = (px - cx) * scale
    ty = -(py - cy) * scale  # flip y
    return tx, ty


# ── 4. Count total points for progress tracking ────────────────────────────

total_points = sum(c.squeeze().shape[0] for c in contours if c.squeeze().ndim >= 2)

# ── 5. Animated drawing with turtle ────────────────────────────────────────

screen = turtle.Screen()
screen.setup(WINDOW_W, WINDOW_H)
screen.title("Shiva Outline — Turtle Animation")
screen.bgcolor("white")

# tracer(n, delay): draw every n-th update, delay ms between frames
# Increase n for faster drawing; decrease for smoother animation
FRAME_SKIP = 1          # refresh screen every segment for smooth animation
screen.tracer(FRAME_SKIP, 5)   # 5 ms delay between frames

t = turtle.Turtle()
t.shape("classic")       # visible arrow cursor so you can watch it draw
t.shapesize(0.8, 0.8)
t.color("black")
t.pensize(2)
t.speed(3)               # moderate speed so you can watch it draw

# ── Status / progress bar at the bottom ──
status = turtle.Turtle()
status.hideturtle()
status.penup()
status.goto(0, -WINDOW_H / 2 + 25)
STATUS_FONT = ("Courier", 13, "bold")

def update_status(done, total, contour_idx, num_contours):
    pct = int(done / total * 100) if total else 100
    bar_len = 30
    filled = int(bar_len * done / total) if total else bar_len
    bar = "█" * filled + "░" * (bar_len - filled)
    status.clear()
    status.write(f"  Contour {contour_idx}/{num_contours}   [{bar}] {pct}%",
                 align="center", font=STATUS_FONT)

# ── Draw each contour, animated ──
points_drawn = 0
num_contours = len(contours)

for idx, cnt in enumerate(contours, start=1):
    pts = cnt.squeeze()
    if pts.ndim < 2:
        continue

    # Move to the first point (pen up — fast travel)
    sx, sy = img_to_turtle(pts[0][0], pts[0][1])
    t.penup()
    t.goto(sx, sy)
    t.pendown()

    # Draw each segment of this contour
    for pt in pts[1:]:
        tx, ty = img_to_turtle(pt[0], pt[1])
        t.goto(tx, ty)
        points_drawn += 1

        # Update progress periodically (not every point — that's slow)
        if points_drawn % (FRAME_SKIP * 8) == 0:
            update_status(points_drawn, total_points, idx, num_contours)

    # Close the contour back to the starting point
    t.goto(sx, sy)
    points_drawn += 1
    update_status(points_drawn, total_points, idx, num_contours)

# ── Finished ──
t.hideturtle()
status.clear()
status.write("  ✓  Drawing complete!", align="center",
             font=("Courier", 15, "bold"))
screen.tracer(1)   # restore normal updates
screen.update()

screen.mainloop()
