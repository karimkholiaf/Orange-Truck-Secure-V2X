"""Training images for the phone-sign YOLO model.

Each image is a real frame from the car camera with one or more of the project's own phone
sign screens (phone_signs/*.png, exactly what is shown on the phone) pasted in: phone body
around the screen, random size / position / perspective tilt / rotation, brightness, colour
cast, screen glare, blur, noise, a hand under the phone, JPEG compression. Some images have no
sign (negatives). Labels are YOLO boxes around the sign square on the screen.

    python sign_training/make_dataset.py [train_count] [val_count]
"""
import random
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'sign_training' / 'dataset'
CLASSES = ['stop_sign', 'red_light', 'yellow_light', 'green_light', 'bump_sign', 'parking_area'] + \
          ['speed limit %d' % n for n in (10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120, 130)]
FILES = ['stop', 'red_light', 'yellow_light', 'green_light', 'bump', 'parking'] + \
        ['speed_%d' % n for n in (10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120, 130)]
W, H = 640, 480


def backgrounds():
    files = [p for p in (ROOT / 'results').rglob('*.jpg') if 'overlay' not in p.name]
    random.Random(0).shuffle(files)
    return files


def sign_square(screen):
    """Box of the white sign square on the 1080x1920 screen (found once per image)."""
    g = cv2.cvtColor(screen, cv2.COLOR_BGR2GRAY)
    ys, xs = np.nonzero(g > 30)
    return xs.min(), ys.min(), xs.max(), ys.max()


def phone_image(screen, rng):
    """Screen inside a phone body; portrait or landscape (image letterboxed on a black screen)."""
    if rng.random() < .25:   # landscape phone: same picture fitted into a wide black screen
        sh, sw = screen.shape[:2]
        wide = np.zeros((sw, sh, 3), np.uint8)
        k = sw / sh; small = cv2.resize(screen, (int(sw * k), sw))
        x0 = (sh - small.shape[1]) // 2; wide[:, x0:x0 + small.shape[1]] = small
        screen = wide
    sh, sw = screen.shape[:2]
    b = int(.04 * min(sh, sw)); body = [(20, 20, 20), (60, 60, 60), (200, 200, 205), (40, 30, 80)][int(rng.integers(4))]
    img = np.zeros((sh + 2 * b, sw + 2 * b, 3), np.uint8); img[:] = body
    img[b:b + sh, b:b + sw] = screen
    x0, y0, x1, y1 = sign_square(screen)
    return img, np.float32([[x0 + b, y0 + b], [x1 + b, y0 + b], [x1 + b, y1 + b], [x0 + b, y1 + b]])


def paste(frame, cls, rng, taken):
    screen = cv2.imread(str(ROOT / 'phone_signs' / (FILES[cls] + '.png')))
    img, square = phone_image(screen, rng)
    ph, pw = img.shape[:2]
    # sign width on the frame: 14 px (far) .. 300 px (close), more small ones
    sign_w = float(np.exp(rng.uniform(np.log(14), np.log(300))))
    scale = sign_w / (square[1, 0] - square[0, 0])
    w, h = pw * scale, ph * scale
    cx = rng.uniform(.05, .95) * W; cy = rng.uniform(.05, .8) * H
    # perspective: rotate a little and tilt the phone away from the camera
    corners = np.float32([[-w / 2, -h / 2], [w / 2, -h / 2], [w / 2, h / 2], [-w / 2, h / 2]])
    a = np.radians(rng.uniform(-18, 18)); R = np.float32([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    corners = corners @ R.T
    tilt_x, tilt_y = rng.uniform(-.25, .25), rng.uniform(-.2, .2)
    corners[:, 0] *= 1 + tilt_x * np.sign(corners[:, 1]) * .5
    corners[:, 1] *= 1 + tilt_y * np.sign(corners[:, 0]) * .5
    corners += [cx, cy]
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [pw, 0], [pw, ph], [0, ph]]), corners.astype(np.float32))
    sq = cv2.perspectiveTransform(square[None], M)[0]
    x0, y0 = sq.min(0); x1, y1 = sq.max(0)
    if x0 < -.15 * (x1 - x0) or y0 < -.15 * (y1 - y0) or x1 > W + .15 * (x1 - x0) or y1 > H + .15 * (y1 - y0):
        return None
    for t in taken:   # no overlapping signs
        if not (x1 < t[0] or x0 > t[2] or y1 < t[1] or y0 > t[3]):
            return None
    # screen look: brightness, colour cast, glare
    img = img.astype(np.float32)
    img = img * rng.uniform(.55, 1.25) + rng.uniform(-25, 25)
    img *= np.float32([rng.uniform(.8, 1.2), rng.uniform(.85, 1.15), rng.uniform(.8, 1.2)])
    if rng.random() < .4:
        gx = np.linspace(0, 1, img.shape[1])[None, :, None]; gy = np.linspace(0, 1, img.shape[0])[:, None, None]
        img += rng.uniform(30, 120) * np.clip(1 - np.abs(gx * rng.uniform(-1, 1) + gy * rng.uniform(-1, 1) - rng.uniform(-.3, .8)) * 2, 0, 1)
    img = np.clip(img, 0, 255).astype(np.uint8)
    mask = cv2.warpPerspective(np.full((ph, pw), 255, np.uint8), M, (W, H))
    warped = cv2.warpPerspective(img, M, (W, H))
    frame[mask > 128] = warped[mask > 128]
    # hand / fingers holding the phone
    if rng.random() < .5:
        skin = [(60, 90, 140), (90, 130, 190), (40, 60, 100), (120, 150, 200)][int(rng.integers(4))]
        bx, by = corners[:, 0].mean(), corners[:, 1].max()
        hw = (x1 - x0) * rng.uniform(.3, .7)
        cv2.ellipse(frame, (int(bx + rng.uniform(-.3, .3) * hw), int(by)), (int(hw), int(hw * 1.4)), 0, 0, 360, skin, -1)
        if rng.random() < .6:   # thumb over the edge of the phone
            side = corners[:, 0].min() if rng.random() < .5 else corners[:, 0].max()
            cv2.ellipse(frame, (int(side), int(rng.uniform(y0, y1))), (int(hw * .3), int(hw * .5)), 0, 0, 360, skin, -1)
    taken.append((x0, y0, x1, y1))
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    return cls, (x0 + x1) / 2 / W, (y0 + y1) / 2 / H, (x1 - x0) / W, (y1 - y0) / H


def camera(frame, rng):
    f = frame.astype(np.float32)
    if rng.random() < .5:
        k = int(rng.choice([3, 5])); f = cv2.GaussianBlur(f, (k, k), 0)
    if rng.random() < .25:   # motion blur
        k = int(rng.choice([5, 7, 9])); kern = np.zeros((k, k), np.float32); kern[k // 2] = 1 / k
        f = cv2.filter2D(f, -1, cv2.warpAffine(kern, cv2.getRotationMatrix2D((k / 2, k / 2), rng.uniform(0, 180), 1), (k, k)))
    f = f * rng.uniform(.7, 1.2) + rng.uniform(-20, 20) + rng.normal(0, rng.uniform(1, 6), f.shape)
    f = np.clip(f, 0, 255).astype(np.uint8)
    if rng.random() < .5:   # lower resolution camera, then back
        s = rng.uniform(.5, .9); f = cv2.resize(cv2.resize(f, None, fx=s, fy=s, interpolation=cv2.INTER_AREA), (W, H))
    return cv2.imdecode(cv2.imencode('.jpg', f, [cv2.IMWRITE_JPEG_QUALITY, int(rng.uniform(45, 92))])[1], 1)


def make(split, count, seed, bgs):
    rng = np.random.default_rng(seed)
    (OUT / 'images' / split).mkdir(parents=True, exist_ok=True); (OUT / 'labels' / split).mkdir(parents=True, exist_ok=True)
    for i in range(count):
        frame = cv2.resize(cv2.imread(str(bgs[int(rng.integers(len(bgs)))])), (W, H))
        if rng.random() < .5:
            frame = cv2.flip(frame, 1)
        labels, taken = [], []
        n = 0 if rng.random() < .1 else int(rng.choice([1, 1, 1, 2, 3]))
        tries = 0
        while len(labels) < n and tries < 20:
            tries += 1
            r = paste(frame, i % len(CLASSES) if not labels else int(rng.integers(len(CLASSES))), rng, taken)
            if r:
                labels.append(r)
        frame = camera(frame, rng)
        cv2.imwrite(str(OUT / 'images' / split / ('%05d.jpg' % i)), frame)
        (OUT / 'labels' / split / ('%05d.txt' % i)).write_text(''.join('%d %.6f %.6f %.6f %.6f\n' % l for l in labels))


if __name__ == '__main__':
    train, val = (int(a) for a in (sys.argv[1:3] if len(sys.argv) > 2 else (4000, 400)))
    bgs = backgrounds(); cut = int(len(bgs) * .85)
    make('train', train, 1, bgs[:cut]); make('val', val, 2, bgs[cut:])
    (OUT / 'data.yaml').write_text('path: %s\ntrain: images/train\nval: images/val\nnames:\n%s' % (
        OUT.as_posix(), ''.join('  %d: %s\n' % (i, c) for i, c in enumerate(CLASSES))))
    print('dataset ready', train, val)
