import json
import shutil
import subprocess
from pathlib import Path

import pytest

from ftm import effects

SKILL = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(not shutil.which("node"), reason="node is needed")
def test_renderer_draws_every_effect_type():
    done = subprocess.run(
        ["node", str(SKILL / "tests" / "effects_smoke.js"),
         str(SKILL / "assets" / "composition" / "effects.js"), json.dumps(sorted(effects.TYPES))],
        capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert "ok" in done.stdout


@pytest.mark.skipif(not shutil.which("node"), reason="node is needed")
def test_texts_never_lie_on_top_of_each_other():
    done = subprocess.run(["node", str(SKILL / "tests" / "captions_smoke.js"),
                           str(SKILL / "assets" / "composition" / "effects.js")],
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


@pytest.mark.skipif(not shutil.which("node"), reason="node is needed")
def test_footage_draws_graphics_but_no_title_or_captions():
    done = subprocess.run(["node", str(SKILL / "tests" / "footage_smoke.js"),
                           str(SKILL / "assets" / "composition" / "effects.js")],
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
