"""Enclosure size, module transforms and automatic placement."""
from __future__ import annotations

import math
from dataclasses import dataclass

from build123d import Location, Pos, Rot, Vector

from .fasteners import dome_outer_d
from .model import LidType, PlacedModule, Project, ShapeType, Side
from .shapes import Outline, model_angle_to_dir

SLIDE_RIM = 1.2            # top rim that holds a sliding lid
SLIDE_LEDGE = 1.5          # how far rim and ledge reach into the cavity
MIN_INNER = 10.0
SIDE_DIRS: dict[str, tuple[float, float, float]] = {
    "-x": (-1, 0, 0), "+x": (1, 0, 0), "-y": (0, -1, 0), "+y": (0, 1, 0), "top": (0, 0, 1)}


@dataclass
class Geometry:
    outline: Outline
    floor_top: float
    z_split: float          # top of the base = bottom of the lid (slide: base is full height)
    z_top: float            # top of the closed enclosure
    lid_inner_z: float      # underside of the lid plate
    hi: float               # inner height
    r_dome: float           # radius of the lid screw columns (0 = none)
    columns: list
    lid_t: float = 2.0      # thickness of the lid plate

    @property
    def outer(self) -> tuple[float, float, float]:
        lo, wo = self.outline.outer_size()
        return lo, wo, self.z_top


# ---------------------------------------------------------------------- module transforms
def module_location(pm: PlacedModule, outline: Outline | None, floor_top: float, lid_inner_z: float) -> Location:
    """Location of the module frame: origin = PCB centre at the PCB underside, +Z away from the surface."""
    if pm.surface == "floor":
        return Pos(pm.x, pm.y, floor_top + pm.standoff) * Rot(0, 0, pm.rotation)
    if pm.surface == "lid":
        return Pos(pm.x, pm.y, lid_inner_z - pm.standoff) * Rot(180, 0, 0) * Rot(0, 0, pm.rotation)
    plane = outline.wall_plane(pm.surface, pm.angle, pm.x, pm.y, 0.0, inward=True)
    return Location(plane) * Pos(0, 0, pm.standoff) * Rot(0, 0, pm.rotation)


def local_point(pm: PlacedModule, u: float, v: float, z: float = 0.0) -> tuple[float, float, float]:
    """Datasheet coordinates (from the PCB lower-left corner) -> module frame."""
    return u - pm.module.length / 2, v - pm.module.width / 2, z


def to_world(loc: Location, p: tuple[float, float, float]) -> Vector:
    return (loc * Pos(*p)).position


def world_dir(loc: Location, d: tuple[float, float, float]) -> Vector:
    return to_world(loc, d) - to_world(loc, (0, 0, 0))


def flat_location(pm: PlacedModule) -> Location:
    """Transform in XY only (for footprints of floor / lid modules)."""
    if pm.surface == "lid":
        return Pos(pm.x, pm.y, 0) * Rot(180, 0, 0) * Rot(0, 0, pm.rotation)
    return Pos(pm.x, pm.y, 0) * Rot(0, 0, pm.rotation)


def module_extents(pm: PlacedModule) -> tuple[float, float, float, float]:
    """Local footprint incl. connectors sticking out over the PCB edge (x0, y0, x1, y1)."""
    m = pm.module
    ov = {s: max([pt.overhang for pt in m.ports if pt.side == s] + [0.0]) for s in ("-x", "+x", "-y", "+y")}
    return (-m.length / 2 - ov["-x"], -m.width / 2 - ov["-y"], m.length / 2 + ov["+x"], m.width / 2 + ov["+y"])


def footprint(pm: PlacedModule) -> list[tuple[float, float]]:
    loc = flat_location(pm)
    x0, y0, x1, y1 = module_extents(pm)
    pts = [to_world(loc, (x, y, 0)) for x in (x0, x1) for y in (y0, y1)]
    return [(p.X, p.Y) for p in pts]


def bbox2d(pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def port_world_dirs(pm: PlacedModule) -> list[tuple[float, float]]:
    """Horizontal outward directions of the module's connector sides (floor / lid modules)."""
    loc = flat_location(pm)
    out = []
    for s in pm.port_sides:
        if s == "top":
            continue
        d = world_dir(loc, SIDE_DIRS[s])
        out.append((round(d.X, 6), round(d.Y, 6)))
    return out


# ---------------------------------------------------------------------- distances
def rect_point_distance(rect: tuple[float, float, float, float], x: float, y: float) -> float:
    x0, y0, x1, y1 = rect
    dx = max(x0 - x, 0, x - x1)
    dy = max(y0 - y, 0, y - y1)
    return math.hypot(dx, dy)


def poly_circle_clear(pts, cx, cy, r) -> bool:
    """True if the circle does not touch the convex polygon ``pts`` (module footprint)."""
    # point inside polygon?
    inside = True
    n = len(pts)
    order = _convex_order(pts)
    for i in range(n):
        ax, ay = order[i]
        bx, by = order[(i + 1) % n]
        if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) < 0:
            inside = False
    if inside:
        return False
    for i in range(n):
        if _seg_dist(order[i], order[(i + 1) % n], (cx, cy)) < r:
            return False
    return True


def _convex_order(pts):
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    return sorted(pts, key=lambda p: math.atan2(p[1] - cy, p[0] - cx))


def _seg_dist(a, b, p) -> float:
    ax, ay = a
    bx, by = b
    px, py = p
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(ax + t * dx - px, ay + t * dy - py)


# ---------------------------------------------------------------------- geometry
def compute_geometry(p: Project) -> Geometry:
    e = p.enclosure
    clr = e.clearance
    r_dome = dome_outer_d(e.lid_mount, e.lid_thread, e.dome_wall, e.insert_preset) / 2 \
        if e.lid_type == LidType.SCREW else 0.0
    flat = [pm for pm in p.modules if pm.surface in ("floor", "lid")]
    walls = [pm for pm in p.modules if pm.surface not in ("floor", "lid")]

    # laser panels sit inside the wall: reserve sheet thickness + play + rib
    panel_room = {WALL_DIRS[lp.face]: lp.thickness + clr + 1.6 for lp in p.panels if lp.face in WALL_DIRS}

    def gap(pm: PlacedModule, d: tuple[float, float]) -> float:
        dirs = port_world_dirs(pm)
        g = e.port_gap if any(abs(a - d[0]) < 1e-3 and abs(b - d[1]) < 1e-3 for a, b in dirs) else e.wall_gap
        return g + panel_room.get((round(d[0]), round(d[1])), 0.0)

    if e.auto_size:
        if flat:
            ext = {"x0": [], "y0": [], "x1": [], "y1": []}
            for pm in flat:
                x0, y0, x1, y1 = bbox2d(footprint(pm))
                ext["x0"].append(x0 - gap(pm, (-1, 0)))
                ext["x1"].append(x1 + gap(pm, (1, 0)))
                ext["y0"].append(y0 - gap(pm, (0, -1)))
                ext["y1"].append(y1 + gap(pm, (0, 1)))
            x0, x1 = min(ext["x0"]) - clr, max(ext["x1"]) + clr
            y0, y1 = min(ext["y0"]) - clr, max(ext["y1"]) + clr
        else:
            x0, y0, x1, y1 = -30.0, -20.0, 30.0, 20.0
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        hx, hy = max((x1 - x0) / 2, MIN_INNER), max((y1 - y0) / 2, MIN_INNER)
        for pm in walls:   # wall modules need room along their wall
            half = max(pm.module.length, pm.module.width) / 2 + e.wall_gap
            if pm.surface in ("front", "back"):
                hx = max(hx, abs(pm.x) + half)
            elif pm.surface in ("left", "right"):
                hy = max(hy, abs(pm.x) + half)
        ol = Outline(e.shape, cx, cy, wall=e.wall, corner_radius=e.corner_radius, n=e.sides)
        if e.shape == ShapeType.RECT:
            ol.hx, ol.hy = hx, hy
        else:
            corners = [(c, pm) for pm in flat for c in footprint(pm)]
            if e.shape == ShapeType.CIRCLE:
                ol.radius = max([math.hypot(x - cx, y - cy) + e.wall_gap for (x, y), _ in corners] + [MIN_INNER]) + clr
                for pm in walls:
                    ol.radius = max(ol.radius, max(pm.module.length, pm.module.width) / 2 + e.wall_gap + 5)
            else:
                ol.apothem = MIN_INNER
                for a in ol.edge_normal_angles():
                    nx, ny = model_angle_to_dir(a)
                    for (x, y), pm in corners:
                        ol.apothem = max(ol.apothem, (x - cx) * nx + (y - cy) * ny + gap(pm, (nx, ny)) + clr)
                for pm in walls:
                    ol.apothem = max(ol.apothem, (abs(pm.x) + max(pm.module.length, pm.module.width) / 2
                                                  + e.wall_gap) / math.tan(math.pi / e.sides))
        if r_dome > 0:   # grow until the lid screw columns are clear of all modules
            prints = [footprint(pm) for pm in flat]
            flush = {d for pm in flat for d in port_world_dirs(pm)}     # walls with connectors at them
            for _ in range(400):
                cols = ol.column_positions(r_dome)
                hit = [(x, y) for x, y, _ in cols if not all(poly_circle_clear(fp, x, y, r_dome + clr) for fp in prints)]
                if not hit:
                    break
                if e.shape != ShapeType.RECT:
                    ol.radius += 0.5
                    ol.apothem += 0.5
                    continue
                # rectangle: move only the wall next to the blocked column, preferably one without connectors
                x, y = hit[0]
                sx = 1 if x > ol.cx else -1
                sy = 1 if y > ol.cy else -1
                if (float(sx), 0.0) in flush and (0.0, float(sy)) not in flush:
                    ol.hy += 0.25
                    ol.cy += sy * 0.25
                else:
                    ol.hx += 0.25
                    ol.cx += sx * 0.25
    else:
        ol = Outline(e.shape, 0.0, 0.0, wall=e.wall, corner_radius=e.corner_radius, n=e.sides)
        ol.hx, ol.hy = e.length / 2 - e.wall, e.width / 2 - e.wall
        ol.radius = e.diameter / 2 - e.wall
        ol.apothem = e.diameter / 2 - e.wall

    # ------------------------------------------------------------------ heights
    floor_top = e.floor
    need_floor = max([pm.standoff + pm.module.height for pm in p.modules if pm.surface == "floor"] + [0])
    need_lid = max([pm.standoff + pm.module.height for pm in p.modules if pm.surface == "lid"] + [0])
    need_wall = max([pm.y + max(pm.module.length, pm.module.width) / 2 - floor_top for pm in walls] + [0])
    hi = max(need_floor + e.top_gap + need_lid, need_wall + e.wall_gap, MIN_INNER)
    if e.lid_type == LidType.SLIDE:
        extra = 2 * e.clearance + e.lid + SLIDE_RIM
        if not e.auto_height:
            hi = e.height - floor_top - extra
        zl = floor_top + hi
        z_top = zl + extra
        geo = Geometry(ol, floor_top, z_top, z_top, zl + e.clearance, hi, 0.0, [])
    else:
        if not e.auto_height:
            hi = e.height - floor_top - e.lid
        lid_bottom = floor_top + hi
        z_split = max(lid_bottom - e.lid_height, floor_top + 1.0)
        geo = Geometry(ol, floor_top, z_split, lid_bottom + e.lid, lid_bottom, hi, r_dome, [])
    geo.lid_t = e.lid
    if r_dome > 0:
        geo.columns = ol.column_positions(r_dome)
    return geo


# ---------------------------------------------------------------------- auto placement
WALL_DIRS = {"front": (0, -1), "back": (0, 1), "left": (-1, 0), "right": (1, 0)}


def _rotation_for(side: str, target: tuple[float, float]) -> float:
    sx, sy, _ = SIDE_DIRS[side]
    return round(math.degrees(math.atan2(target[1], target[0]) - math.atan2(sy, sx))) % 360


def _local_bbox(pm: PlacedModule) -> tuple[float, float, float, float]:
    """Footprint bbox relative to the module centre for the current rotation."""
    x, y = pm.x, pm.y
    pm.x = pm.y = 0.0
    bb = bbox2d(footprint(pm))
    pm.x, pm.y = x, y
    return bb


def _size(pm: PlacedModule) -> tuple[float, float]:
    """Footprint size (dx, dy) incl. connectors for the current rotation."""
    x0, y0, x1, y1 = _local_bbox(pm)
    return x1 - x0, y1 - y0


OPPOSITE = {"-x": "+x", "+x": "-x", "-y": "+y", "+y": "-y"}


def auto_place(p: Project) -> None:
    """Arrange floor modules: connector sides against walls, the rest packed in the middle.

    For every module with connector sides all four walls are tried (greedy), keeping the
    arrangement with the smallest floor area. Round and polygonal enclosures get the outline
    around the result. Afterwards the size is automatic and modules can still be moved by hand.
    """
    e = p.enclosure
    mods = [pm for pm in p.modules if pm.surface == "floor"]
    if not mods:
        return
    assign: dict[int, str] = {}
    for i, pm in enumerate(mods):
        sides = [s for s in pm.port_sides if s != "top"]
        if not sides:
            pm.rotation = 0 if pm.module.length >= pm.module.width else 90
            assign[i] = "free"
        elif len(sides) >= 2 and OPPOSITE[sides[0]] in sides:
            pm.rotation = _rotation_for(sides[0], (-1, 0))
            assign[i] = "span_x"
    order = sorted((i for i in range(len(mods)) if i not in assign),
                   key=lambda i: -mods[i].module.length * mods[i].module.width)
    for i in order:
        side = [s for s in mods[i].port_sides if s != "top"][0]
        best = None
        for wall in WALL_DIRS:
            assign[i] = wall
            mods[i].rotation = _rotation_for(side, WALL_DIRS[wall])
            area = _arrange(e, mods, assign)
            if best is None or area < best[0] - 1e-6:
                best = (area, wall)
        assign[i] = best[1]
        mods[i].rotation = _rotation_for(side, WALL_DIRS[best[1]])
    _arrange(e, mods, assign)
    e.auto_size = True


def _arrange(e, mods: list[PlacedModule], assign: dict[int, str]) -> float:
    """Place the modules of ``assign`` (index -> wall / span_x / free); returns the inner floor area."""
    g = e.wall_gap
    groups: dict[str, list[PlacedModule]] = {k: [] for k in (*WALL_DIRS, "span_x", "free")}
    for i, k in assign.items():
        groups[k].append(mods[i])
    corner = 0.0
    if e.lid_type == LidType.SCREW:
        corner = dome_outer_d(e.lid_mount, e.lid_thread, e.dome_wall, e.insert_preset) + e.clearance

    size = {id(m): _size(m) for m in mods}

    def sz(m):
        return size[id(m)]

    def row_len(ms, horizontal=True):
        return sum((sz(m)[0] if horizontal else sz(m)[1]) for m in ms) + g * max(len(ms) - 1, 0)

    def row_depth(ms, horizontal=True):
        return max([(sz(m)[1] if horizontal else sz(m)[0]) for m in ms] + [0])

    # free modules: shelf packing, roughly square
    free = sorted(groups["free"], key=lambda m: -sz(m)[1])
    area = sum(sz(m)[0] * sz(m)[1] for m in free)
    target = max([math.sqrt(area) * 1.3] + [sz(m)[0] for m in free] + [0])
    shelves, cur, cur_w = [], [], 0.0
    for m in free:
        w = sz(m)[0]
        if cur and cur_w + g + w > target:
            shelves.append(cur)
            cur, cur_w = [], 0.0
        cur.append(m)
        cur_w += (g if cur_w else 0) + w
    if cur:
        shelves.append(cur)
    spans = groups["span_x"]
    center_w = max([row_len(s) for s in shelves] + [sz(m)[0] for m in spans] + [0])
    center_d = sum(row_depth(s) for s in shelves) + sum(sz(m)[1] for m in spans) \
        + g * max(len(shelves) + len(spans) - 1, 0)

    fr, bk, lf, rt = groups["front"], groups["back"], groups["left"], groups["right"]
    lw, rw = row_depth(lf, False), row_depth(rt, False)
    inner_w = max(row_len(fr) + 2 * corner, row_len(bk) + 2 * corner,
                  lw + rw + center_w + g * (bool(lf) + bool(rt)) + 2 * e.port_gap)
    fd, bd = row_depth(fr), row_depth(bk)
    mid_d = max(row_len(lf, False) + (0 if fr else corner) + (0 if bk else corner),
                row_len(rt, False) + (0 if fr else corner) + (0 if bk else corner), center_d)
    inner_d = fd + bd + mid_d + g * (bool(fr) + bool(bk)) + 2 * e.port_gap
    X0, Y0 = -inner_w / 2, -inner_d / 2

    def place(m, x0, y0):
        bx0, by0, _, _ = _local_bbox(m)
        m.x, m.y = x0 - bx0, y0 - by0

    x = X0 + corner + (inner_w - 2 * corner - row_len(fr)) / 2
    for m in fr:
        place(m, x, Y0 + e.port_gap)
        x += sz(m)[0] + g
    x = X0 + corner + (inner_w - 2 * corner - row_len(bk)) / 2
    for m in bk:
        place(m, x, -Y0 - e.port_gap - sz(m)[1])
        x += sz(m)[0] + g
    mid_y0 = Y0 + e.port_gap + fd + (g if fr else 0)
    for col, x_at in ((lf, lambda m: X0 + e.port_gap), (rt, lambda m: -X0 - e.port_gap - sz(m)[0])):
        y = mid_y0 + (0 if fr else corner)
        for m in col:
            place(m, x_at(m), y)
            y += sz(m)[1] + g
    cx0 = X0 + e.port_gap + (lw + g if lf else 0)
    cx1 = -X0 - e.port_gap - (rw + g if rt else 0)
    y = mid_y0 + (mid_d - center_d) / 2
    for m in spans:
        place(m, (cx0 + cx1) / 2 - sz(m)[0] / 2, y)
        y += sz(m)[1] + g
    for s in shelves:
        x = (cx0 + cx1) / 2 - row_len(s) / 2
        for m in s:
            place(m, x, y)
            x += sz(m)[0] + g
        y += row_depth(s) + g
    return inner_w * inner_d
