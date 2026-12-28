"""Start of the app inside the Android shell (android/Main.java sets PORT, HOME=/root)."""
import os

# /root lives outside the unpacked system, so projects and settings survive updates
os.environ.update(ENCLOSURE_HOME="/root", ENCLOSURE_PORT=os.environ["PORT"],
                  ENCLOSURE_NO_BROWSER="1", ENCLOSURE_ANDROID="1")

from enclosure_gen.app import main

if __name__ in {"__main__", "__mp_main__"}:
    main()
