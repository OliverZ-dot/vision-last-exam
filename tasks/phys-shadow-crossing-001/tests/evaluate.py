import json
import sys
from pathlib import Path


def reject(_):
    raise ValueError("invalid JSON number")


def unique(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("duplicate key")
    return obj


def same(x, y):
    if type(x) is not dict or x.keys() != y.keys():
        return False
    a = x["crossing"]
    if type(a) is not list or len(a) != 4 or not all(type(v) is int for v in a):
        return False
    u, v, r, s = a
    m, n, t, w = y["crossing"]
    if not (0 <= u < 1000 and 0 <= v < 1000 and 0 <= r < 180 and 0 <= s < 180):
        return False
    return (u - m) ** 2 + (v - n) ** 2 <= 256 and max(
        abs((r - t + 90) % 180 - 90), abs((s - w + 90) % 180 - 90)
    ) <= 4


def grade(path):
    expected = json.loads(Path(__file__).with_name("gt.json").read_text("utf-8"))
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 65536:
            return 0
        prediction = json.loads(
            path.read_bytes().decode("utf-8"),
            object_pairs_hook=unique,
            parse_constant=reject,
            parse_float=reject,
        )
        return int(same(prediction, expected))
    except (OSError, ValueError, RecursionError, OverflowError):
        return 0


if __name__ == "__main__":
    answer, reward, report = map(Path, sys.argv[1:])
    value = grade(answer)
    report.write_text(json.dumps({"reward": value}) + "\n", encoding="utf-8")
    reward.write_text(str(value) + "\n", encoding="ascii")
