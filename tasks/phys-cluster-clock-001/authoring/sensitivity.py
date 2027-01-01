"""Repeat the local score comparison on the reference solver's fixed shortlist."""
import contextlib
import io
import json
from pathlib import Path
import runpy
import sys
import numpy as np

task = Path(__file__).resolve().parents[1]
sys.argv = ['recover.py', str(task / 'environment/assets')]
with contextlib.redirect_stdout(io.StringIO()):
    state = runpy.run_path(str(task / 'solution/recover.py'), run_name='__main__')
score = state['score']
pool = state['A']
original = state['shift']
observations = []
for multiplier in (0., 1., 0.5, 1.5):
    def scale_offset(image, offset, **kwargs):
        return original(image, np.array(offset) * multiplier, **kwargs)
    score.__globals__['shift'] = scale_offset
    for rank, kernel in [(6, 2), (10, 0), (12, 2), (15, 2)]:
        costs = score(pool, rank, kernel)[0]
        observations.append(dict(fraction=multiplier, rank=rank, kernel=kernel,
                                 result=pool[costs.argmin()].tolist()))
print(json.dumps(observations, indent=2))
