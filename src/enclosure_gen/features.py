"""Cutouts (manual, templates, connector-linked) and ventilation slots."""
from __future__ import annotations

import math
from dataclasses import dataclass

from build123d import Circle, Part, Plane, Pos, Rectangle, Rot, Sketch, SlotOverall, extrude

from .layout import SIDE_DIRS, Geometry, module_location, to_world, world_dir
from .model import WALL_FACES, Cutout, PlacedModule, Project, ShapeType, Vent
from .settings import cutout_templates
from .shapes import FACE_ANGLES, rounded_rect


@dataclass
class FacePlane:
    plane: Plane            # in the middle of the material, normal outward
    thickness: float
    part: str               # "base", "lid" or "both"


def face_plane(geo: Geometry, face: str, angle: float, u: float, v: float, chord: float = 0.0) -> FacePlane:
    ol = geo.outline
    if face in WALL_FACES:
        t = ol.wall + ol.sagitta(chord)
        return FacePlane(ol.wall_plane(face, angle, u, v, ol.wall / 2), t, "both")
    if face == "lid":
        z = geo.lid_inner_z + geo.lid_t / 2
        return FacePlane(Plane(origin=(u, v, z), x_dir=(1, 0, 0), z_dir=(0, 0, 1)), geo.lid_t, "lid")
    z = geo.floor_top / 2
    return FacePlane(Plane(origin=(u, v, z), x_dir=(1, 0, 0), z_dir=(0, 0, -1)), geo.floor_top, "base")


def cutout_sketch(c: Cutout) -> Sketch:
    if c.shape == "round":
        sk = Circle(c.d / 2)
    elif c.shape == "slot":
        sk = SlotOverall(max(c.w, c.h), min(c.w, c.h))
        if c.h > c.w:
            sk = Rot(0, 0, 90) * sk
    else:
        sk = rounded_rect(c.w, c.h, c.r)
    return Rot(0, 0, c.rotation) * sk if c.rotation else sk


def cutout_extent(c: Cutout) -> float:
    return c.d if c.shape == "round" else max(c.w, c.h)


def cutter(geo: Geometry, c: Cutout) -> tuple[Part, str]:
    fp = face_plane(geo, c.face, c.angle, c.x, c.y, cutout_extent(c))
    # on walls reach 2.5 mm inside, so the lid lip gets a notch at the opening too
    extra = 2.5 if c.face in WALL_FACES else 1.0
    return extrude(fp.plane * cutout_sketch(c), amount=fp.thickness / 2 + extra, both=True), fp.part


def cutout_body(geo: Geometry, c: Cutout) -> Part | None:
    """Space the part behind the cutout needs inside the enclosure (for the collision check)."""
    if c.body_d <= 0 or c.body_depth <= 0:
        return None
    ol = geo.outline
    if c.face in WALL_FACES:
        pl = ol.wall_plane(c.face, c.angle, c.x, c.y, 0.0, inward=True)
    elif c.face == "lid":
        pl = Plane(origin=(c.x, c.y, geo.lid_inner_z), x_dir=(1, 0, 0), z_dir=(0, 0, -1))
    else:
        pl = Plane(origin=(c.x, c.y, geo.floor_top), x_dir=(1, 0, 0), z_dir=(0, 0, 1))
    return extrude(pl * Circle(c.body_d / 2), amount=c.body_depth)


def apply_template(c: Cutout, name: str) -> Cutout:
    t = cutout_templates().get(name)
    if not t:
        return c
    c.template = name
    c.shape = t["shape"]
    c.d = t.get("d", c.d)
    c.w = t.get("w", c.w)
    c.h = t.get("h", c.h)
    c.r = t.get("r", 0.0)
    body = t.get("body") or {}
    c.body_d = body.get("d", 0.0)
    c.body_depth = body.get("depth", 0.0)
    return c


# ---------------------------------------------------------------------- connector cutouts
def port_cutouts(p: Project, geo: Geometry) -> tuple[list[Cutout], list[tuple[str, dict]]]:
    """Cutouts for the connectors on the sides the user marked as 'must reach outside'."""
    out: list[Cutout] = []
    notes: list[tuple[str, dict]] = []
    ol = geo.outline
    for pm in p.modules:
        if not pm.auto_cutouts or not pm.port_sides:
            continue
        m = pm.module
        loc = module_location(pm, ol, geo.floor_top, geo.lid_inner_z)
        for side in pm.port_sides:
            ports = [pt for pt in m.ports if pt.side == side]
            if not ports:
                notes.append(("check_no_port_data", {"module": m.name, "side": side}))
                continue
            for pt in ports:
                L, W = m.length, m.width
                top = m.pcb_thickness + pt.b
                local = {"-y": (pt.a - L / 2, -W / 2, top), "+y": (pt.a - L / 2, W / 2, top),
                         "-x": (-L / 2, pt.a - W / 2, top), "+x": (L / 2, pt.a - W / 2, top),
                         "top": (pt.a - L / 2, pt.b - W / 2, m.height)}[side]
                P = to_world(loc, local)
                d = world_dir(loc, SIDE_DIRS[side])
                c = Cutout(label=f"{m.name}: {pt.name}")
                if pt.template:
                    apply_template(c, pt.template)
                    c.body_d = c.body_depth = 0.0
                if pt.w > 0 and pt.h > 0:
                    c.shape, c.w, c.h = "rect", pt.w, pt.h
                if side == "top" or abs(d.Z) > 0.9:
                    if d.Z > 0.9:
                        c.face, c.x, c.y = "lid", P.X, P.Y
                    elif d.Z < -0.9:
                        c.face, c.x, c.y = "floor", P.X, P.Y
                    else:
                        continue
                    c.rotation = pm.rotation if c.shape != "round" else 0.0
                    out.append(c)
                    continue
                if pm.surface not in ("floor", "lid"):
                    notes.append(("check_port_not_wall", {"module": m.name, "port": pt.name}))
                    continue
                ang = (math.degrees(math.atan2(d.Y, d.X)) + 90.0) % 360
                if ol.kind == ShapeType.RECT:
                    face = min(FACE_ANGLES, key=lambda f: min(abs(FACE_ANGLES[f] - ang), 360 - abs(FACE_ANGLES[f] - ang)))
                    c.face, c.angle = face, FACE_ANGLES[face]
                else:
                    c.face, c.angle = "wall", ang
                frame = ol.wall_frame(c.face, c.angle)
                if frame.n[0] * d.X + frame.n[1] * d.Y < 0.99:
                    notes.append(("check_port_not_wall", {"module": m.name, "port": pt.name}))
                    continue
                c.x = (P.X - ol.cx) * frame.t[0] + (P.Y - ol.cy) * frame.t[1]
                c.y = P.Z
                out.append(c)
    return out, notes


# ---------------------------------------------------------------------- vents
def vent_sketch(v: Vent) -> Sketch:
    area = Circle(v.d / 2) if v.area == "circle" else Rectangle(v.w, v.h)
    size = (v.d if v.area == "circle" else math.hypot(v.w, v.h)) + 2
    pitch = v.slot_width + v.bar_width
    n = int(size / pitch) + 2
    slots = Sketch() + [Rot(0, 0, v.slot_angle) * Pos(0, k * pitch) * Rectangle(2 * size, v.slot_width)
                        for k in range(-n, n + 1)]
    res = area & slots
    # keep only slots with their full width (no thin slivers at the edge of the area)
    keep = [f for f in res.faces()
            if (Rot(0, 0, -v.slot_angle) * f).bounding_box().size.Y >= 0.95 * v.slot_width
            and f.area > v.slot_width * v.slot_width]
    return Sketch() + keep if keep else Sketch()


def vent_cutter(geo: Geometry, v: Vent) -> tuple[Part | None, str]:
    sk = vent_sketch(v)
    if not sk.faces():
        return None, "base"
    chord = v.d if v.area == "circle" else v.w
    fp = face_plane(geo, v.face, v.angle, v.x, v.y, chord)
    return extrude(fp.plane * sk, amount=fp.thickness / 2 + 1.0, both=True), fp.part
