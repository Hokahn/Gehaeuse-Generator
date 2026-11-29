"""Checks before export: watertight, build volume, wall thickness, collisions."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import trimesh

from .enclosure import LIP_WIDTH, Result
from .export import print_orientation
from .model import WALL_FACES, Attach, LidType, MountType
from .settings import materials

OK, WARN, ERROR = "ok", "warn", "error"
MIN_OVERLAP = 0.5           # mm^3 – smaller overlaps are numerical noise / touching faces


@dataclass
class Check:
    level: str
    key: str
    params: dict


def to_mesh(part, tol: float = 0.05) -> trimesh.Trimesh:
    verts, tris = part.tessellate(tol, 0.2)
    v = np.array([(p.X, p.Y, p.Z) for p in verts], dtype=float)
    m = trimesh.Trimesh(vertices=v, faces=np.array(tris, dtype=np.int64), process=True)
    m.merge_vertices()
    return m


def _overlap(a, b) -> float:
    try:
        ba, bb = a.bounding_box(), b.bounding_box()
        if ba.max.X < bb.min.X or bb.max.X < ba.min.X or ba.max.Y < bb.min.Y or bb.max.Y < ba.min.Y \
                or ba.max.Z < bb.min.Z or bb.max.Z < ba.min.Z:
            return 0.0
        inter = a & b
        return sum(s.volume for s in inter.solids()) if inter.solids() else 0.0
    except Exception:
        return 0.0


def run_checks(res: Result, build_volume: tuple[float, float, float]) -> list[Check]:
    p = res.project
    e = p.enclosure
    out: list[Check] = []
    mat = materials().get(e.material, materials()["PLA"])
    min_wall = max(1.2, mat["min_wall"])

    # 1. watertight / valid
    for name, part in res.parts.items():
        if part is None:
            continue
        mesh = to_mesh(part)
        ok = part.is_valid and mesh.is_watertight and mesh.is_winding_consistent and len(part.solids()) == 1
        out.append(Check(OK if ok else ERROR, "check_watertight_ok" if ok else "check_watertight_fail",
                         {"part": name, "n": len(part.solids())}))

    # 2. build volume
    bx, by, bz = build_volume
    for name, part in res.parts.items():
        bb = print_orientation(name, part).bounding_box()
        sx, sy, sz = bb.size.X, bb.size.Y, bb.size.Z
        fits = sz <= bz and ((sx <= bx and sy <= by) or (sx <= by and sy <= bx))
        out.append(Check(OK if fits else ERROR, "check_volume_ok" if fits else "check_volume_fail",
                         {"part": name, "size": f"{sx:.0f} × {sy:.0f} × {sz:.0f}", "vol": f"{bx:.0f} × {by:.0f} × {bz:.0f}"}))

    # 3. wall thickness
    thin = []
    for label, val in (("wall", e.wall), ("floor", e.floor), ("lid", e.lid)):
        if val < min_wall:
            thin.append((label, val))
    for owner, d in res.domes:
        w = (d.outer_d - d.bore_d) / 2
        if w < 1.2 - 1e-6:
            thin.append((f"Dome {owner}", w))
    if e.lid_type == LidType.SNAP:
        rest = e.wall - res.snap_depth
        if rest < min_wall:
            thin.append(("snap_groove", rest))
    if e.lid_type != LidType.SLIDE and LIP_WIDTH < 1.2:
        thin.append(("lip", LIP_WIDTH))
    for v in p.vents:
        if v.bar_width < min_wall:
            thin.append((f"vent_bar {v.face}", v.bar_width))
    # cutouts too close to each other on the same face
    cs = res.cutouts
    for i in range(len(cs)):
        for j in range(i + 1, len(cs)):
            a, b = cs[i], cs[j]
            if a.face != b.face or (a.face == "wall" and abs(a.angle - b.angle) > 1):
                continue
            (wa, ha), (wb, hb) = _half(a), _half(b)
            gap = max(abs(a.x - b.x) - wa - wb, abs(a.y - b.y) - ha - hb)
            if 0 < gap < min_wall:
                thin.append((f"{_name(a)} ↔ {_name(b)}", gap))
    # material left below a wall cutout (bottom edge of the enclosure)
    for c in cs:
        if c.face in WALL_FACES:
            low = c.y - _half(c)[1]
            if 0 < low < min_wall:
                thin.append((f"{_name(c)}", low))
    if thin:
        for label, val in thin:
            out.append(Check(ERROR, "check_thin", {"what": label, "val": f"{val:.2f}", "min": min_wall}))
    else:
        out.append(Check(OK, "check_thin_ok", {"min": min_wall}))

    # 4. collisions
    hits = 0
    for mname, msolid in res.modules.items():
        for pname, part in res.parts.items():
            v = _overlap(msolid, part)
            if v > MIN_OVERLAP:
                out.append(Check(ERROR, "check_collision", {"a": mname, "b": pname, "v": f"{v:.1f}"}))
                hits += 1
    for pname, pr in res.panels.items():
        for mname, msolid in res.modules.items():
            v = _overlap(msolid, pr.solid)
            if v > MIN_OVERLAP:
                out.append(Check(ERROR, "check_collision", {"a": mname, "b": pname, "v": f"{v:.1f}"}))
                hits += 1
    names = list(res.modules)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            v = _overlap(res.modules[names[i]], res.modules[names[j]])
            if v > MIN_OVERLAP:
                out.append(Check(ERROR, "check_collision", {"a": names[i], "b": names[j], "v": f"{v:.1f}"}))
                hits += 1
    for bname, body in res.bodies.items():
        for mname, msolid in res.modules.items():
            v = _overlap(body, msolid)
            if v > MIN_OVERLAP:
                out.append(Check(ERROR, "check_collision", {"a": bname, "b": mname, "v": f"{v:.1f}"}))
                hits += 1
        for owner, boss in res.bosses:
            v = _overlap(body, boss)
            if v > MIN_OVERLAP:
                out.append(Check(ERROR, "check_collision", {"a": bname, "b": owner, "v": f"{v:.1f}"}))
                hits += 1
        for owner, d in res.domes:
            v = _overlap(body, d.add)
            if v > MIN_OVERLAP:
                out.append(Check(ERROR, "check_collision", {"a": bname, "b": f"Dome {owner}", "v": f"{v:.1f}"}))
                hits += 1
    # modules must be inside the enclosure
    ol = res.geo.outline
    for mname, msolid in res.modules.items():
        bb = msolid.bounding_box()
        pts = [(bb.min.X, bb.min.Y), (bb.max.X, bb.min.Y), (bb.min.X, bb.max.Y), (bb.max.X, bb.max.Y)]
        if min(ol.margin_to_wall(x, y) for x, y in pts) < -ol.wall - 0.5 or bb.max.Z > res.geo.z_top:
            out.append(Check(ERROR, "check_outside", {"module": mname}))
            hits += 1
    if not hits:
        out.append(Check(OK, "check_collision_ok", {}))

    # laser panels: cutouts must lie inside the frame opening
    for pname, pr in res.panels.items():
        if pr.panel.face == "lid":
            continue
        w, h = pr.size
        ow, oh = w - 2 * pr.panel.border, h - 2 * pr.panel.border
        zc = res.geo.floor_top + h / 2
        for c in res.cutouts:
            if c.face != pr.panel.face:
                continue
            hw, hh = _half(c)
            if abs(c.x) + hw > ow / 2 or abs(c.y - zc) + hh > oh / 2:
                out.append(Check(WARN, "check_cutout_frame", {"cutout": _name(c), "panel": pname}))
    # 5. hints
    for key, params in res.notes:
        out.append(Check(WARN, key, params))
    if p.mounting.din_rail == Attach.INTEGRATED:
        out.append(Check(WARN, "check_din_support", {}))
    if p.mounting.din_rail != Attach.NONE and ol.outer_size()[1] < 40:
        out.append(Check(WARN, "check_din_narrow", {}))
    for pm in p.modules:
        if pm.mount != MountType.CLIP and not pm.module.holes:
            out.append(Check(WARN, "check_no_holes", {"module": pm.module.name}))
        if not pm.module.verified and pm.module.origin in ("library", "online"):
            out.append(Check(WARN, "check_unverified", {"module": pm.module.name}))
    return out


def _half(c) -> tuple[float, float]:
    """Half width / height of a cutout on its face (rotation 90/270 swaps them)."""
    if c.shape == "round":
        return c.d / 2, c.d / 2
    w, h = c.w / 2, c.h / 2
    return (h, w) if round(c.rotation / 90) % 2 else (w, h)


def _name(c) -> str:
    return c.label or c.template or c.shape


def has_errors(checks: list[Check]) -> bool:
    return any(c.level == ERROR for c in checks)
