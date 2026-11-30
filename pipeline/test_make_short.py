"""python pipeline/test_make_short.py  — quick self-checks for the non-trivial helpers."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import make_short as m

SR = m.SR
# three tones separated by 0.5 s and 0.3 s silences -> split into 3 pieces in order
tone = lambda s: 0.3 * np.sin(np.arange(int(s * SR)) / SR * 2 * np.pi * 220)
x = np.concatenate([tone(1.0), np.zeros(int(0.5 * SR)), tone(0.6), np.zeros(int(0.3 * SR)), tone(0.8)])
parts = m.split_on_pauses(x, 3, [10, 6, 8])
assert len(parts) == 3, len(parts)
assert [round(len(p) / SR, 1) for p in parts] == [1.0, 0.6, 0.8], [len(p) / SR for p in parts]
# no pauses -> proportional fallback still yields n pieces
assert len(m.split_on_pauses(tone(3.0), 3, [1, 1, 1])) == 3
assert [m.age_band(a) for a in (20, 32, 60)] == [0, 1, 2]

import yt_api
from datetime import datetime, timezone, timedelta
assert yt_api.publish_at("2099-01-01 06:30") == "2098-12-31T21:30:00Z"  # JST -> UTC
late = datetime.strptime(yt_api.publish_at("2000-01-01 06:30"), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
assert late > datetime.now(timezone.utc) + timedelta(minutes=15)  # past slot is pushed forward, never back-dated
print("ok")
