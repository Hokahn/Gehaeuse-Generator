"""Module library: built-in modules, own modules, online library, STEP/STL import."""
from __future__ import annotations

import re
import shutil
import urllib.request
from pathlib import Path

import yaml

from .model import Hole, ModuleDef
from .settings import DATA_DIR, config_dir, user_library_dir

BUILTIN_DIR = DATA_DIR / "library"
MAX_DOWNLOAD = 200_000        # bytes per YAML file


def _read_dir(d: Path, origin: str) -> list[ModuleDef]:
    out = []
    if not d.exists():
        return out
    for f in sorted(d.glob("*.yaml")):
        if f.name == "index.yaml":
            continue
        try:
            md = ModuleDef.model_validate(yaml.safe_load(f.read_text(encoding="utf-8")))
            if origin == "online":
                md.origin = "online"
            elif origin == "custom" and md.origin in ("library", "online"):
                md.origin = "custom"
            out.append(md)
        except Exception:
            continue
    return out


def online_cache_dir() -> Path:
    d = config_dir() / "online_library"
    d.mkdir(parents=True, exist_ok=True)
    return d


def all_modules() -> dict[str, ModuleDef]:
    """Name -> module. Own modules override online ones, online ones override built-ins."""
    mods: dict[str, ModuleDef] = {}
    for md in _read_dir(BUILTIN_DIR, "library") + _read_dir(online_cache_dir(), "online") + \
            _read_dir(user_library_dir(), "custom"):
        mods[md.name] = md
    return mods


def slug(name: str) -> str:
    s = re.sub(r"[^A-Za-z0-9_-]+", "_", name.strip()).strip("_").lower()
    return s or "modul"


def save_user_module(md: ModuleDef) -> Path:
    d = user_library_dir()
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"{slug(md.name)}.yaml"
    f.write_text(yaml.safe_dump(md.model_dump(mode="json"), allow_unicode=True, sort_keys=False), encoding="utf-8")
    return f


def delete_user_module(name: str) -> bool:
    f = user_library_dir() / f"{slug(name)}.yaml"
    if f.exists():
        f.unlink()
        return True
    return False


# ---------------------------------------------------------------------- online library
def _fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Gehaeuse-Generator"})
    with urllib.request.urlopen(req, timeout=15) as r:
        data = r.read(MAX_DOWNLOAD + 1)
    if len(data) > MAX_DOWNLOAD:
        raise ValueError("file too large")
    return data


def update_online_library(base_url: str) -> list[str]:
    """Download index.yaml and all module definitions listed there. Returns the module names."""
    base_url = base_url.rstrip("/")
    index = yaml.safe_load(_fetch(f"{base_url}/index.yaml")) or {}
    names = []
    cache = online_cache_dir()
    for fname in index.get("modules", []):
        if not re.fullmatch(r"[A-Za-z0-9_.-]+\.yaml", fname):
            continue
        raw = _fetch(f"{base_url}/{fname}")
        md = ModuleDef.model_validate(yaml.safe_load(raw))      # validate before saving
        md.origin = "online"
        (cache / fname).write_text(yaml.safe_dump(md.model_dump(mode="json"), allow_unicode=True,
                                                  sort_keys=False), encoding="utf-8")
        names.append(md.name)
    return names


# ---------------------------------------------------------------------- CAD import
def detect_holes(shape, z_min: float, max_d: float = 4.6, min_d: float = 1.4) -> list[tuple[float, float, float]]:
    """Vertical cylindrical holes near the bottom of an imported board (STEP only)."""
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Cylinder

    found: list[tuple[float, float, float]] = []
    for f in shape.faces():
        ad = BRepAdaptor_Surface(f.wrapped)
        if ad.GetType() != GeomAbs_Cylinder:
            continue
        cyl = ad.Cylinder()
        d = 2 * cyl.Radius()
        dirz = abs(cyl.Axis().Direction().Z())
        if dirz < 0.99 or not (min_d <= d <= max_d):
            continue
        bb = f.bounding_box()
        if bb.min.Z > z_min + 2.5:          # only holes through the PCB at the bottom
            continue
        # a hole surrounds empty space: its face normal points to the axis
        c = cyl.Location()
        cx, cy = c.X(), c.Y()
        p = f.center()
        n = f.normal_at(p)
        if (cx - p.X) * n.X + (cy - p.Y) * n.Y <= 0:
            continue
        if all(abs(cx - x) > 0.2 or abs(cy - y) > 0.2 for x, y, _ in found):
            found.append((cx, cy, d))
    return found


def import_cad(path: str | Path, name: str | None = None) -> ModuleDef:
    """Read a STEP or STL file, normalise it and create a module definition.

    The board is assumed to lie flat (PCB parallel to XY). Outline = bounding box.
    STEP files: mounting holes are detected automatically. Check the values afterwards!
    """
    path = Path(path)
    name = name or path.stem
    dest_dir = user_library_dir()
    dest_dir.mkdir(parents=True, exist_ok=True)
    ext = path.suffix.lower()
    holes: list[Hole] = []
    hole_d = 2.7
    if ext in (".step", ".stp"):
        from build123d import Pos, export_step, import_step

        shape = import_step(str(path))
        bb = shape.bounding_box()
        shape = Pos(-bb.min.X, -bb.min.Y, -bb.min.Z) * shape
        found = detect_holes(shape, 0.0)
        holes = [Hole(x=round(x, 2), y=round(y, 2)) for x, y, _ in found]
        if found:
            hole_d = round(sum(d for *_, d in found) / len(found), 2)
        dest = dest_dir / f"{slug(name)}.step"
        export_step(shape, str(dest))
        L, W, H = bb.size.X, bb.size.Y, bb.size.Z
    elif ext == ".stl":
        import numpy as np
        import trimesh

        mesh = trimesh.load_mesh(str(path))
        mesh.apply_translation(-mesh.bounds[0])
        dest = dest_dir / f"{slug(name)}.stl"
        mesh.export(str(dest))
        L, W, H = (float(v) for v in np.asarray(mesh.extents))
    else:
        raise ValueError(f"unsupported file type: {ext}")
    thread = "M2" if hole_d < 2.6 else ("M2.5" if hole_d < 3.1 else ("M3" if hole_d < 4.0 else "M4"))
    return ModuleDef(name=name, length=round(L, 2), width=round(W, 2), height=round(H, 2), holes=holes,
                     hole_diameter=hole_d, thread=thread, model_file=dest.name, origin="import",
                     source=f"Import aus {path.name}", verified=False)


def model_path(md: ModuleDef) -> Path | None:
    if not md.model_file:
        return None
    p = user_library_dir() / md.model_file
    return p if p.exists() else None


def copy_examples_if_missing(src: Path, dst: Path) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    for f in src.glob("*.yaml"):
        if not (dst / f.name).exists():
            shutil.copy(f, dst / f.name)
