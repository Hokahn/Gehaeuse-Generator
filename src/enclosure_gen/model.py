"""Data model of a project. Everything here is saved to / loaded from YAML.

World coordinates (mm): X to the right, Y to the back, Z up, seen from the front.
Z=0 is the outside of the floor. Module-local coordinates start at the lower-left
corner of the PCB (as in datasheets): local X along ``length``, local Y along ``width``.

Faces of the enclosure: front (-Y), back (+Y), left (-X), right (+X), lid (top), floor.
Round and polygonal enclosures use face ``wall`` plus an ``angle`` (0 = front, 90 = right).
Positions on a wall: ``x`` runs left -> right seen from outside (0 = middle of the wall),
``y`` is the height above the outside of the floor. On lid/floor: world X/Y.
"""
from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Literal, Optional

import yaml
from pydantic import BaseModel, Field

FORMAT_VERSION = 1

Side = Literal["-x", "+x", "-y", "+y", "top"]
Face = Literal["front", "back", "left", "right", "wall", "lid", "floor"]
Surface = Literal["floor", "lid", "front", "back", "left", "right", "wall"]
WALL_FACES = ("front", "back", "left", "right", "wall")


class MountType(str, Enum):
    """How a part is fastened (selectable for every part)."""

    HEAT_INSERT = "heat_insert"      # Einschmelzmutter
    SELF_TAPPING = "self_tapping"    # selbstschneidende Schraube
    HEX_NUT = "hex_nut"              # Sechskantmutter, eingeklebt
    GLUE_PIN = "glue_pin"            # Noppen, mit Sekundenkleber eingeklebt
    CLIP = "clip"                    # Klemmen (Schnapphaken am Platinenrand)


class LidType(str, Enum):
    SCREW = "screw"
    SNAP = "snap"
    SLIDE = "slide"


class ShapeType(str, Enum):
    RECT = "rect"
    CIRCLE = "circle"
    POLYGON = "polygon"


class Attach(str, Enum):
    NONE = "none"
    INTEGRATED = "integrated"
    SEPARATE = "separate"


class Hole(BaseModel):
    x: float
    y: float


class Port(BaseModel):
    """A connector of a module.

    Edge sides (-x/+x/-y/+y): ``a`` = position along that edge (local X for -y/+y, local Y for
    -x/+x), ``b`` = centre height above the PCB top. Side ``top``: ``a``/``b`` = local X/Y.
    """

    name: str
    side: Side
    a: float
    b: float = 1.5
    template: str = ""
    w: float = 0.0          # opening size if no template is given
    h: float = 0.0
    overhang: float = 1.0   # how far the connector sticks out over the PCB edge


class ModuleDef(BaseModel):
    """A reusable module description."""

    name: str
    length: float = Field(gt=0)
    width: float = Field(gt=0)
    height: float = Field(gt=0, description="total height incl. PCB and parts on top")
    pcb_thickness: float = 1.6
    hole_diameter: float = 2.7
    thread: str = "M2.5"
    holes: list[Hole] = []
    ports: list[Port] = []
    edge_free: float = 1.0        # free PCB rim (no parts) – clips grab here
    default_mount: Optional[MountType] = None   # suggestion when the module is added
    notes: str = ""
    source: str = ""              # where the dimensions come from (URL / text)
    verified: bool = False        # dimensions checked against the official drawing
    cad_url: str = ""             # official 3D model download page
    model_file: str = ""          # imported STEP/STL (relative to "Meine Module")
    origin: Literal["library", "custom", "import", "online", "photo"] = "custom"


class PlacedModule(BaseModel):
    module: ModuleDef
    surface: Surface = "floor"
    x: float = 0.0             # floor/lid: centre X; wall: along the wall (seen from outside)
    y: float = 0.0             # floor/lid: centre Y; wall: height of the centre above Z=0
    angle: float = 0.0         # only for surface "wall" (round / polygon enclosures)
    rotation: float = 0.0      # degrees about the mounting surface normal
    standoff: float = 5.0      # mounting surface to PCB underside
    mount: MountType = MountType.HEAT_INSERT
    thread: Optional[str] = None   # None = thread of the module
    port_sides: list[Side] = []    # sides whose connectors must reach the outside
    auto_cutouts: bool = True      # create cutouts for the connectors on those sides


class Cutout(BaseModel):
    face: Face = "front"
    angle: float = 0.0
    x: float = 0.0
    y: float = 10.0
    shape: Literal["round", "rect", "slot"] = "round"
    w: float = 10.0
    h: float = 5.0
    d: float = 6.0
    r: float = 0.0               # corner radius for rect
    rotation: float = 0.0
    template: str = ""
    body_d: float = 0.0          # space needed behind the wall (collision check)
    body_depth: float = 0.0
    label: str = ""              # filled for automatic (port) cutouts


class Vent(BaseModel):
    face: Face = "left"
    angle: float = 0.0
    x: float = 0.0
    y: float = 15.0
    area: Literal["rect", "circle"] = "rect"
    w: float = 30.0
    h: float = 15.0
    d: float = 30.0
    slot_width: float = 2.0
    slot_angle: float = 0.0       # 0 = horizontal slots
    bar_width: float = 2.0        # material between two slots


class EnclosureSettings(BaseModel):
    shape: ShapeType = ShapeType.RECT
    sides: int = Field(6, ge=3, le=12)     # polygon
    auto_size: bool = True
    length: float = 100.0                  # outer X (rect)
    width: float = 70.0                    # outer Y (rect)
    diameter: float = 100.0                # outer (circle) / across flats (polygon)
    auto_height: bool = True
    height: float = 40.0                   # outer total height incl. lid
    wall: float = 2.0
    floor: float = 2.0
    lid: float = 2.0
    corner_radius: float = 3.0
    material: str = "PLA"
    clearance: float = 0.2
    wall_gap: float = 2.0
    port_gap: float = 0.5                  # module edge <-> wall on connector sides
    top_gap: float = 2.0
    dome_wall: float = 1.6
    lid_type: LidType = LidType.SCREW
    lid_height: float = 0.0                # 0 = flat lid, > 0 = lid is a shallow tray
    lid_mount: MountType = MountType.HEAT_INSERT
    lid_thread: str = "M3"
    lid_lip: float = 3.0
    insert_preset: str = "Generisch"


class LaserPanel(BaseModel):
    """A wall or the lid made from sheet material (acrylic, plywood) instead of printing it.

    Walls (rectangular enclosures): the printed wall becomes a frame, the panel sits behind it
    and is held by ribs inside and by the lid on top. Lid: the whole lid is a flat panel.
    """

    face: Literal["front", "back", "left", "right", "lid"] = "front"
    thickness: float = 3.0
    kerf: float = 0.15            # material burnt away by the laser (line width)
    border: float = 3.0           # width of the printed frame around the panel opening
    material: str = "Acryl"


class Addon(BaseModel):
    """Add-on parts: feet, rubber-foot recesses, magnets, tripod nut, handle."""

    kind: Literal["feet", "foot_recess", "magnets", "tripod", "handle"] = "feet"
    x: float = 0.0                # tripod / handle position (feet and magnets: automatic corners)
    y: float = 0.0
    d: float = 10.0               # diameter (feet, recess, magnet)
    h: float = 3.0                # height / depth / magnet thickness
    length: float = 80.0          # handle length
    inset: float = 8.0            # corner distance for feet / magnets


class Mounting(BaseModel):
    wall_tabs: Attach = Attach.NONE
    din_rail: Attach = Attach.NONE
    tab_screw_d: float = 4.5               # wall screw hole
    bracket_mount: MountType = MountType.HEX_NUT
    bracket_thread: str = "M3"


class Project(BaseModel):
    format_version: int = FORMAT_VERSION
    name: str = "Neues Gehäuse"
    enclosure: EnclosureSettings = EnclosureSettings()
    mounting: Mounting = Mounting()
    modules: list[PlacedModule] = []
    cutouts: list[Cutout] = []
    vents: list[Vent] = []
    panels: list[LaserPanel] = []
    addons: list[Addon] = []

    def save(self, path: str | Path) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(self.to_yaml(), encoding="utf-8")

    def to_yaml(self) -> str:
        return yaml.safe_dump(self.model_dump(mode="json"), allow_unicode=True, sort_keys=False)

    @classmethod
    def from_yaml(cls, text: str) -> "Project":
        return cls.model_validate(yaml.safe_load(text))

    @classmethod
    def load(cls, path: str | Path) -> "Project":
        return cls.from_yaml(Path(path).read_text(encoding="utf-8"))
