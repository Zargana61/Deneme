"""
BASIT ERP CACHE SERVISI
---------------------------------
Küçük ve orta ölçekli sistemler için
memory tabanlı cache.
"""

import time


class SimpleCache:

    def __init__(self):
        self.store = {}

    def set(self, key, value, ttl=300):
        """
        ttl = saniye cinsinden yaşam süresi
        """
        expire_time = time.time() + ttl
        self.store[key] = (value, expire_time)

    def get(self, key):
        """
        Cache'de varsa ve süresi dolmadıysa döndürür.
        """
        if key not in self.store:
            return None

        value, expire_time = self.store[key]

        if time.time() > expire_time:
            del self.store[key]
            return None

        return value

    def delete(self, key):
        if key in self.store:
            del self.store[key]


# Global cache instance
cache = SimpleCache()
