"""server.py harus bisa diimpor tanpa backend/ di sys.path (Vercel membangunnya dari akar repo)."""
import os
import subprocess
import sys
from pathlib import Path

AKAR = Path(__file__).resolve().parents[3]


def test_server_bisa_diimpor_dari_akar_repo():
    kode = (
        "import importlib.util, sys\n"
        "assert not any(p.rstrip('/\\\\').endswith('backend') for p in sys.path)\n"
        "spec = importlib.util.spec_from_file_location('server_vercel', 'backend/server.py')\n"
        "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n"
        "assert callable(m.analyze_cycle)\n"
    )
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    env["JWT_SECRET"] = "test-only"
    r = subprocess.run([sys.executable, "-I", "-c", kode], cwd=AKAR, env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
