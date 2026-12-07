# Notes for further development: Enclosure Generator

NiceGUI web app with build123d geometry. Code in `src/enclosure_gen/`, tables and board library in `src/enclosure_gen/data/`, texts in `locales/`.

## Test, build, release

1. `uv sync --python 3.12`
2. `uv run pytest -q` (GitHub Actions runs this on every push to main)
3. `powershell -ExecutionPolicy Bypass -File packaging\build_exe.ps1`
4. Release: tag `vX.Y` with `Gehaeuse-Generator.exe`.

More detail on the version 1.1 features: `docs/Version-2.md`.

## Open

- The English interface still shows German words: the part names `Unterteil` and `Deckel` (keys in `enclosure.py` and `app.py`), `USB-C Strom` in the Pi 4 and Pi 5 library files, and German module descriptions.
- Only the Pi 5 and Zero 2 W dimensions are checked against the official drawings.

## Rules for this repository

- It is public (MIT). Publish only under the name Hokahn. Before every push, check files, images and built programs for real names, e-mail addresses and local user paths. Remove image metadata.
- Commit as `Hokahn <101795462+Hokahn@users.noreply.github.com>`.
- README text is plain English: short sentences, active voice, no dashes or semicolons.
- The owner writes in German (Swiss spelling) and likes to see a sketch or picture before a larger change.
