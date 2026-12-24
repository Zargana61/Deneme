"""
Basit IP bazlı rate limit servisi
"""

import time
from flask import request, abort


class RateLimiter:

    def __init__(self):
        self.requests = {}

    def check(self, limit=5, window=60):
        """
        limit = pencere içinde max istek
        window = saniye
        """
        ip = request.remote_addr
        now = time.time()

        if ip not in self.requests:
            self.requests[ip] = []

        # Süresi dolanları temizle
        self.requests[ip] = [
            t for t in self.requests[ip]
            if now - t < window
        ]

        if len(self.requests[ip]) >= limit:
            abort(429)

        self.requests[ip].append(now)


rate_limiter = RateLimiter()
