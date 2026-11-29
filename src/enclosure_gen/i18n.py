"""Tiny translation helper.

Every user-visible text lives in ``locales/<lang>.yaml``. To add a language,
copy ``de.yaml`` to e.g. ``fr.yaml`` and translate the values. Missing keys
fall back to German, then to the key itself.
"""
from pathlib import Path

import yaml

LOCALE_DIR = Path(__file__).parent / "locales"
FALLBACK = "de"

_cache: dict[str, dict[str, str]] = {}
_current = FALLBACK


def available_languages() -> dict[str, str]:
    """Return {code: display name} for every locale file."""
    out = {}
    for f in sorted(LOCALE_DIR.glob("*.yaml")):
        out[f.stem] = _load(f.stem).get("_language_name", f.stem)
    return out


def _load(lang: str) -> dict[str, str]:
    if lang not in _cache:
        path = LOCALE_DIR / f"{lang}.yaml"
        _cache[lang] = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}
    return _cache[lang]


def set_language(lang: str) -> None:
    global _current
    _current = lang


def get_language() -> str:
    return _current


def t(key: str, **kwargs) -> str:
    text = _load(_current).get(key) or _load(FALLBACK).get(key) or key
    return text.format(**kwargs) if kwargs else text
