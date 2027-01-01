"""Run after recovering the submitted data. Does coverage alone suffice?"""

import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
from recover import read, search

data = read(root / "environment/assets")
for kw in [
    dict(control=True),
    dict(thr=34, p=2, sigma=1.65, exponent=0.50),
    dict(thr=27, p=4, sigma=2.5, exponent=0.90),
    dict(gate=5),
    dict(gate=8),
]:
    print(kw, search(data, **kw), flush=True)
