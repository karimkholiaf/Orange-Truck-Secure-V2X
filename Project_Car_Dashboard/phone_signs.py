"""Phone sign images for the car camera, plus a distance test.

make_signs() draws each sign as a full-screen phone image (1080x1920, dark background so
the screen glare is low). test_range() pastes each sign at decreasing sizes into a real
car-camera frame (smaller = farther away) and runs the car's own SignDetector on it,
reporting the smallest size still recognised.

Run: python phone_signs.py            (writes phone_signs/*.png and phone_signs/range.json)
"""
import json
import math
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'phone_signs'
FONT = cv2.FONT_HERSHEY_SIMPLEX
RED = (36, 28, 210); WHITE = (255, 255, 255); BLACK = (20, 20, 20); BLUE = (170, 85, 0)
YELLOW = (0, 200, 255)


def canvas(size=900):
    return np.full((size, size, 3), 255, np.uint8)


def text_center(img, s, cy, scale, color, thick, font=FONT):
    (w, h), _ = cv2.getTextSize(s, font, scale, thick)
    cv2.putText(img, s, ((img.shape[1] - w) // 2, cy + h // 2), font, scale, color, thick, cv2.LINE_AA)


def stop_sign():
    img = canvas(); c = 450; r = 430
    pts = np.array([(c + r * math.cos(math.radians(22.5 + 45 * i)), c + r * math.sin(math.radians(22.5 + 45 * i))) for i in range(8)], np.int32)
    cv2.fillPoly(img, [pts], WHITE)
    pts2 = np.array([(c + (r - 18) * math.cos(math.radians(22.5 + 45 * i)), c + (r - 18) * math.sin(math.radians(22.5 + 45 * i))) for i in range(8)], np.int32)
    cv2.fillPoly(img, [pts2], RED)
    pts3 = np.array([(c + (r - 40) * math.cos(math.radians(22.5 + 45 * i)), c + (r - 40) * math.sin(math.radians(22.5 + 45 * i))) for i in range(8)], np.int32)
    cv2.polylines(img, [pts3], True, WHITE, 14, cv2.LINE_AA)
    text_center(img, 'STOP', c, 6.4, WHITE, 34, cv2.FONT_HERSHEY_DUPLEX)
    return img


def draw_number(img, n, size=900):
    """Bold Arial number centred in the disc (clear 6 / 8 / 3 shapes at a distance)."""
    from PIL import Image, ImageDraw, ImageFont
    pil = Image.fromarray(img[:, :, ::-1])
    d = ImageDraw.Draw(pil); s = str(n)
    font = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', int(size * (0.42 if len(s) == 2 else 0.27)))
    l, t, r, b = d.textbbox((0, 0), s, font=font)
    d.text(((size - (r - l)) / 2 - l, (size - (b - t)) / 2 - t), s, font=font, fill=(20, 20, 20))
    return np.array(pil)[:, :, ::-1].copy()


def speed_sign(n):
    """Like the printed props the model was trained on: white disc, thin red ring, bold black number."""
    img = canvas(); c = 450
    cv2.circle(img, (c, c), 440, (225, 225, 225), -1, cv2.LINE_AA)
    cv2.circle(img, (c, c), 400, (40, 40, 185), 58, cv2.LINE_AA)
    return draw_number(img, n)


def light(color_index):
    """Traffic-light prop: dark box with three lamps in a white border (0 red, 1 yellow, 2 green)."""
    img = np.full((900, 900, 3), 255, np.uint8)
    cv2.rectangle(img, (180, 40), (720, 860), (235, 235, 235), -1)
    cv2.rectangle(img, (215, 75), (685, 825), (45, 45, 50), -1)
    lit = [(60, 60, 235), (40, 190, 235), (90, 215, 110)]
    for i in range(3):
        cy = 205 + i * 245
        cv2.circle(img, (450, cy), 108, (25, 25, 28), -1, cv2.LINE_AA)
        if i == color_index:
            cv2.circle(img, (450, cy), 96, lit[i], -1, cv2.LINE_AA)
            cv2.circle(img, (420, cy - 30), 26, (240, 240, 240), -1, cv2.LINE_AA)
    return img


def bump_sign():
    """Warning triangle with a speed-hump symbol."""
    img = canvas(); c = 450
    tri = np.array([(c, 40), (870, 820), (30, 820)], np.int32)
    cv2.fillPoly(img, [tri], RED)
    inner = np.array([(c, 175), (745, 755), (155, 755)], np.int32)
    cv2.fillPoly(img, [inner], WHITE)
    cv2.rectangle(img, (270, 620), (630, 650), BLACK, -1)
    cv2.ellipse(img, (c, 620), (120, 110), 0, 180, 360, BLACK, -1, cv2.LINE_AA)
    return img


def parking_sign():
    img = canvas()
    cv2.rectangle(img, (40, 40), (860, 860), BLUE, -1)
    cv2.rectangle(img, (70, 70), (830, 830), WHITE, 12)
    text_center(img, 'P', 450, 17, WHITE, 70, cv2.FONT_HERSHEY_DUPLEX)
    return img


SIGNS = {
    'stop': (stop_sign, 'stop_sign'),
    'red_light': (lambda: light(0), 'red_light'),
    'yellow_light': (lambda: light(1), 'yellow_light'),
    'green_light': (lambda: light(2), 'green_light'),
    'bump': (bump_sign, 'bump_sign'),
    'parking': (parking_sign, 'parking_area'),
}
for n in (10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120, 130):
    SIGNS['speed_%d' % n] = ((lambda n=n: speed_sign(n)), 'speed limit %d' % n)


def phone(img, name):
    """1080x1920 portrait phone screen, sign centred on black."""
    screen = np.zeros((1920, 1080, 3), np.uint8)
    s = cv2.resize(img, (1000, 1000), interpolation=cv2.INTER_AREA)
    screen[460:1460, 40:1040] = s
    return screen


def place(background, sign, width, cx, cy, tilt=0.):
    """Paste the sign (as seen on a phone held at the car) at the given width in pixels."""
    h = int(round(width * sign.shape[0] / sign.shape[1]))
    small = cv2.resize(sign, (width, h), interpolation=cv2.INTER_AREA)
    frame = background.copy()
    x0, y0 = int(cx - width / 2), int(cy - h / 2)
    x1, y1 = max(0, x0), max(0, y0); x2, y2 = min(frame.shape[1], x0 + width), min(frame.shape[0], y0 + h)
    frame[y1:y2, x1:x2] = small[y1 - y0:y2 - y0, x1 - x0:x2 - x0]
    # mild camera blur and noise
    frame = cv2.GaussianBlur(frame, (3, 3), 0)
    return np.clip(frame.astype(np.int16) + np.random.default_rng(1).normal(0, 3, frame.shape), 0, 255).astype(np.uint8)


def test_range(detector, backgrounds, widths=(240, 180, 140, 110, 90, 75, 60, 50, 42, 35, 28)):
    report = {}
    for name, (draw, label) in SIGNS.items():
        sign = draw(); found = {}
        for w in widths:
            hits = 0; trials = 0
            for bg in backgrounds:
                for cx in (bg.shape[1] * .5, bg.shape[1] * .3, bg.shape[1] * .7):
                    trials += 1
                    labels = [d['label'] for d in detector.detect(place(bg, sign, w, int(cx), int(bg.shape[0] * .4)))]
                    hits += label in labels
            found[w] = '%d/%d' % (hits, trials)
        smallest = min([w for w in widths if int(found[w].split('/')[0]) == int(found[w].split('/')[1])], default=None)
        report[name] = dict(label=label, smallest_reliable_px=smallest, by_width=found)
        print('%-14s %-18s smallest reliable %s px  %s' % (name, label, smallest, ' '.join('%d:%s' % kv for kv in found.items())), flush=True)
    return report


def make_signs():
    OUT.mkdir(exist_ok=True)
    # Digit templates for the Pi's reader, cut from the exact same drawings.
    import phone_sign_reader as R
    R.save_templates({n: cv2.cvtColor(speed_sign(n), cv2.COLOR_BGR2GRAY) for n in R.SPEEDS})
    for name, (draw, _) in SIGNS.items():
        cv2.imwrite(str(OUT / (name + '.png')), phone(draw(), name))


if __name__ == '__main__':
    import sys
    sys.path.insert(0, str(ROOT))
    import sign_detector
    sign_detector.ALLOWED = set(sign_detector.TRAFFIC) | set(sign_detector.SPEEDS)   # test every class the models know
    det = sign_detector.SignDetector()
    bgs = [cv2.imread(str(p)) for p in sorted((ROOT / 'results/lane_sequence_20261108').glob('*.jpg'))[:200:100]]
    make_signs()
    rep = test_range(det, bgs)
    (OUT / 'range.json').write_text(json.dumps(rep, indent=1))
