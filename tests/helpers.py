from enclosure_gen.checks import ERROR, run_checks, to_mesh
from enclosure_gen.library import all_modules

A1 = (256.0, 256.0, 256.0)


def mod(name: str):
    return all_modules()[name].model_copy(deep=True)


def errors(res, volume=A1):
    return [c for c in run_checks(res, volume) if c.level == ERROR]


def watertight(part) -> bool:
    m = to_mesh(part)
    return part.is_valid and len(part.solids()) == 1 and m.is_watertight and m.is_winding_consistent
