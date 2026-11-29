"""Entry point for the simulated UI tests (NiceGUI resets its globals before every test)."""
import importlib

import enclosure_gen.app as app_module

app_module = importlib.reload(app_module)
app_module.main()
