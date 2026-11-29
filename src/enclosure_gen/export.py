"""Write parts as STL (print orientation) and STEP."""
from __future__ import annotations

from pathlib import Path

from build123d import Part, Pos, Rot, export_step, export_stl

from .enclosure import Result


def print_orientation(name: str, part: Part) -> Part:
    """Lids are printed upside down (flat top on the bed); everything sits on Z=0."""
    if name.startswith("Deckel"):
        part = Rot(180, 0, 0) * part
    bb = part.bounding_box()
    return Pos(-bb.center().X, -bb.center().Y, -bb.min.Z) * part


def export_result(result: Result, out_dir: str | Path, stem: str) -> list[Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    files = []
    for name, part in result.parts.items():
        p = print_orientation(name, part)
        stl = out / f"{stem}_{name}.stl"
        step = out / f"{stem}_{name}.step"
        export_stl(p, str(stl), tolerance=0.02, angular_tolerance=0.1)
        export_step(p, str(step))
        files += [stl, step]
    return files


def export_preview(result: Result, out_dir: str | Path) -> dict[str, Path]:
    """Coarse STL files in assembled position for the 3D view."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    for name, part in {**result.parts, **result.modules}.items():
        f = out / f"{name}.stl"
        export_stl(part, str(f), tolerance=0.1, angular_tolerance=0.3)
        files[name] = f
    return files
