import turtle
import re
import os
from typing import List, Tuple

Point = Tuple[float, float]
Segment = List[Point]

class GCodeVisualizer:
    def __init__(self,
                 filename: str = "shiva_gcode.txt",
                 outer_fraction: float = 0.60,   # fraction of max Z considered "outer/high"
                 pensize_outer: int = 2,
                 draw_inner: bool = False):     # set True if you want inner contours traced
        self.filename = filename
        self.outer_fraction = outer_fraction
        self.pensize_outer = pensize_outer
        self.draw_inner = draw_inner

        # Turtle setup
        self.screen = turtle.Screen()
        self.screen.setup(1000, 800)
        self.screen.title("GCode Visualizer - Shiva Outline")
        self.screen.bgcolor("white")
        self.t = turtle.Turtle()
        self.t.hideturtle()
        self.t.speed(0)
        self.t.pensize(self.pensize_outer)

        # status turtle
        self.status = turtle.Turtle()
        self.status.hideturtle()
        self.status.penup()
        self.status.goto(0, -self.screen.window_height()/2 + 30)

        # speed up drawing
        self.screen.tracer(False)

    # ---------- Read points (first pass) ----------
    def read_gcode_points(self):
        if not os.path.exists(self.filename):
            raise FileNotFoundError(f"File '{self.filename}' not found in {os.getcwd()}")

        pts = []  # list of (cmd, x, y, z)
        cur_x = cur_y = cur_z = None

        with open(self.filename, "r") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith(";") or line.startswith("("):
                    continue

                mcmd = re.match(r'^(G0+|G1+)\b', line, re.IGNORECASE)
                if not mcmd:
                    continue

                cmd = mcmd.group(1).upper()

                xm = re.search(r'X([-\d.]+)', line, re.IGNORECASE)
                ym = re.search(r'Y([-\d.]+)', line, re.IGNORECASE)
                zm = re.search(r'Z([-\d.]+)', line, re.IGNORECASE)

                if xm:
                    cur_x = float(xm.group(1))
                if ym:
                    cur_y = float(ym.group(1))
                if zm:
                    cur_z = float(zm.group(1))

                # append only if we have valid XY (we need positions to draw)
                if cur_x is not None and cur_y is not None:
                    pts.append((cmd, cur_x, cur_y, cur_z if cur_z is not None else 0.0))

        # detect max positive Z
        max_z = max((p[3] for p in pts), default=0.0)
        min_pos_z = min((p[3] for p in pts if p[3] > 0), default=0.0)
        return pts, max_z, min_pos_z

    # ---------- Segment the points into contiguous loops by Z class ----------
    def segment_points(self, pts, outer_threshold):
        outer_segments: List[Segment] = []
        inner_segments: List[Segment] = []

        cur_seg: Segment = []
        cur_type = None  # 'outer', 'inner', or None

        for cmd, x, y, z in pts:
            # classify this point
            if z is None:
                z = 0.0

            if cmd.startswith('G0'):      # travel move -> break any segment
                if cur_seg and cur_type == 'outer':
                    outer_segments.append(cur_seg)
                elif cur_seg and cur_type == 'inner':
                    inner_segments.append(cur_seg)
                cur_seg = []
                cur_type = None
                continue

            # for G1 moves:
            if z >= outer_threshold and z > 0:
                ptype = 'outer'
            elif z > 0 and z < outer_threshold:
                ptype = 'inner'
            else:
                ptype = None

            if ptype != cur_type:
                # finish previous
                if cur_seg and cur_type == 'outer':
                    outer_segments.append(cur_seg)
                elif cur_seg and cur_type == 'inner':
                    inner_segments.append(cur_seg)
                # start a new one (if ptype not None)
                cur_seg = []
                cur_type = ptype

            # append into current segment if drawing type
            if cur_type in ('outer', 'inner'):
                cur_seg.append((x, y))

        # flush last
        if cur_seg and cur_type == 'outer':
            outer_segments.append(cur_seg)
        elif cur_seg and cur_type == 'inner':
            inner_segments.append(cur_seg)

        return outer_segments, inner_segments

    # ---------- Scale calculation ----------
    def calculate_scale_and_center(self, all_points: List[Point]):
        if not all_points:
            return 1.0, 0.0, 0.0

        xs = [p[0] for p in all_points]
        ys = [p[1] for p in all_points]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)

        center_x = (min_x + max_x) / 2.0
        center_y = (min_y + max_y) / 2.0

        width = max_x - min_x
        height = max_y - min_y
        if width == 0 or height == 0:
            return 1.0, center_x, center_y

        pad = 0.85  # use 85% of the screen
        scale_x = (self.screen.window_width() * pad) / width
        scale_y = (self.screen.window_height() * pad) / height
        scale = min(scale_x, scale_y)
        return scale, center_x, center_y

    def transform(self, x, y, center_x, center_y, scale):
        # flip Y so positive Y goes up on turtle (common gcode -> +Y up or down? user can adjust)
        tx = (x - center_x) * scale
        ty = -(y - center_y) * scale
        return tx, ty

    # ---------- Draw helper ----------
    def draw_segments(self, segments: List[Segment], pencolor: str = "black", pensize: int = 2, close_loop: bool = True, center_x = 0, center_y = 0, scale = 1.0):
        self.t.pencolor(pencolor)
        self.t.pensize(pensize)

        for idx, seg in enumerate(segments):
            if not seg:
                continue
            # skip segments with only 1 point
            if len(seg) < 2:
                continue

            # start
            x0, y0 = seg[0]
            tx0, ty0 = self.transform(x0, y0, center_x, center_y, scale)
            self.t.penup()
            self.t.goto(tx0, ty0)
            self.t.pendown()

            for (x, y) in seg[1:]:
                tx, ty = self.transform(x, y, center_x, center_y, scale)
                self.t.goto(tx, ty)

            if close_loop:
                # go back to first point to close shape
                self.t.goto(tx0, ty0)

            self.t.penup()

    # ---------- main pipeline ----------
    def run(self):
        try:
            pts, max_z, min_pos_z = self.read_gcode_points()
        except FileNotFoundError as e:
            print(e)
            return

        if not pts:
            print("No XY points found in the G-code.")
            return

        # determine threshold for "outer" from max_z
        if max_z <= 0:
            print("No positive Z found in file -> nothing to draw.")
            return

        outer_threshold = max_z * self.outer_fraction
        print(f"Found max Z = {max_z:.6f}, min positive Z = {min_pos_z:.6f}")
        print(f"Using outer_threshold = {outer_threshold:.6f} (outer_fraction={self.outer_fraction})")

        outer_segs, inner_segs = self.segment_points(pts, outer_threshold)
        print(f"Segments detected: outer={len(outer_segs)}, inner={len(inner_segs)}")
        n_outer_pts = sum(len(s) for s in outer_segs)
        n_inner_pts = sum(len(s) for s in inner_segs)
        print(f"Points: outer={n_outer_pts}, inner={n_inner_pts}")

        # If there are no outer segments, abort
        if not outer_segs:
            print("No outer segments found (increase sensitivity or change outer_fraction).")
            return

        # compute scale using outer points (and inner optionally)
        all_points = [p for seg in outer_segs for p in seg]
        if self.draw_inner:
            all_points += [p for seg in inner_segs for p in seg]

        scale, cx, cy = self.calculate_scale_and_center(all_points)

        # update status
        self.status.clear()
        self.status.write("Drawing outline...", align="center", font=("Arial", 14, "normal"))

        # draw outer contours (black)
        self.draw_segments(outer_segs, pencolor="black", pensize=self.pensize_outer, close_loop=True, center_x=cx, center_y=cy, scale=scale)

        # optionally draw inner contours in background color or skip completely
        if self.draw_inner and inner_segs:
            # draw inner contours with background color to "erase" (if you want)
            self.draw_segments(inner_segs, pencolor=self.screen.bgcolor(), pensize=self.pensize_outer, close_loop=True, center_x=cx, center_y=cy, scale=scale)

        # finalize
        self.screen.update()
        self.status.clear()
        self.status.write("Done. Click to close.", align="center", font=("Arial", 14, "normal"))
        self.t.hideturtle()
        self.screen.tracer(True)
        self.screen.exitonclick()


# ----------------- Run -----------------
if __name__ == "__main__":
    # tweak outer_fraction to change which Z values are considered "outer" (higher -> stricter)
    viz = GCodeVisualizer(filename="shiva_gcode.txt", outer_fraction=0.55, pensize_outer=2, draw_inner=False)
    viz.run()
