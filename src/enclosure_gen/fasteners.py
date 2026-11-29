"""Fastener table and dome geometry (shared by modules, lids and later accessories)."""
from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml
from build123d import Align, Cylinder, Part, Pos, RegularPolygon, extrude

from .model import MountType

TABLE_PATH = Path(__file__).parent / "data" / "fasteners.yaml"
NUT_CLEARANCE = 0.2   # extra on hex pockets so the nut slides in
PIN_CLEARANCE = 0.3   # glue pin is this much smaller than the PCB hole
PIN_EXTRA = 1.0       # glue pin sticks out this far above the PCB


@lru_cache
def table() -> dict:
    from .settings import table_path
    return yaml.safe_load(table_path("fasteners.yaml").read_text(encoding="utf-8"))


def insert_presets() -> list[str]:
    return list(table()["heat_inserts"])


def threads() -> list[str]:
    return list(table()["clearance_holes"])


@dataclass
class Dome:
    """A dome: solid column to add and bore/pocket to cut.

    ``bore_d`` is the widest bore, used to size the column and to check the wall.
    """

    add: Part
    cut: Part | None
    bore_d: float
    outer_d: float


def _base_thread(thread: str) -> str:
    return thread.split()[0]   # "M3 kurz" -> "M3"


def bore_for(mount: MountType, thread: str, preset: str = "Generisch") -> float:
    tb = table()
    if mount == MountType.HEAT_INSERT:
        p = tb["heat_inserts"].get(preset, {})
        spec = p.get(thread) or p.get(_base_thread(thread)) or tb["heat_inserts"]["Generisch"][_base_thread(thread)]
        return spec["bore"]
    if mount == MountType.SELF_TAPPING:
        return tb["self_tapping"][_base_thread(thread)]["bore"]
    if mount == MountType.HEX_NUT:
        af = tb["hex_nuts"][_base_thread(thread)]["af"] + NUT_CLEARANCE
        return 2 * af / math.sqrt(3)          # across corners
    return tb["clearance_holes"][_base_thread(thread)]


def dome_outer_d(mount: MountType, thread: str, dome_wall: float, preset: str = "Generisch") -> float:
    return bore_for(mount, thread, preset) + 2 * dome_wall


def make_dome(
    x: float,
    y: float,
    z0: float,
    z1: float,
    mount: MountType,
    thread: str,
    dome_wall: float,
    preset: str = "Generisch",
    pcb_hole_d: float | None = None,
    pcb_thickness: float = 1.6,
) -> Dome:
    """Dome from z0 (floor top) to z1 (part underside) at (x, y)."""
    tb = table()
    t = _base_thread(thread)
    h = z1 - z0
    outer_d = dome_outer_d(mount, thread, dome_wall, preset)
    col = Pos(x, y, z0 - 0.01) * Cylinder(outer_d / 2, h + 0.01, align=(Align.CENTER, Align.CENTER, Align.MIN))
    cut = None
    bore = bore_for(mount, thread, preset)

    if mount == MountType.HEAT_INSERT:
        p = tb["heat_inserts"].get(preset, {})
        spec = p.get(thread) or p.get(t) or tb["heat_inserts"]["Generisch"][t]
        depth = min(spec["depth"] + 0.5, h)        # a little extra room for melted plastic
        cut = Pos(x, y, z1 - depth) * Cylinder(bore / 2, depth + 0.1, align=(Align.CENTER, Align.CENTER, Align.MIN))
    elif mount == MountType.SELF_TAPPING:
        depth = max(h - 0.6, 1.0)
        cut = Pos(x, y, z1 - depth) * Cylinder(bore / 2, depth + 0.1, align=(Align.CENTER, Align.CENTER, Align.MIN))
    elif mount == MountType.HEX_NUT:
        nut = tb["hex_nuts"][t]
        af = nut["af"] + NUT_CLEARANCE
        pocket_h = nut["thickness"] + 0.2
        pocket = Pos(x, y, z1 - pocket_h) * extrude(RegularPolygon(af / math.sqrt(3), 6), pocket_h + 0.1)
        screw_d = tb["clearance_holes"][t]
        shaft_depth = min(h - 0.6, pocket_h + 6.0)
        shaft = Pos(x, y, z1 - shaft_depth) * Cylinder(screw_d / 2, shaft_depth, align=(Align.CENTER, Align.CENTER, Align.MIN))
        cut = pocket + shaft
    elif mount == MountType.GLUE_PIN:
        d = (pcb_hole_d or tb["clearance_holes"][t]) - PIN_CLEARANCE
        pin = Pos(x, y, z1 - 0.01) * Cylinder(d / 2, pcb_thickness + PIN_EXTRA, align=(Align.CENTER, Align.CENTER, Align.MIN))
        col = col + pin
        bore = d
    elif mount == MountType.CLIP:
        raise NotImplementedError("Clip mounts follow in step 6")
    return Dome(add=col, cut=cut, bore_d=bore, outer_d=outer_d)
