"""Build the printable parts of a project (step 1: rectangular box, screwed lid)."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from build123d import (
    Align,
    Box,
    Cylinder,
    Part,
    Pos,
    Rectangle,
    RectangleRounded,
    Rot,
    extrude,
)

from .fasteners import Dome, dome_outer_d, make_dome, table
from .model import MountType, PlacedModule, Project

LIP_WIDTH = 1.2
LID_MOUNTS = (MountType.HEAT_INSERT, MountType.SELF_TAPPING, MountType.HEX_NUT)


@dataclass
class Result:
    parts: dict[str, Part]                     # printable parts in assembled position
    modules: dict[str, Part]                   # simple stand-in blocks for preview / checks
    domes: list[Dome] = field(default_factory=list)
    outer: tuple[float, float, float] = (0, 0, 0)   # outer size L x W x H (assembled)


def _rounded(w: float, h: float, r: float):
    r = min(r, min(w, h) / 2 - 0.01)
    return RectangleRounded(w, h, r) if r > 0.05 else Rectangle(w, h)


def module_to_world(pm: PlacedModule, u: float, v: float) -> tuple[float, float]:
    """Module-local point (from PCB lower-left corner) -> world XY."""
    m = pm.module
    a = math.radians(pm.rotation)
    du, dv = u - m.length / 2, v - m.width / 2
    return pm.x + du * math.cos(a) - dv * math.sin(a), pm.y + du * math.sin(a) + dv * math.cos(a)


def footprint_bbox(pm: PlacedModule) -> tuple[float, float, float, float]:
    m = pm.module
    pts = [module_to_world(pm, u, v) for u in (0, m.length) for v in (0, m.width)]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def module_block(pm: PlacedModule, floor_top: float) -> Part:
    m = pm.module
    blk = Box(m.length, m.width, m.height, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return Pos(pm.x, pm.y, floor_top + pm.standoff) * Rot(0, 0, pm.rotation) * blk


def corner_margin(r_dome: float, clearance: float, wall_gap: float) -> float:
    """Distance module bbox <-> inner wall so a module corner never touches a corner dome."""
    return max(wall_gap + clearance, r_dome + (r_dome + clearance) / math.sqrt(2))


def build(project: Project) -> Result:
    e = project.enclosure
    if not project.modules:
        raise ValueError("Project has no modules")
    if e.lid_mount not in LID_MOUNTS:
        raise ValueError(f"Lid mount {e.lid_mount} not supported for screwed lid")

    # ---------------------------------------------------------------- size
    boxes = [footprint_bbox(pm) for pm in project.modules]
    x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    x1, y1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
    r_dome = dome_outer_d(e.lid_mount, e.lid_thread, e.dome_wall, e.insert_preset) / 2
    margin = corner_margin(r_dome, e.clearance, e.wall_gap)
    li, wi = (x1 - x0) + 2 * margin, (y1 - y0) + 2 * margin
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    hi = max(pm.standoff + pm.module.height for pm in project.modules) + e.top_gap
    lo, wo = li + 2 * e.wall, wi + 2 * e.wall
    h_base = e.floor + hi
    floor_top = e.floor

    # ---------------------------------------------------------------- base shell
    base = Pos(cx, cy, 0) * extrude(_rounded(lo, wo, e.corner_radius), h_base)
    cavity = Pos(cx, cy, floor_top) * extrude(_rounded(li, wi, max(e.corner_radius - e.wall, 0)), hi + 1)
    base = base - cavity

    domes: list[Dome] = []
    # corner columns for the lid screws, merged into the corner
    corners = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = cx + sx * (li / 2 - r_dome), cy + sy * (wi / 2 - r_dome)
            corners.append((px, py, sx, sy))
            d = make_dome(px, py, floor_top, h_base, e.lid_mount, e.lid_thread, e.dome_wall, e.insert_preset)
            fill = Pos(px + sx * r_dome / 2, py + sy * r_dome / 2, floor_top - 0.01) * Box(
                r_dome + 0.02, r_dome + 0.02, hi + 0.01, align=(Align.CENTER, Align.CENTER, Align.MIN)
            )
            d.add = d.add + fill
            domes.append(d)

    # module domes
    for pm in project.modules:
        m = pm.module
        for hole in m.holes:
            hx, hy = module_to_world(pm, hole.x, hole.y)
            domes.append(
                make_dome(
                    hx, hy, floor_top, floor_top + pm.standoff, pm.mount, m.thread, e.dome_wall,
                    e.insert_preset, pcb_hole_d=m.hole_diameter, pcb_thickness=m.pcb_thickness,
                )
            )

    for d in domes:
        base = base + d.add
    for d in domes:
        if d.cut is not None:
            base = base - d.cut

    # ---------------------------------------------------------------- lid
    lid = Pos(cx, cy, h_base) * extrude(_rounded(lo, wo, e.corner_radius), e.lid)
    lip_o = (li - 2 * e.clearance, wi - 2 * e.clearance)
    lip_i = (lip_o[0] - 2 * LIP_WIDTH, lip_o[1] - 2 * LIP_WIDTH)
    r_in = max(e.corner_radius - e.wall - e.clearance, 0)
    lip = Pos(cx, cy, h_base - e.lid_lip) * (
        extrude(_rounded(*lip_o, r_in), e.lid_lip + 0.01)
        - extrude(_rounded(*lip_i, max(r_in - LIP_WIDTH, 0)), e.lid_lip + 0.01)
    )
    # no lip where the corner columns are
    for px, py, sx, sy in corners:
        s = 2 * r_dome + e.clearance
        lip = lip - Pos(px + sx * (r_dome - s / 2), py + sy * (r_dome - s / 2), h_base - e.lid_lip - 1) * Box(
            s, s, e.lid_lip + 2, align=(Align.CENTER, Align.CENTER, Align.MIN)
        )
    lid = lid + lip
    hole_d = table()["clearance_holes"][e.lid_thread.split()[0]]
    for px, py, _, _ in corners:
        lid = lid - Pos(px, py, h_base - 1) * Cylinder(hole_d / 2, e.lid + 2, align=(Align.CENTER, Align.CENTER, Align.MIN))

    modules = {f"{i + 1}_{pm.module.name}": module_block(pm, floor_top) for i, pm in enumerate(project.modules)}
    return Result(
        parts={"Unterteil": base, "Deckel": lid},
        modules=modules,
        domes=domes,
        outer=(lo, wo, h_base + e.lid),
    )
