"""How concentrated is final-stage evidence? Use only public observations.

Keep the full-data fits and the same shortlist. Omit one square from the
last cost sum at a time. This is a diagnostic, not independent validation.
"""

import contextlib
import io
import json
import sys
import runpy
from pathlib import Path

import numpy as np

task = Path(__file__).resolve().parents[1]
sys.argv = ["recover.py", str(task / "environment/assets")]
with contextlib.redirect_stdout(io.StringIO()):
    state = runpy.run_path(str(task / "solution/recover.py"), run_name="__main__")
candidates = state["A"]
cost = sum(
    state["score"](candidates, k, op)[1]
    for k, op in [(6, 2), (10, 0), (12, 2), (15, 2)]
) / 4
base = cost.sum(1)
best = candidates[base.argmin()]
near = np.max(np.abs(candidates - best), 1) <= 1
results = {}
for n in [4, 7, 8, 14]:
    w = 56 // n
    blocks = cost.reshape(len(base), n, w, n, w).sum((2, 4))
    omit = base[:, None, None] - blocks
    margin = omit[~near].min(0) - omit[near].min(0)
    results[str(w)] = dict(
        tiles=n * n, near_winner=int((margin > 0).sum()),
        smallest_margin=float(margin.min()), largest_margin=float(margin.max()),
        outcomes=candidates[omit.argmin(0)].tolist(),
    )
print(json.dumps(dict(shortlist=len(base), winner=best.tolist(),
                      tile_side_pixels=results), indent=2))
