"""Build all printable parts of a project."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from build123d import Align, Box, Cylinder, Location, Part, Plane, Polygon, Pos, Rot, extrude

from . import accessories as acc
from .fasteners import Dome, make_dome, table
from .features import cutout_body, cutter, port_cutouts, vent_cutter
from .layout import SLIDE_LEDGE, SLIDE_RIM, Geometry, compute_geometry, local_point, module_location
from .model import Attach, Cutout, LidType, MountType, PlacedModule, Project, ShapeType
from .settings import cutout_templates, materials
from .shapes import FACE_ANGLES

LIP_WIDTH = 1.2
LID_MOUNTS = (MountType.HEAT_INSERT, MountType.SELF_TAPPING, MountType.HEX_NUT)
CLIP_T = 1.4
CLIP_HOOK_H = 1.2
CLIP_W = 6.0
BEAD_R = 1.0


class BuildError(ValueError):
    """Error with a translation key, shown to the user."""

    def __init__(self, key: str, **kw):
        super().__init__(key)
        self.key, self.kw = key, kw


@dataclass
class Result:
    project: Project
    geo: Geometry
    parts: dict[str, Part]                       # printable parts, assembled position
    modules: dict[str, Part]                     # module stand-ins (PCB + parts + connectors)
    module_locs: dict[str, tuple[PlacedModule, Location]] = field(default_factory=dict)
    domes: list[tuple[str, Dome]] = field(default_factory=list)     # (module name / "lid", dome)
    cutouts: list[Cutout] = field(default_factory=list)              # manual + automatic
    bodies: dict[str, Part] = field(default_factory=dict)            # space behind cutouts
    notes: list[tuple[str, dict]] = field(default_factory=list)      # hints for the check list
    snap_depth: float = 0.0
    floor_screws: list[tuple[float, float]] = field(default_factory=list)
    panels: dict = field(default_factory=dict)                       # name -> laser.PanelResult
    bosses: list = field(default_factory=list)                       # add-on bosses (collisions)

    @property
    def outer(self) -> tuple[float, float, float]:
        return self.geo.outer


def _prism(pts, z0: float, h: float) -> Part:
    return Pos(0, 0, z0) * extrude(Polygon(*pts, align=None), h)


def _strain_depth(strain: float, length: float, thickness: float, cap: float) -> float:
    """Allowed snap overlap for a cantilever: y = strain * 2 L^2 / (3 t)."""
    return max(0.25, min(cap, strain * 2 * length ** 2 / (3 * thickness)))


# ---------------------------------------------------------------------- module stand-ins
def module_solid(pm: PlacedModule) -> Part:
    """Simplified module in its own frame: PCB slab with holes, parts block, connectors."""
    m = pm.module
    pcb = Box(m.length, m.width, m.pcb_thickness, align=(Align.CENTER, Align.CENTER, Align.MIN))
    for h in m.holes:
        x, y, _ = local_point(pm, h.x, h.y)
        pcb -= Pos(x, y, -1) * Cylinder(m.hole_diameter / 2, m.pcb_thickness + 2, align=(Align.CENTER, Align.CENTER, Align.MIN))
    ef = min(m.edge_free, min(m.length, m.width) / 2 - 0.5)
    solid = pcb
    if m.height - m.pcb_thickness > 0.05:
        parts = Pos(0, 0, m.pcb_thickness) * Box(m.length - 2 * ef, m.width - 2 * ef, m.height - m.pcb_thickness,
                                                 align=(Align.CENTER, Align.CENTER, Align.MIN))
        for h in m.holes:   # boards keep the area around mounting holes free (screw heads, pins)
            x, y, _ = local_point(pm, h.x, h.y)
            parts -= Pos(x, y, 0) * Cylinder(m.hole_diameter / 2 + 2.2, m.height + 1,
                                             align=(Align.CENTER, Align.CENTER, Align.MIN))
        solid += parts
    tmpl = cutout_templates()
    for pt in m.ports:
        if pt.side == "top":
            continue
        t = tmpl.get(pt.template, {})
        w = (pt.w or t.get("w") or t.get("d") or 6.0) - 0.8
        h = (pt.h or t.get("h") or t.get("d") or 4.0) - 0.8
        depth = 6.0 + pt.overhang
        zc = m.pcb_thickness + pt.b
        z0 = max(m.pcb_thickness, zc - h / 2)
        hh = max(zc + h / 2 - z0, 0.5)
        if pt.side in ("-y", "+y"):
            s = -1 if pt.side == "-y" else 1
            yc = s * (m.width / 2 + pt.overhang - depth / 2)
            solid += Pos(pt.a - m.length / 2, yc, z0) * Box(w, depth, hh, align=(Align.CENTER, Align.CENTER, Align.MIN))
        else:
            s = -1 if pt.side == "-x" else 1
            xc = s * (m.length / 2 + pt.overhang - depth / 2)
            solid += Pos(xc, pt.a - m.width / 2, z0) * Box(depth, w, hh, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return solid


# ---------------------------------------------------------------------- clip mount
def _clip_positions(pm: PlacedModule) -> list[tuple[str, float]]:
    m = pm.module
    tmpl = cutout_templates()

    def free(side, a):
        for pt in m.ports:
            if pt.side != side:
                continue
            t = tmpl.get(pt.template, {})
            w = pt.w or t.get("w") or t.get("d") or 8.0
            if abs(pt.a - a) < w / 2 + CLIP_W / 2 + 1.0:
                return False
        return True

    def cands(side):
        length = m.length if side in ("-y", "+y") else m.width
        fr = (0.5,) if length < 50 else (0.25, 0.75)
        alts = (0.5, 0.35, 0.65, 0.2, 0.8)
        out = []
        for f in fr:
            for f2 in ((f,) + alts):
                if free(side, f2 * length):
                    out.append(f2 * length)
                    break
        return out

    for pair in (("-y", "+y"), ("-x", "+x")):
        a, b = cands(pair[0]), cands(pair[1])
        if a and b:
            return [(pair[0], x) for x in a] + [(pair[1], x) for x in b]
    return [("-y", m.length / 2), ("+y", m.length / 2)]


def clip_mount(pm: PlacedModule, clearance: float, strain: float) -> Part:
    """Support pads + snap clips gripping the PCB edge, in the module frame."""
    m = pm.module
    so = pm.standoff
    pads = None
    inset = 3.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            p = Pos(sx * (m.length / 2 - inset), sy * (m.width / 2 - inset), -so - 0.01) * Cylinder(
                2.0, so + 0.01, align=(Align.CENTER, Align.CENTER, Align.MIN))
            pads = p if pads is None else pads + p
    post_len = so + m.pcb_thickness + clearance + CLIP_HOOK_H
    delta = _strain_depth(strain, post_len, CLIP_T, min(0.8, m.edge_free - 0.2))
    z_hook = m.pcb_thickness + clearance
    out = pads
    for side, a in _clip_positions(pm):
        if side in ("-y", "+y"):
            hp, s = m.width / 2, a - m.length / 2
        else:
            hp, s = m.length / 2, a - m.width / 2
        phi = {"-y": 0, "+x": 90, "+y": 180, "-x": 270}[side]
        if side in ("+y", "-x"):
            s = -s
        y_in = -hp - clearance
        post = Pos(s, y_in - CLIP_T, -so - 0.01) * Box(CLIP_W, CLIP_T, post_len + 0.01,
                                                       align=(Align.CENTER, Align.MIN, Align.MIN))
        tri = Polygon((y_in - 0.01, z_hook), (y_in + clearance + delta, z_hook), (y_in - 0.01, z_hook + CLIP_HOOK_H),
                      align=None)
        hook = Pos(s - CLIP_W / 2, 0, 0) * extrude(Plane.YZ * tri, amount=CLIP_W)
        out += Rot(0, 0, phi) * (post + hook)
    return out


# ---------------------------------------------------------------------- main build
def build(p: Project) -> Result:
    lid_panel_def = next((lp for lp in p.panels if lp.face == "lid"), None)
    wall_panels = [lp for lp in p.panels if lp.face != "lid"]
    if lid_panel_def is not None:
        if p.enclosure.lid_type == LidType.SNAP:
            raise BuildError("err_laser_lid_snap")
        p = p.model_copy(deep=True)            # the lid becomes as thick as the sheet
        p.enclosure.lid = lid_panel_def.thickness
        p.enclosure.lid_height = 0.0
    if wall_panels and p.enclosure.shape != ShapeType.RECT:
        raise BuildError("err_laser_wall_rect")
    if any(lp.face == "front" for lp in wall_panels) and p.enclosure.lid_type == LidType.SLIDE:
        raise BuildError("err_laser_slide_front")
    e = p.enclosure
    if e.lid_type == LidType.SLIDE and e.shape != ShapeType.RECT:
        raise BuildError("err_slide_rect")
    if e.lid_type == LidType.SCREW and e.lid_mount not in LID_MOUNTS:
        raise BuildError("err_lid_mount")
    for pm in p.modules:
        if pm.surface not in ("floor", "lid") and e.shape == ShapeType.CIRCLE:
            raise BuildError("err_wall_module_circle", module=pm.module.name)
        if pm.surface in FACE_ANGLES and e.shape != ShapeType.RECT:
            pm.surface, pm.angle = "wall", FACE_ANGLES[pm.surface]
    geo = compute_geometry(p)
    ol = geo.outline
    clr = e.clearance
    mat = materials().get(e.material, materials()["PLA"])
    res = Result(project=p, geo=geo, parts={}, modules={})

    outer2d, inner2d = ol.sketch(ol.wall), ol.sketch(0)

    # ------------------------------------------------------------------ base shell
    base = extrude(outer2d, geo.z_split) - Pos(0, 0, geo.floor_top) * extrude(inner2d, geo.z_split)
    lid: Part | None = None

    laser_lid = lid_panel_def is not None
    if e.lid_type == LidType.SLIDE:
        base, lid = _slide(geo, e, base, grip=not laser_lid)
    else:
        lid = Pos(0, 0, geo.z_split) * extrude(outer2d, geo.z_top - geo.z_split)
        if geo.lid_inner_z - geo.z_split > 0.05:
            lid -= Pos(0, 0, geo.z_split - 0.01) * extrude(inner2d, geo.lid_inner_z - geo.z_split + 0.01)
        lip_h = e.lid_lip if e.lid_type == LidType.SCREW else max(e.lid_lip, 6.0)
        lip_h = max(min(lip_h, geo.z_split - geo.floor_top - 2.0), 1.0)
        lip = Pos(0, 0, geo.z_split - lip_h) * (
            extrude(ol.sketch(-clr), lip_h + 0.01) - extrude(ol.sketch(-clr - LIP_WIDTH), lip_h + 0.01))
        if geo.lid_inner_z - geo.z_split > 0.05:
            # tray lid: a ring inside the lid wall carries the lip
            ring_h = min(1.5, geo.lid_inner_z - geo.z_split)
            lip += Pos(0, 0, geo.z_split) * (extrude(ol.sketch(0.05), ring_h)
                                             - extrude(ol.sketch(-clr - LIP_WIDTH), ring_h))
        if e.lid_type == LidType.SCREW:
            base, lid, lip = _screw_columns(geo, e, base, lid, lip, res, counterbore=not laser_lid)
        else:
            base, lip = _snap(geo, e, base, lip, lip_h, mat, res)
        lid += lip

    # ------------------------------------------------------------------ module mounts
    for i, pm in enumerate(p.modules):
        name = f"{i + 1}_{pm.module.name}"
        loc = module_location(pm, ol, geo.floor_top, geo.lid_inner_z)
        res.module_locs[name] = (pm, loc)
        res.modules[name] = loc * module_solid(pm)
        target_is_lid = pm.surface == "lid"
        if pm.mount == MountType.CLIP:
            add = loc * clip_mount(pm, clr, mat["snap_strain"])
            if target_is_lid:
                lid += add
            else:
                base += add
            continue
        m = pm.module
        thread = pm.thread or m.thread
        for h in m.holes:
            x, y, _ = local_point(pm, h.x, h.y)
            d = make_dome(x, y, -pm.standoff, 0.0, pm.mount, thread, e.dome_wall, e.insert_preset,
                          pcb_hole_d=m.hole_diameter, pcb_thickness=m.pcb_thickness)
            d.add = loc * d.add
            d.cut = loc * d.cut if d.cut is not None else None
            res.domes.append((name, d))
            if target_is_lid:
                lid += d.add
                lid = lid - d.cut if d.cut is not None else lid
            else:
                base += d.add
                base = base - d.cut if d.cut is not None else base

    # ------------------------------------------------------------------ cutouts and vents
    auto, notes = port_cutouts(p, geo)
    res.notes += notes
    res.cutouts = list(p.cutouts) + auto
    for k, c in enumerate(res.cutouts):
        cut, where = cutter(geo, c)
        if where in ("base", "both"):
            base -= cut
        if where in ("lid", "both") and lid is not None:
            lid -= cut
        body = cutout_body(geo, c)
        if body is not None:
            res.bodies[c.label or f"{c.template or c.shape} #{k + 1}"] = body
    for v in p.vents:
        cut, where = vent_cutter(geo, v)
        if cut is None:
            continue
        if where in ("base", "both"):
            base -= cut
        if where in ("lid", "both") and lid is not None:
            lid -= cut

    # ------------------------------------------------------------------ laser panels in the walls
    from . import laser
    for lp in wall_panels:
        pr, opening, ribs, keep = laser.wall_panel(p, geo, lp, clr)
        base = base - opening + ribs
        if lid is not None:
            lid -= keep
        res.panels[pr.name] = pr

    # ------------------------------------------------------------------ add-on parts
    from .addons import build_addons
    ad = build_addons(p.addons, geo, max(1.2, mat["min_wall"]))
    for a in ad.base_add:
        base += a
    for c in ad.base_cut:
        base -= c
    for c in ad.lid_cut:
        if lid is not None:
            lid -= c
    res.bosses = ad.bosses
    res.notes += ad.notes

    # ------------------------------------------------------------------ mounting accessories
    mo = p.mounting
    if mo.wall_tabs == Attach.INTEGRATED:
        base += acc.wall_tabs(geo, mo.tab_screw_d, max(3.0, e.floor))
    if mo.din_rail == Attach.INTEGRATED:
        base += Pos(ol.cx, ol.cy, 0) * acc.din_clip(min(acc.CLIP_LEN, ol.outer_size()[0] - 4))
    separate = []
    if mo.wall_tabs == Attach.SEPARATE:
        separate.append(("Wandhalter", "wall"))
    if mo.din_rail == Attach.SEPARATE:
        separate.append(("Hutschienenhalter", "din"))
    if separate:
        avoid = [(d.add.center().X, d.add.center().Y, d.outer_d / 2) for _, d in res.domes]
        avoid += [(x, y, geo.r_dome) for x, y, _ in geo.columns]
        din = any(k == "din" for _, k in separate)
        res.floor_screws = acc.floor_screw_positions(geo, avoid, max_x=40.0 if din else None,
                                                     max_y=12.0 if din else 1e9)
        for x, y in res.floor_screws:
            base -= acc.floor_screw_cut(geo, x, y, mo.bracket_thread)
        for name, kind in separate:
            res.parts[name] = acc.bracket(geo, res.floor_screws, mo.bracket_mount, mo.bracket_thread,
                                          e.insert_preset, e.dome_wall, kind, mo.tab_screw_d)

    res.parts = {"Unterteil": base, "Deckel": lid, **res.parts, **ad.parts}
    if laser_lid:
        pr = laser.lid_panel(res.parts.pop("Deckel"), geo, lid_panel_def)
        res.panels[pr.name] = pr
    return res


# ---------------------------------------------------------------------- lid variants
def _screw_columns(geo: Geometry, e, base: Part, lid: Part, lip: Part, res: Result, counterbore: bool = True):
    ol = geo.outline
    r = geo.r_dome
    clr = e.clearance
    hole_d = table()["clearance_holes"][e.lid_thread.split()[0]]
    head_d = 2 * float(e.lid_thread.split()[0].lstrip("M")) + 0.8
    tray = geo.lid_inner_z - geo.z_split > 0.05
    keep = ol.column_keepout(r) + clr
    outer = extrude(ol.sketch(ol.wall - 0.05), geo.z_top + 1)    # fills never poke out of the wall
    for px, py, fill in geo.columns:
        d = make_dome(px, py, geo.floor_top, geo.z_split, e.lid_mount, e.lid_thread, e.dome_wall, e.insert_preset)
        base += d.add + (_prism(fill, geo.floor_top - 0.01, geo.z_split - geo.floor_top + 0.01) & outer)
        if d.cut is not None:
            base -= d.cut
        res.domes.append(("lid", d))
        lip -= Pos(px, py, geo.z_split - 50) * Cylinder(keep, 51, align=(Align.CENTER, Align.CENTER, Align.MIN))
        if tray:
            lid += Pos(px, py, geo.z_split) * Cylinder(r, geo.lid_inner_z - geo.z_split + 0.01,
                                                       align=(Align.CENTER, Align.CENTER, Align.MIN))
            lid += _prism(fill, geo.z_split, geo.lid_inner_z - geo.z_split + 0.01) & outer
        lid -= Pos(px, py, geo.z_split - 1) * Cylinder(hole_d / 2, geo.z_top - geo.z_split + 2,
                                                       align=(Align.CENTER, Align.CENTER, Align.MIN))
        cb = (geo.z_top - geo.z_split) - 2.0 if tray else (geo.lid_t - 1.2 if geo.lid_t >= 3 else 0.0)
        if cb > 0.3 and counterbore:
            lid -= Pos(px, py, geo.z_top - cb) * Cylinder(head_d / 2, cb + 1,
                                                         align=(Align.CENTER, Align.CENTER, Align.MIN))
    return base, lid, lip


def _wall_frames(ol):
    if ol.kind == ShapeType.RECT:
        return [ol.wall_frame(f) for f in ("front", "right", "back", "left")]
    if ol.kind == ShapeType.POLYGON:
        return [ol.wall_frame("wall", a) for a in ol.edge_normal_angles()]
    return [ol.wall_frame("wall", a) for a in (0, 90, 180, 270)]


def _snap(geo: Geometry, e, base: Part, lip: Part, lip_h: float, mat: dict, res: Result):
    """Snap beads on the lid lip, matching grooves in the base wall, relief slits."""
    ol = geo.outline
    clr = e.clearance
    # the groove may not make the wall thinner than allowed
    delta = _strain_depth(mat["snap_strain"], lip_h, LIP_WIDTH, min(0.8, ol.wall - max(1.2, mat["min_wall"])))
    res.snap_depth = delta
    zc = geo.z_split - lip_h / 2
    for f in _wall_frames(ol):
        half = f.half_len if f.half_len is not None else ol.radius * 0.35
        seg = min(25.0, 0.8 * half)
        nx, ny = f.n
        tx, ty = f.t
        axis_d = f.d_inner - clr + delta - BEAD_R
        cx, cy = ol.cx + nx * axis_d, ol.cy + ny * axis_d
        pl = Plane(origin=(cx - tx * seg / 2, cy - ty * seg / 2, zc), x_dir=(nx, ny, 0), z_dir=(tx, ty, 0))
        lip += extrude(pl * _circle(BEAD_R), amount=seg)
        plg = Plane(origin=(cx - tx * (seg / 2 + clr), cy - ty * (seg / 2 + clr), zc), x_dir=(nx, ny, 0),
                    z_dir=(tx, ty, 0))
        base -= extrude(plg * _circle(BEAD_R + clr), amount=seg + 2 * clr)
        for s in (-1, 1):   # slits so the bead section can flex
            sx, sy = ol.cx + nx * (f.d_inner - clr - LIP_WIDTH / 2) + tx * s * (seg / 2 + 1.5), \
                     ol.cy + ny * (f.d_inner - clr - LIP_WIDTH / 2) + ty * s * (seg / 2 + 1.5)
            ang = math.degrees(math.atan2(ty, tx))
            lip -= Pos(sx, sy, geo.z_split - lip_h - 1) * Rot(0, 0, ang) * Box(
                1.0, LIP_WIDTH + 2, lip_h + 1, align=(Align.CENTER, Align.CENTER, Align.MIN))
    # pry notch at the front
    f = ol.wall_frame("front", 0)
    nx, ny = f.n
    base -= Pos(ol.cx + nx * (f.d_inner + ol.wall / 2), ol.cy + ny * (f.d_inner + ol.wall / 2), geo.z_split - 1.2) * \
        Box(10.0 if f.n[0] == 0 else ol.wall + 2, ol.wall + 2 if f.n[0] == 0 else 10.0, 2.0,
            align=(Align.CENTER, Align.CENTER, Align.MIN))
    return base, lip


def _circle(r):
    from build123d import Circle
    return Circle(r)


def _slide(geo: Geometry, e, base: Part, grip: bool = True):
    """Sliding lid (rectangular only): ledge + top rim on back/left/right, open front."""
    ol = geo.outline
    clr = e.clearance
    g = SLIDE_LEDGE
    zl = geo.lid_inner_z - clr
    inner = ol.sketch(0)
    front_cut = Pos(ol.cx, ol.cy - ol.hy - 50 + g, -1) * Box(2 * ol.hx + 10, 100, geo.z_top + 2,
                                                            align=(Align.CENTER, Align.CENTER, Align.MIN))
    ledge = (Pos(0, 0, zl - g) * (extrude(inner, g) - extrude(ol.sketch(-g), g))) - front_cut
    rim = (Pos(0, 0, geo.z_top - SLIDE_RIM) * (extrude(inner, SLIDE_RIM) - extrude(ol.sketch(-g), SLIDE_RIM))) - front_cut
    base = base + ledge + rim
    # open the front wall above the ledge
    base -= Pos(ol.cx, ol.cy - ol.hy - ol.wall / 2, zl) * Box(2 * ol.hx, ol.wall + 2, geo.z_top,
                                                             align=(Align.CENTER, Align.CENTER, Align.MIN))
    y0 = ol.cy - ol.hy - ol.wall
    y1 = ol.cy + ol.hy - clr
    w = 2 * ol.hx - 2 * clr
    from .shapes import rounded_rect
    plate = Pos(ol.cx, (y0 + y1) / 2, geo.lid_inner_z) * extrude(rounded_rect(w, y1 - y0, max(ol.r_in - clr, 0)),
                                                                 geo.lid_t)
    grip_cut = Pos(ol.cx, y0 + 4.0, geo.lid_inner_z + geo.lid_t - 0.8) * Box(min(20.0, w - 6), 2.0, 1.0,
                                                                          align=(Align.CENTER, Align.CENTER, Align.MIN))
    return base, (plate - grip_cut) if grip else plate
