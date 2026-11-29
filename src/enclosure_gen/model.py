"""Data model of a project. Everything here is saved to / loaded from YAML.

Coordinates (mm): X to the right, Y to the back, Z up, seen from the front.
The origin is the centre of the enclosure footprint, Z=0 is the outside of the floor.
Module-local coordinates start at the lower-left corner of the PCB (as in datasheets).
"""
from __future__ import annotations

from enum import Enum
from pathlib import Path

import yaml
from pydantic import BaseModel, Field


class MountType(str, Enum):
    """How a part is fastened to a dome (selectable for every part)."""

    HEAT_INSERT = "heat_insert"      # Einschmelzmutter
    SELF_TAPPING = "self_tapping"    # selbstschneidende Schraube
    HEX_NUT = "hex_nut"              # Sechskantmutter, eingeklebt
    GLUE_PIN = "glue_pin"            # Noppen/Stift, mit Sekundenkleber eingeklebt
    CLIP = "clip"                    # Klemme/Schnapper (folgt in Schritt 6)


class Hole(BaseModel):
    x: float
    y: float


class ModuleDef(BaseModel):
    """A reusable module description (dimensions, mounting holes)."""

    name: str
    length: float = Field(gt=0, description="along local X")
    width: float = Field(gt=0, description="along local Y")
    height: float = Field(gt=0, description="total height incl. PCB and parts on top")
    pcb_thickness: float = 1.6
    hole_diameter: float = 2.7
    thread: str = "M2.5"
    holes: list[Hole] = []
    source: str = ""


class PlacedModule(BaseModel):
    module: ModuleDef
    x: float = 0.0             # centre of the module footprint
    y: float = 0.0
    rotation: float = 0.0      # degrees about Z (90-degree steps for now)
    standoff: float = 5.0      # floor top to PCB underside
    mount: MountType = MountType.HEAT_INSERT


class EnclosureSettings(BaseModel):
    wall: float = 2.0
    floor: float = 2.0
    lid: float = 2.0
    corner_radius: float = 3.0
    clearance: float = 0.3          # gap between printed parts / around modules
    wall_gap: float = 2.0           # minimum distance module <-> inner wall
    top_gap: float = 2.0            # space above the highest module
    dome_wall: float = 1.6          # wall thickness around a dome bore
    lid_thread: str = "M3"
    lid_mount: MountType = MountType.HEAT_INSERT
    lid_lip: float = 3.0            # height of the alignment lip under the lid
    insert_preset: str = "Generisch"


class Project(BaseModel):
    name: str = "Neues Gehäuse"
    enclosure: EnclosureSettings = EnclosureSettings()
    modules: list[PlacedModule] = []

    def save(self, path: str | Path) -> None:
        Path(path).write_text(
            yaml.safe_dump(self.model_dump(mode="json"), allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )

    @classmethod
    def load(cls, path: str | Path) -> "Project":
        return cls.model_validate(yaml.safe_load(Path(path).read_text(encoding="utf-8")))
