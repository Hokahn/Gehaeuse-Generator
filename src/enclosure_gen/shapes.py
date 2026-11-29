"""2D outline of an enclosure (rectangle, circle, regular polygon) and wall frames."""
from __future__ import annotations

import math
from dataclasses import dataclass

from build123d import Circle, Plane, Polygon, Pos, Rectangle, RectangleRounded, Sketch, Vector, fillet

from .model import ShapeType

SINK = 0.3                 # columns sink into the wall (no tangent contact)
FACE_ANGLES = {"front": 0.0, "right": 90.0, "back": 180.0, "left": 270.0}


def model_angle_to_dir(angle_deg: float) -> tuple[float, float]:
    """Model angle (0 = front, 90 = right) -> outward unit vector in XY."""
    a = math.radians(angle_deg - 90.0)
    return math.cos(a), math.sin(a)


def rounded_rect(w: float, h: float, r: float) -> Sketch:
    r = min(r, min(w, h) / 2 - 0.01)
    return RectangleRounded(w, h, r) if r > 0.05 else Rectangle(w, h)


@dataclass
class WallFrame:
    n: tuple[float, float]        # outward normal
    t: tuple[float, float]        # along the wall, left -> right seen from outside
    d_inner: float                # centre -> inner wall surface along n
    half_len: float | None        # half length of a flat wall (None = curved)
    angle: float                  # model angle of the normal


@dataclass
class Outline:
    kind: ShapeType
    cx: float
    cy: float
    hx: float = 0.0               # rect: inner half sizes
    hy: float = 0.0
    radius: float = 0.0           # circle: inner radius
    apothem: float = 0.0          # polygon: inner apothem
    n: int = 6
    wall: float = 2.0
    corner_radius: float = 3.0

    # ------------------------------------------------------------------ outline
    @property
    def r_in(self) -> float:
        return max(self.corner_radius - self.wall, 0.0)

    def polygon_points(self, apothem: float) -> list[tuple[float, float]]:
        rc = apothem / math.cos(math.pi / self.n)
        pts = []
        for k in range(self.n):
            th = math.radians(-90 + 360 * k / self.n + 180 / self.n)
            pts.append((self.cx + rc * math.cos(th), self.cy + rc * math.sin(th)))
        return pts

    def sketch(self, offset: float = 0.0) -> Sketch:
        """Outline offset outward from the inner surface (offset = wall -> outer surface)."""
        if self.kind == ShapeType.RECT:
            return Pos(self.cx, self.cy) * rounded_rect(2 * (self.hx + offset), 2 * (self.hy + offset),
                                                        self.r_in + offset)
        if self.kind == ShapeType.CIRCLE:
            return Pos(self.cx, self.cy) * Circle(self.radius + offset)
        sk = Sketch() + Polygon(*self.polygon_points(self.apothem + offset), align=None)
        r = self.r_in + offset
        if r > 0.05:
            sk = fillet(sk.vertices(), r)
        return sk

    # ------------------------------------------------------------------ size
    def outer_size(self) -> tuple[float, float]:
        if self.kind == ShapeType.RECT:
            return 2 * (self.hx + self.wall), 2 * (self.hy + self.wall)
        if self.kind == ShapeType.CIRCLE:
            d = 2 * (self.radius + self.wall)
            return d, d
        pts = self.polygon_points(self.apothem + self.wall)
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return max(xs) - min(xs), max(ys) - min(ys)

    # ------------------------------------------------------------------ walls
    def edge_normal_angles(self) -> list[float]:
        return [(360 * k / self.n) % 360 for k in range(self.n)]

    def wall_frame(self, face: str, angle: float = 0.0) -> WallFrame:
        if face in FACE_ANGLES:
            angle = FACE_ANGLES[face]
        if self.kind == ShapeType.RECT:
            angle = round(angle / 90.0) * 90.0 % 360
            nx, ny = model_angle_to_dir(angle)
            nx, ny = round(nx), round(ny)
            d = self.hx if nx else self.hy
            half = self.hy if nx else self.hx
            return WallFrame((nx, ny), (-ny, nx), d, half, angle)
        if self.kind == ShapeType.POLYGON:
            step = 360.0 / self.n
            angle = round(angle / step) * step % 360
            nx, ny = model_angle_to_dir(angle)
            return WallFrame((nx, ny), (-ny, nx), self.apothem, self.apothem * math.tan(math.pi / self.n), angle)
        nx, ny = model_angle_to_dir(angle)
        return WallFrame((nx, ny), (-ny, nx), self.radius, None, angle % 360)

    def wall_plane(self, face: str, angle: float, u: float, v: float, depth: float, inward: bool = False) -> Plane:
        """Plane on a wall: ``depth`` measured outward from the inner surface.

        Local X runs along the wall (left -> right from outside), local Y is up.
        Normal points outward (or inward if ``inward``).
        """
        f = self.wall_frame(face, angle)
        nx, ny = f.n
        tx, ty = f.t
        o = Vector(self.cx + nx * (f.d_inner + depth) + tx * u, self.cy + ny * (f.d_inner + depth) + ty * u, v)
        if inward:
            return Plane(origin=o, x_dir=(-tx, -ty, 0), z_dir=(-nx, -ny, 0))
        return Plane(origin=o, x_dir=(tx, ty, 0), z_dir=(nx, ny, 0))

    def sagitta(self, chord: float) -> float:
        if self.kind != ShapeType.CIRCLE:
            return 0.0
        r = self.radius + self.wall
        c = min(chord / 2, r)
        return r - math.sqrt(r * r - c * c)

    # ------------------------------------------------------------------ inside tests
    def margin_to_wall(self, x: float, y: float) -> float:
        """Signed distance of a point to the inner wall (positive = inside)."""
        px, py = x - self.cx, y - self.cy
        if self.kind == ShapeType.RECT:
            return min(self.hx - abs(px), self.hy - abs(py))
        if self.kind == ShapeType.CIRCLE:
            return self.radius - math.hypot(px, py)
        return min(self.apothem - (px * nx + py * ny)
                   for nx, ny in (model_angle_to_dir(a) for a in self.edge_normal_angles()))

    # ------------------------------------------------------------------ corner columns
    def column_positions(self, r: float) -> list[tuple[float, float, list[tuple[float, float]]]]:
        """Centres of lid-screw columns and a fill polygon tying each one to the wall."""
        out = []
        o = self.wall / 2          # fills reach into the wall, so they never just touch it
        if self.kind == ShapeType.RECT:
            for sx in (-1, 1):
                for sy in (-1, 1):
                    px, py = self.cx + sx * (self.hx - r + SINK), self.cy + sy * (self.hy - r + SINK)
                    fill = [(px, py), (px + sx * (r + o), py), (px + sx * (r + o), py + sy * (r + o)),
                            (px, py + sy * (r + o))]
                    out.append((px, py, fill))
        elif self.kind == ShapeType.CIRCLE:
            for a in (45, 135, 225, 315):
                ux, uy = math.cos(math.radians(a)), math.sin(math.radians(a))
                px, py = self.cx + ux * (self.radius - r + SINK), self.cy + uy * (self.radius - r + SINK)
                far = self.radius + self.wall / 2
                fill = [(px - uy * r, py + ux * r), (px + uy * r, py - ux * r),
                        (self.cx + ux * far + uy * r, self.cy + uy * far - ux * r),
                        (self.cx + ux * far - uy * r, self.cy + uy * far + ux * r)]
                out.append((px, py, fill))
        else:
            verts = self.polygon_points(self.apothem)
            idx = list(range(self.n)) if self.n <= 6 else list(range(0, self.n, 2))
            normals = [model_angle_to_dir(a) for a in self.edge_normal_angles()]
            for k in idx:
                vx, vy = verts[k]
                ux, uy = vx - self.cx, vy - self.cy
                rc = math.hypot(ux, uy)
                ux, uy = ux / rc, uy / rc
                dist = rc - (r - SINK) / math.cos(math.pi / self.n)
                px, py = self.cx + ux * dist, self.cy + uy * dist
                feet = []
                for nx, ny in (normals[k], normals[(k + 1) % self.n]):
                    s = (px - self.cx) * nx + (py - self.cy) * ny - self.apothem
                    feet.append((px - s * nx + o * nx, py - s * ny + o * ny))
                ov = o / math.cos(math.pi / self.n)
                out.append((px, py, [(vx + ux * ov, vy + uy * ov), feet[0], (px, py), feet[1]]))
        return out

    def column_keepout(self, r: float) -> float:
        """Radius around a column centre that covers column + fill (used to trim the lid lip)."""
        if self.kind == ShapeType.POLYGON:
            return r * max(1.5, 1 / math.cos(math.pi / self.n) + 0.1)
        if self.kind == ShapeType.CIRCLE:
            return max(1.5 * r, math.hypot(r, r + self.wall / 2))
        return 1.5 * r
