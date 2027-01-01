"""Re-fit the complete image with different robust scales."""

import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
from recover import read, estimate, answer

im = read(root / "environment/assets")
for scale in (0.05, 0.075, 0.125, 0.16, 0.20):
    print(scale, answer(estimate(im, scale)).round(2), flush=True)
