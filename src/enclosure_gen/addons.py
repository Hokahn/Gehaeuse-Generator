"""Add-on parts: printed feet, recesses for rubber feet, magnets, tripod nut, handle."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from build123d import Align, Axis, Cylinder, Part, Plane, Pos, Rectangle, RegularPolygon, Rot, Sketch, extrude, fillet

from .fasteners import make_dome, table
from .layout import Geometry
from .model import Addon, MountType, ShapeType

TRIPOD_NUT_AF = 11.1          # 1/4"-20 hex nut, across flats
TRIPOD_NUT_T = 5.6
TRIPOD_HOLE = 6.8
HANDLE_H = 25.0
HANDLE_W = 12.0
HANDLE_T = 6.0
HANDLE_FOOT = 12.0
C = (Align.CENTER, Align.CENTER, Align.MIN)


@dataclass
class AddonResult:
    base_add: list[Part] = field(default_factory=list)
    base_cut: list[Part] = field(default_factory=list)
    lid_cut: list[Part] = field(default_factory=list)
    parts: dict[str, Part] = field(default_factory=dict)
    bosses: list[tuple[str, Part]] = field(default_factory=list)   # for the collision check
    notes: list[tuple[str, dict]] = field(default_factory=list)


def corner_points(geo: Geometry, inset: float) -> list[tuple[float, float]]:
    ol = geo.outline
    if ol.kind == ShapeType.RECT:
        hx, hy = ol.hx + ol.wall - inset, ol.hy + ol.wall - inset
        return [(ol.cx + sx * hx, ol.cy + sy * hy) for sx in (-1, 1) for sy in (-1, 1)]
    r = (ol.radius if ol.kind == ShapeType.CIRCLE else ol.apothem) + ol.wall - inset
    return [(ol.cx + r * math.cos(math.radians(a)), ol.cy + r * math.sin(math.radians(a)))
            for a in (45, 135, 225, 315)]


def handle_part(length: float) -> Part:
    """Arch handle lying along X, feet at z=0, M3 heat-set insert bores from below."""
    prof = Sketch() + Pos(0, HANDLE_H / 2) * Rectangle(length, HANDLE_H)
    inner = Pos(0, (HANDLE_H - HANDLE_T) / 2 - 0.01) * Rectangle(
        length - 2 * HANDLE_FOOT, HANDLE_H - HANDLE_T + 0.02)
    prof = prof - inner
    prof = fillet(prof.vertices().filter_by_position(Axis.Y, HANDLE_H - 0.1, HANDLE_H + 0.1),
                  HANDLE_T * 0.9)
    part = extrude(Plane.XZ * prof, amount=HANDLE_W / 2, both=True)
    for s in (-1, 1):
        d = make_dome(s * (length / 2 - HANDLE_FOOT / 2), 0, 0, 8.0, MountType.HEAT_INSERT, "M3", 1.6)
        part -= Rot(180, 0, 0) * Pos(0, 0, -8.0) * d.cut       # bore from the underside
    return part


def build_addons(addons: list[Addon], geo: Geometry, wall_min: float) -> AddonResult:
    res = AddonResult()
    ft = geo.floor_top
    for a in addons:
        if a.kind == "feet":
            for x, y in corner_points(geo, a.inset):
                res.base_add.append(Pos(x, y, -a.h) * Cylinder(a.d / 2, a.h + 0.01, align=C))
        elif a.kind == "foot_recess":
            depth = min(a.h, ft - wall_min)
            if depth < 0.3:
                res.notes.append(("check_recess_floor", {"floor": ft}))
                continue
            for x, y in corner_points(geo, a.inset):
                res.base_cut.append(Pos(x, y, -0.01) * Cylinder(a.d / 2, depth + 0.01, align=C))
        elif a.kind == "magnets":
            boss_h = max(a.h + 1.0 - ft, 0.6)
            # sunk 0.3 mm into the walls, so the boss never touches a wall only tangentially
            for x, y in corner_points(geo, geo.outline.wall + a.d / 2 + 1.6 - 0.3):
                boss = Pos(x, y, ft - 0.01) * Cylinder(a.d / 2 + 1.6, boss_h + 0.01, align=C)
                res.base_add.append(boss)
                res.bosses.append(("Magnet", boss))
                res.base_cut.append(Pos(x, y, -0.01) * Cylinder(a.d / 2, a.h + 0.01, align=C))
        elif a.kind == "tripod":
            r_nut = TRIPOD_NUT_AF / math.sqrt(3) + 0.15
            boss_h = TRIPOD_NUT_T + 1.2
            boss = Pos(a.x, a.y, ft - 0.01) * Cylinder(r_nut + 2.4, boss_h + 0.01, align=C)
            res.base_add.append(boss)
            res.bosses.append(("Stativ", boss))
            res.base_cut.append(Pos(a.x, a.y, ft + boss_h - TRIPOD_NUT_T - 0.2) *
                                extrude(RegularPolygon(r_nut, 6), TRIPOD_NUT_T + 0.3))
            res.base_cut.append(Pos(a.x, a.y, -1) * Cylinder(TRIPOD_HOLE / 2, ft + boss_h + 2, align=C))
        elif a.kind == "handle":
            res.parts["Griff"] = Pos(a.x, a.y, geo.z_top) * handle_part(a.length)
            hole = table()["clearance_holes"]["M3"]
            for s in (-1, 1):
                res.lid_cut.append(Pos(a.x + s * (a.length / 2 - HANDLE_FOOT / 2), a.y, geo.lid_inner_z - 1) *
                                   Cylinder(hole / 2, geo.z_top - geo.lid_inner_z + 2, align=C))
    return res
