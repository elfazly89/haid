"""Sengaja tanpa __init__.py: paket `fiqh` di sini akan menutupi backend/fiqh."""
import os
import sys
from pathlib import Path

DIR = Path(__file__).resolve().parent
for p in (DIR, DIR.parents[1]):  # tests/fiqh, backend
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

os.environ.setdefault("JWT_SECRET", "test-only")
