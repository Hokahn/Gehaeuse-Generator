"""Entry point for the Windows .exe (PyInstaller)."""
import multiprocessing

from enclosure_gen.app import main

if __name__ in {"__main__", "__mp_main__"}:
    multiprocessing.freeze_support()
    main()
