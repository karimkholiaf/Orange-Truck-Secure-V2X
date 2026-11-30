"""Test the car's sign detector (sign_detector.MODE) on the phone sign images:
found / wrong labels per sign and size, false detections on sign-free track frames, ms per frame.
Run with the normal python (needs openvino): python sign_training/evaluate.py"""
import collections
import json
import sys
import time
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import phone_signs as P
import sign_detector

det = sign_detector.SignDetector()
print('detector mode:', det.mode)
bgs = [cv2.imread(str(ROOT / ('results/lane_sequence_20261108/%04d.jpg' % i))) for i in (0, 100, 200)]
screens = {n: cv2.imread(str(ROOT / 'phone_signs' / (n + '.png'))) for n in P.SIGNS}
widths = (200, 140, 100, 80, 60, 45, 38, 32, 26)
found = collections.Counter(); wrong = collections.Counter(); total = collections.Counter(); times = []
for name, (_, label) in P.SIGNS.items():
    img = P.SIGNS[name][0]()
    for w in widths:
        for bg in bgs:
            for cx in (150, 240, 330):
                t = time.perf_counter(); labs = [d['label'] for d in det.detect(P.place(bg, img, w, cx, 150))]; times.append(time.perf_counter() - t)
                total[(name, w)] += 1; found[(name, w)] += label in labs
                for l in set(labs) - {label}:
                    wrong[(name, l)] += 1
files = (sorted((ROOT / 'results/lane_sequence_20261108').glob('*.jpg'))[::5] + sorted((ROOT / 'results/lane_stop_samples').glob('*.jpg'))
         + sorted((ROOT / 'results/pi_logs_20261114').glob('run_*_pause/*_raw.jpg'))[::4])
false = collections.Counter()
for f in files:
    for d in det.detect(cv2.imread(str(f))):
        false[d['label']] += 1
rows = {}
for name in P.SIGNS:
    rows[name] = {str(w): '%d/%d' % (found[(name, w)], total[(name, w)]) for w in widths}
    reliable = [w for w in widths if found[(name, w)] == total[(name, w)]]
    print(name.ljust(13), 'smallest fully found:', min(reliable) if reliable else None, ' '.join('%d:%d' % (w, found[(name, w)]) for w in widths))
print('wrong labels:', sum(wrong.values()), dict(wrong.most_common(10)))
print('false detections on %d sign-free frames:' % len(files), sum(false.values()), dict(false))
print('ms per frame (laptop): %.1f' % (1000 * sum(times) / len(times)))
(ROOT / 'sign_training' / 'evaluation.json').write_text(json.dumps(dict(mode=det.mode, found=rows, wrong={'%s->%s' % k: v for k, v in wrong.items()},
                                                                    false=dict(false), ms=1000 * sum(times) / len(times)), indent=1))
