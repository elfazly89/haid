import json

import pytest

from rekam_golden import GOLDEN_PATH, ringkas
from server import analyze_cycle
from skenario import SKENARIO

GOLDEN = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))


@pytest.mark.parametrize("nama", SKENARIO)
def test_sama_dengan_rekaman(nama):
    logs, user, now = SKENARIO[nama]
    assert ringkas(analyze_cycle(logs, user, now=now)) == GOLDEN[nama]
