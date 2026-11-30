"""
accounts/json_file.py
---------------------
Tiny helper for reading and writing a JSON file safely.
Both users.json and sessions.json use this.

Two problems this solves:
  1. FastAPI handles several requests at once (in threads). If two people
     sign up at the same moment, they could overwrite each other's changes.
     A Lock makes them take turns.
  2. If the server crashes halfway through writing, the file could end up
     half-written and broken. So we write to a temp file first, then swap
     it in with os.replace() (which happens all at once).
"""

import json
import os
import threading
from pathlib import Path


class JsonFile:
    """A JSON file that holds one dictionary, e.g. {"alice": {...}, "bob": {...}}."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.lock = threading.Lock()  # only one thread can be inside "with self.lock" at a time

    def read(self) -> dict:
        """Returns the whole file as a dictionary (empty dict if the file doesn't exist yet)."""
        if not self.path.exists():
            return {}
        with open(self.path, "r", encoding="utf-8") as file:
            return json.load(file)

    def write(self, data: dict) -> None:
        """Saves the dictionary to the file, using the temp-file-then-swap trick."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = self.path.with_suffix(".tmp")
        with open(temp_path, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=2)
        os.replace(temp_path, self.path)
