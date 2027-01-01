"""Interleaved scans from the same storm. Do not fit any parameters here."""

from pathlib import Path
import sys, subprocess, tempfile, json
import shutil
from math import hypot

root = Path(__file__).resolve().parents[1]
data = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as d:
    p = Path(d)
    shutil.copyfile(root / "authoring/build.py", p / "build.py")
    shutil.copyfile(root / "authoring/other_scans.json", p / "sources.json")
    subprocess.run([sys.executable, p / "build.py", data, p / "assets"], check=True)
    result = subprocess.check_output(
        [sys.executable, root / "solution/recover.py", p / "assets"]
    )
    x, y, a, s = json.loads(result)["site"]
    X, Y, A, S = json.loads((p / "gt.json").read_text())["site"]
    print(
        "position km",
        hypot(x - X, y - Y),
        "angle degrees",
        abs((a - A + 360) % 720 - 360) * 0.5,
        "handedness",
        s == S,
    )
    ans = p / "answer.json"
    ans.write_bytes(result)
    assert json.loads((root / "tests/gt.json").read_text()) == json.loads(
        (p / "gt.json").read_text()
    )
    subprocess.run(
        [sys.executable, root / "tests/evaluate.py", ans, p / "score", p / "report"],
        check=True,
    )
    print("holdout reward", (p / "score").read_text())
