"""Panels from sheet material (acrylic, plywood) for the laser cutter, exported as SVG.

Wall panels (rectangular enclosures): the printed wall keeps a frame with an opening; the panel
sits behind the frame on the inside, held by ribs on the floor and at both ends and by the lid
on top. Lid panel: the whole lid is one flat panel.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from build123d import Axis, ExportSVG, Face, Location, Part, Plane, Pos, Rectangle, Sketch, Unit, extrude, offset

from .features import cutout_sketch, vent_sketch
from .layout import Geometry
from .model import LaserPanel, Project
from .shapes import SINK

RIB_T = 1.6
RIB_H = 3.0


@dataclass
class PanelResult:
    name: str
    face2d: Sketch | Face      # outline with holes, in its own XY plane (for the SVG)
    solid: Part                # in assembled position (preview, collisions, assembly STEP)
    panel: LaserPanel
    size: tuple[float, float]


def panel_name(face: str) -> str:
    return {"front": "Platte_vorne", "back": "Platte_hinten", "left": "Platte_links",
            "right": "Platte_rechts", "lid": "Platte_Deckel"}[face]


def wall_panel_size(geo: Geometry, face: str, clearance: float) -> tuple[float, float, float]:
    """Width, height and centre height of a wall panel."""
    ol = geo.outline
    half = ol.hx if face in ("front", "back") else ol.hy
    end = (2 * geo.r_dome - SINK) if geo.r_dome > 0 else 0.0      # stops at the lid screw columns
    w = 2 * (half - end - clearance)
    h = geo.z_split - geo.floor_top - clearance
    zc = geo.floor_top + h / 2
    return w, h, zc


def wall_panel(p: Project, geo: Geometry, lp: LaserPanel, clearance: float) -> tuple[PanelResult, Part, Part, Part]:
    """Returns the panel, the frame opening (cut from the base), the ribs (added to the base)
    and the keep-out volume (cut from the lid lip)."""
    ol = geo.outline
    t = lp.thickness
    w, h, zc = wall_panel_size(geo, lp.face, clearance)
    sk = Sketch() + Rectangle(w, h)
    for c in p.cutouts:
        if c.face == lp.face:
            sk -= Pos(c.x, c.y - zc) * cutout_sketch(c)
    for v in p.vents:
        if v.face == lp.face:
            sk -= Pos(v.x, v.y - zc) * vent_sketch(v)
    plane = ol.wall_plane(lp.face, 0.0, 0.0, zc, -t / 2)
    solid = extrude(plane * sk, amount=t / 2, both=True)
    # frame opening through the printed wall
    ow, oh = max(w - 2 * lp.border, 1.0), max(h - 2 * lp.border, 1.0)
    mid = ol.wall_plane(lp.face, 0.0, 0.0, zc, ol.wall / 2)
    opening = extrude(mid * Rectangle(ow, oh), amount=ol.wall / 2 + 0.2, both=True)
    # ribs behind the panel: along the floor and at both ends
    d_rib = -(t + clearance + RIB_T / 2)
    floor_rib = extrude(ol.wall_plane(lp.face, 0.0, 0.0, geo.floor_top + RIB_H / 2 - 0.01, d_rib)
                        * Rectangle(w, RIB_H), amount=RIB_T / 2, both=True)
    ribs = floor_rib
    for s in (-1, 1):
        ribs += extrude(ol.wall_plane(lp.face, 0.0, s * (w / 2 - 1.5), zc - 0.01, d_rib)
                        * Rectangle(3.0, h), amount=RIB_T / 2, both=True)
    keep = extrude(ol.wall_plane(lp.face, 0.0, 0.0, zc + 5, -(t + clearance) / 2)
                   * Rectangle(w + 2 * clearance, h + 10), amount=(t + clearance) / 2 + 0.01, both=True)
    face2d = sk
    return PanelResult(panel_name(lp.face), face2d, solid, lp, (w, h)), opening, ribs, keep


def lid_panel(lid: Part, geo: Geometry, lp: LaserPanel) -> PanelResult:
    """Turn the finished printed lid into a flat panel: its top face becomes the outline."""
    top = lid.faces().filter_by(Axis.Z).sort_by(Axis.Z)[-1]
    solid = extrude(top, amount=-lp.thickness)
    bb = top.bounding_box()
    flat = Location((-bb.center().X, -bb.center().Y, -bb.max.Z)) * top
    return PanelResult(panel_name("lid"), flat, solid, lp, (bb.size.X, bb.size.Y))


def export_svg(pr: PanelResult, path: Path) -> Path:
    """One SVG per panel, 1:1 in millimetres, red hairlines (cut), kerf compensated."""
    faces = pr.face2d.faces() if hasattr(pr.face2d, "faces") else [pr.face2d]
    shape = faces[0] if len(faces) == 1 else Sketch() + faces
    if pr.panel.kerf > 0:
        shape = offset(shape, amount=pr.panel.kerf / 2)
    svg = ExportSVG(unit=Unit.MM, line_weight=0.01)
    svg.add_layer("Schneiden", line_color=(1.0, 0.0, 0.0), line_weight=0.01)
    svg.add_shape(shape, layer="Schneiden")
    svg.write(str(path))
    return path
