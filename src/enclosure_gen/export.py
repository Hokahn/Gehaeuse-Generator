"""Write parts as STL (print orientation) and STEP, plus an assembly and preview meshes."""
from __future__ import annotations

from pathlib import Path

from build123d import Color, Compound, Part, Pos, Rot, export_step, export_stl

FLIP_FOR_PRINT = ("Deckel", "Hutschienenhalter")


def print_orientation(name: str, part: Part) -> Part:
    """Lids and the DIN holder are printed upside down; everything sits on Z=0, centred."""
    if name.startswith(FLIP_FOR_PRINT):
        part = Rot(180, 0, 0) * part
    elif name.startswith("Griff"):
        part = Rot(90, 0, 0) * part          # handle lies on its side
    bb = part.bounding_box()
    return Pos(-bb.center().X, -bb.center().Y, -bb.min.Z) * part


def export_result(result, out_dir: str | Path, stem: str) -> list[Path]:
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
    from .laser import export_svg
    for name, pr in result.panels.items():
        files.append(export_svg(pr, out / f"{stem}_{name}.svg"))
    # assembly with modules for checking in a CAD program
    children = []
    for name, pr in result.panels.items():
        s = pr.solid
        s.label, s.color = name, Color(0.95, 0.6, 0.2)
        children.append(s)
    for name, part in result.parts.items():
        c = part.moved(part.location) if hasattr(part, "moved") else part
        c.label, c.color = name, Color(0.36, 0.56, 0.84)
        children.append(c)
    for name, solid in result.modules.items():
        solid.label, solid.color = name, Color(0.23, 0.65, 0.33)
        children.append(solid)
    asm = out / f"{stem}_Baugruppe.step"
    export_step(Compound(label=stem, children=children), str(asm))
    files.append(asm)
    return files


def _module_mesh(pm, loc, f: Path) -> bool:
    """Imported 3D model of a module in its placed position (False if there is none)."""
    from .library import model_path

    path = model_path(pm.module)
    if path is None:
        return False
    import numpy as np
    import trimesh

    try:
        if path.suffix.lower() == ".stl":
            mesh = trimesh.load_mesh(str(path))
        else:
            from build123d import import_step

            from .checks import to_mesh
            mesh = to_mesh(import_step(str(path)), 0.2)
        mesh = mesh.copy()
        mesh.apply_translation((-pm.module.length / 2, -pm.module.width / 2, 0))
        t = loc.wrapped.Transformation()
        mat = np.eye(4)
        for i in range(3):
            for j in range(4):
                mat[i, j] = t.Value(i + 1, j + 1)
        mesh.apply_transform(mat)
        mesh.export(str(f))
        return True
    except Exception:
        return False


def export_preview(result, out_dir: str | Path) -> dict[str, Path]:
    """Coarse STL files in assembled position for the 3D view."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.stl"):
        try:
            old.unlink()
        except OSError:
            pass
    files = {}
    panels = {n: pr.solid for n, pr in result.panels.items()}
    for i, (name, part) in enumerate({**result.parts, **panels, **result.modules}.items()):
        f = out / f"p{i}.stl"
        if name in result.module_locs:
            pm, loc = result.module_locs[name]
            if _module_mesh(pm, loc, f):
                files[name] = f
                continue
        export_stl(part, str(f), tolerance=0.1, angular_tolerance=0.3)
        files[name] = f
    return files
