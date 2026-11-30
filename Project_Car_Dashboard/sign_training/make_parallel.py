"""Build the training set on all cores: python sign_training/make_parallel.py [train] [val]"""
import multiprocessing as mp
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import make_dataset as M


def job(args):
    split, start, n, seed = args
    bgs = M.backgrounds(); cut = int(len(bgs) * .85)
    bgs = bgs[:cut] if split == 'train' else bgs[cut:]
    rng = np.random.default_rng(seed)
    for i in range(start, start + n):
        frame = cv2.resize(cv2.imread(str(bgs[int(rng.integers(len(bgs)))])), (M.W, M.H))
        if rng.random() < .5:
            frame = cv2.flip(frame, 1)
        labels, taken, tries = [], [], 0
        want = 0 if rng.random() < .1 else int(rng.choice([1, 1, 1, 2, 3]))
        while len(labels) < want and tries < 20:
            tries += 1
            r = M.paste(frame, i % len(M.CLASSES) if not labels else int(rng.integers(len(M.CLASSES))), rng, taken)
            if r:
                labels.append(r)
        cv2.imwrite(str(M.OUT / 'images' / split / ('%05d.jpg' % i)), M.camera(frame, rng))
        (M.OUT / 'labels' / split / ('%05d.txt' % i)).write_text(''.join('%d %.6f %.6f %.6f %.6f\n' % l for l in labels))


if __name__ == '__main__':
    train, val = (int(a) for a in (sys.argv[1:3] if len(sys.argv) > 2 else (1200, 200)))
    shutil.rmtree(M.OUT, ignore_errors=True)
    for s in ('train', 'val'):
        (M.OUT / 'images' / s).mkdir(parents=True); (M.OUT / 'labels' / s).mkdir(parents=True)
    workers = max(1, mp.cpu_count() - 1)
    jobs = [('train', k * (train // workers), train // workers, 100 + k) for k in range(workers)]
    jobs += [('val', k * (val // 4), val // 4, 900 + k) for k in range(4)]
    with mp.Pool(workers) as pool:
        pool.map(job, jobs)
    (M.OUT / 'data.yaml').write_text('path: %s\ntrain: images/train\nval: images/val\nnames:\n%s' % (
        M.OUT.as_posix(), ''.join('  %d: %s\n' % (i, c) for i, c in enumerate(M.CLASSES))))
    print('dataset ready', len(list((M.OUT / 'images/train').glob('*.jpg'))), len(list((M.OUT / 'images/val').glob('*.jpg'))))
