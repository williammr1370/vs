# backend/app/cache.py
import os
import tempfile

class NullCache:
    """Cache que no hace nada (deshabilita el caché)"""
    def get(self, url):
        return None
    def set(self, url, content):
        pass