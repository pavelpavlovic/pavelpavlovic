"""Small JSON-backed lists kept in the addon profile directory.

Used for the search history and the favourites list.  Nothing here is precious
enough to justify a database, and a corrupt file must never stop the addon from
starting, so every read falls back to an empty list.
"""

import json
import os


class JsonList(object):
    """An ordered, de-duplicated, length-capped list of dicts."""

    def __init__(self, profile_dir, filename, key, limit=100):
        self.path = os.path.join(profile_dir, filename)
        self.key = key
        self.limit = limit

    def _read(self):
        try:
            with open(self.path, 'r', encoding='utf-8') as handle:
                data = json.load(handle)
        except (OSError, ValueError):
            return []
        return [item for item in data if isinstance(item, dict)] if isinstance(data, list) else []

    def _write(self, items):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(self.path, 'w', encoding='utf-8') as handle:
                json.dump(items[:self.limit], handle, ensure_ascii=False)
        except OSError:
            pass  # a history we cannot save is not worth an error dialog

    def all(self):
        return self._read()

    def add(self, entry):
        """Insert at the front, moving an existing entry rather than duping."""
        identifier = entry.get(self.key)
        if not identifier:
            return
        items = [item for item in self._read() if item.get(self.key) != identifier]
        items.insert(0, entry)
        self._write(items)

    def remove(self, identifier):
        self._write([item for item in self._read()
                     if item.get(self.key) != identifier])

    def contains(self, identifier):
        return any(item.get(self.key) == identifier for item in self._read())

    def clear(self):
        self._write([])
