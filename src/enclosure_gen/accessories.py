"""Mounting accessories: wall tabs, TS35 DIN-rail clip, separate brackets."""
from __future__ import annotations

import math

from build123d import Align, Box, Circle, Cone, Cylinder, Part, Plane, Polygon, Pos, Rectangle, extrude

from .fasteners import make_dome, table
from .layout import Geometry

# TS35 x 7.5 rail (EN 60715): 35 mm wide, flanges 1 mm thick
RAIL_HALF = 17.5
CLIP_SPACER = 2.0
CLIP_DEPTH = 4.8           # from the mounting face down to the bottom of the hooks
LIP_TOP = 3.3              # 0.3 mm play behind the 1 mm flange
HOOK_T = 2.0
BEAM_T = 1.6
CLIP_LEN = 30.0
DIN_PLATE_T = 4.0
BRACKET_T = 5.0


def din_clip(length: float = CLIP_LEN) -> Part:
    """Clip for a horizontal TS35 rail along X, hanging below Z=0.

    One fixed hook (-Y) and one flexible latch (+Y). The latch is a beam lying in the clip
    plane, so it bends sideways when the rail is pressed in (low strain, prints without support
    when the part is printed with the clip facing up).
    """
    L = length
    x0 = -L / 2
    y_out = -(RAIL_HALF + 0.2 + HOOK_T)
    # spacer from the fixed hook to the latch anchor (the rail flanges rest against its underside)
    body = Pos(x0, y_out, -CLIP_SPACER) * Box(L, 16.0 - y_out, CLIP_SPACER, align=(Align.MIN, Align.MIN, Align.MIN))
    # fixed hook
    leg = Pos(x0, y_out, -CLIP_DEPTH) * Box(L, HOOK_T, CLIP_DEPTH, align=(Align.MIN, Align.MIN, Align.MIN))
    lip = Pos(x0, y_out, -CLIP_DEPTH) * Box(L, HOOK_T + 1.5, CLIP_DEPTH - LIP_TOP,
                                            align=(Align.MIN, Align.MIN, Align.MIN))
    # latch: anchor block + free beam + chamfered lip
    yb0 = RAIL_HALF + 0.2
    # anchor: bridge above the flange (spacer height only) + full-height post outside the rail
    anchor = Pos(x0, 16.0, -CLIP_SPACER) * Box(4.0, yb0 + BEAM_T - 16.0, CLIP_SPACER,
                                               align=(Align.MIN, Align.MIN, Align.MIN))
    anchor += Pos(x0, yb0, -CLIP_DEPTH) * Box(4.0, BEAM_T, CLIP_DEPTH, align=(Align.MIN, Align.MIN, Align.MIN))
    beam = Pos(x0 + 4.0, yb0, -CLIP_DEPTH) * Box(L - 4.0, BEAM_T, CLIP_DEPTH - 1.0,
                                                 align=(Align.MIN, Align.MIN, Align.MIN))
    tri = Polygon((yb0 + 0.01, -LIP_TOP), (yb0 - 1.5, -LIP_TOP), (yb0 + 0.01, -CLIP_DEPTH), align=None)
    latch_lip = Pos(x0 + 4.0, 0, 0) * extrude(Plane.YZ * tri, amount=L - 4.0)
    return body + leg + lip + anchor + beam + latch_lip


def _tab_2d(x_edge: float, sx: int, y: float, screw_d: float):
    ext = 2.5 * screw_d + 3.0
    wid = 3.0 * screw_d + 4.0
    xc = x_edge + sx * ext / 2
    shape = Pos(xc - sx * 1.0, y) * Rectangle(ext + 2.0, wid) + Pos(x_edge + sx * (ext - wid / 2), y) * Circle(wid / 2)
    xh = x_edge + sx * (ext - wid / 2)
    return shape - Pos(xh, y) * Circle(screw_d / 2), (xh, y)


def wall_tabs(geo: Geometry, screw_d: float, thickness: float, z0: float = 0.0) -> Part:
    """Two screw tabs left and right, flush with the bottom."""
    ol = geo.outline
    lo, _ = ol.outer_size()
    tabs = None
    for sx in (-1, 1):
        sk, _ = _tab_2d(ol.cx + sx * (lo / 2 - 1.0), sx, ol.cy, screw_d)
        t = Pos(0, 0, z0) * extrude(sk, thickness)
        tabs = t if tabs is None else tabs + t
    return tabs


def floor_screw_positions(geo: Geometry, avoid: list[tuple[float, float, float]], max_x: float | None = None,
                          max_y: float = 1e9) -> list[tuple[float, float]]:
    """Two positions in the floor for screwing the enclosure onto a bracket."""
    ol = geo.outline
    hx = ol.hx if ol.hx else (ol.radius or ol.apothem) * 0.6
    dx = hx - 6.0
    if max_x is not None:
        dx = min(dx, max_x)
    dx = max(dx, 4.0)
    out = []
    for sx in (-1, 1):
        best = None
        for dy in (0, 5, -5, 10, -10, 15, -15, 20, -20):
            if abs(dy) > max_y:
                continue
            x, y = ol.cx + sx * dx, ol.cy + dy
            if all(math.hypot(x - ax, y - ay) >= ar + 4.0 for ax, ay, ar in avoid):
                best = (x, y)
                break
        out.append(best or (ol.cx + sx * dx, ol.cy))
    return out


def floor_screw_cut(geo: Geometry, x: float, y: float, thread: str) -> Part:
    """Through hole plus countersink from inside (flat head screw from inside the box)."""
    d = table()["clearance_holes"][thread.split()[0]]
    head = 2 * float(thread.split()[0].lstrip("M")) + 0.4
    hole = Pos(x, y, -1) * Cylinder(d / 2, geo.floor_top + 2, align=(Align.CENTER, Align.CENTER, Align.MIN))
    sink_h = (head - d) / 2
    sink = Pos(x, y, geo.floor_top - sink_h) * Cone(d / 2, head / 2, sink_h + 0.01,
                                                    align=(Align.CENTER, Align.CENTER, Align.MIN))
    return hole + sink


def bracket(geo: Geometry, screws, mount, thread, preset, dome_wall, kind: str,
            screw_d: float = 4.5) -> Part:
    """Separate part below the enclosure (Z < 0): wall bracket or DIN-rail holder."""
    ol = geo.outline
    if kind == "din":
        xs = [abs(x - ol.cx) for x, _ in screws]
        L = max(CLIP_LEN, 2 * max(xs) + 12.0)
        plate = Pos(ol.cx, ol.cy, -DIN_PLATE_T) * Box(L, 42.0, DIN_PLATE_T, align=(Align.CENTER, Align.CENTER, Align.MIN))
        plate += Pos(ol.cx, ol.cy, -DIN_PLATE_T) * din_clip(L)
        top_z, z0 = 0.0, -DIN_PLATE_T - CLIP_SPACER
    else:
        plate = Pos(0, 0, -BRACKET_T) * extrude(ol.sketch(ol.wall), BRACKET_T)
        plate += wall_tabs(geo, screw_d, 3.0, -BRACKET_T)
        top_z, z0 = 0.0, -BRACKET_T
    for x, y in screws:
        d = make_dome(x, y, z0, top_z, mount, thread, dome_wall, preset)
        if d.cut is not None:
            plate -= d.cut
    return plate
