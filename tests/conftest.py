"""Test setup: all files the program writes go into a temporary folder."""
import os
import tempfile

os.environ["ENCLOSURE_HOME"] = tempfile.mkdtemp(prefix="enclosure_test_")
os.environ["ENCLOSURE_NO_BROWSER"] = "1"

pytest_plugins = ["nicegui.testing.user_plugin"]
