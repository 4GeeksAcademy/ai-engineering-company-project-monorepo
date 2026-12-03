from collections import OrderedDict
from copy import deepcopy
from threading import RLock
from time import monotonic


class ProductCache:
    def __init__(self, ttl=30, max_entries=256):
        self.ttl = ttl
        self.max_entries = max_entries
        self.lock = RLock()
        self._entries = OrderedDict()

    def get_or_load(self, key, loader):
        with self.lock:
            now = monotonic()
            cached = self._entries.get(key)
            if cached is not None and cached[0] > now:
                self._entries.move_to_end(key)
                return deepcopy(cached[1])
            self._entries.pop(key, None)
            value = loader()
            self._entries[key] = (monotonic() + self.ttl, deepcopy(value))
            while len(self._entries) > self.max_entries:
                self._entries.popitem(last=False)
            return value

    def clear(self):
        with self.lock:
            self._entries.clear()


product_cache = ProductCache()
