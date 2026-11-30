"""Direct reader for the project's own phone sign images (phone_signs/*.png).

The trained YOLO models only recognise speed signs when they fill a large part of the
picture and never recognised the parking sign. These images have a known design, so they
can be read reliably at a distance with colour, shape and template matching:
  * speed limit: red ring around a white disc, number compared with the digits we draw;
  * parking: blue square with a white "P";
  * traffic light: dark box with one lit lamp; colour and position give red/yellow/green.
Pure OpenCV, a few milliseconds per frame on the Pi. Used together with the YOLO models.
"""
from pathlib import Path

import cv2
import numpy as np

SPEEDS = (10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120, 130)
T = 40   # template size (pixels)


def render_number(n, size=900):
    """Same drawing as phone_signs.speed_sign: bold black number in the white disc."""
    img = np.full((size, size), 255, np.uint8)
    s = str(n); scale = (8.2 if len(s) == 2 else 5.6) * size / 900
    (w, h), _ = cv2.getTextSize(s, cv2.FONT_HERSHEY_DUPLEX, scale, max(1, int(30 * size / 900)))
    cv2.putText(img, s, ((size - w) // 2, size // 2 + h // 2), cv2.FONT_HERSHEY_DUPLEX, scale, 0,
                max(1, int(30 * size / 900)), cv2.LINE_AA)
    return img


def disc_crop(gray, cx, cy, r):
    """Square crop of the inner disc (inside the red ring) normalised to T x T, dark = 1."""
    k = .66 * r
    x0, y0, x1, y1 = int(cx - k), int(cy - k), int(cx + k), int(cy + k)
    if x0 < 0 or y0 < 0 or x1 > gray.shape[1] or y1 > gray.shape[0] or x1 - x0 < 8:
        return None
    crop = cv2.resize(gray[y0:y1, x0:x1], (T, T), interpolation=cv2.INTER_AREA).astype(np.float32)
    lo, hi = np.percentile(crop, 5), np.percentile(crop, 95)
    if hi - lo < 40:
        return None
    return np.clip((hi - crop) / (hi - lo), 0, 1)


def tight(ink):
    """Crop to the digits and resize to 24 x 48; also return width/height of the digits."""
    mask = (ink > .45).astype(np.uint8)
    # Remove anything touching the crop edge (left-over pieces of the red ring).
    n, lab, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
    for i in range(1, n):
        x, y, w, h = stats[i, :4]
        if x == 0 or y == 0 or x + w >= mask.shape[1] or y + h >= mask.shape[0]:
            mask[lab == i] = 0
    ink = ink * mask
    ys, xs = np.nonzero(mask)
    if len(xs) < 6:
        return None, 0
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    return cv2.resize(ink[y0:y1, x0:x1], (48, 24), interpolation=cv2.INTER_AREA), (x1 - x0) / max(1, y1 - y0)


TEMPLATE_FILE = Path(__file__).resolve().parent / 'sign_models' / 'speed_templates.npz'


def save_templates(gray_signs):
    """gray_signs: {number: 900x900 grayscale sign}. Called by phone_signs.make_signs()."""
    arrays = {}
    for n, g in gray_signs.items():
        t, ratio = tight(disc_crop(g, 450, 450, 371))
        arrays['t%d' % n] = t; arrays['r%d' % n] = np.float32(ratio)
    np.savez(TEMPLATE_FILE, **arrays)
    load_templates()


TEMPLATES = {}


WEIGHTS = {}


def load_templates():
    TEMPLATES.clear()
    if TEMPLATE_FILE.exists():
        data = np.load(TEMPLATE_FILE)
        for n in SPEEDS:
            TEMPLATES[n] = (data['t%d' % n], float(data['r%d' % n]))
    else:   # fallback: OpenCV font (less distinct 6 / 8)
        for n in SPEEDS:
            TEMPLATES[n] = tight(disc_crop(render_number(n), 450, 450, 371))
    for three in (False, True):
        group = np.stack([TEMPLATES[n][0] for n in SPEEDS if (n >= 100) == three])
        w = group.std(axis=0)
        WEIGHTS[three] = cv2.GaussianBlur(w / (w.max() + 1e-6), (5, 5), 0) + .1


def match_number(ink):
    """Best template by normalised correlation of the cropped digits; returns (number, score, margin)."""
    v, ratio = tight(ink)
    if v is None:
        return None, 0., 0.
    v = v - v.mean()
    scores = []
    for n, (t, tr) in TEMPLATES.items():
        if abs(ratio - tr) > .45 * tr:          # 2-digit and 3-digit numbers have different widths
            continue
        # Weight the pixels where numbers of the same length differ (the changing digit),
        # so 6 / 8 or 110 / 130 are told apart.
        wgt = WEIGHTS[n >= 100]
        a_, b_ = (t - t.mean()) * wgt, v * wgt
        whole = float((t - t.mean()).ravel() @ v.ravel() / (np.linalg.norm(t - t.mean()) * np.linalg.norm(v) + 1e-6))
        digit = float((a_ * b_).sum() / (np.sqrt((a_ * a_).sum() * (b_ * b_).sum()) + 1e-6))
        scores.append((.3 * whole + .7 * digit, n))
    if len(scores) < 2:
        return (scores[0][1], scores[0][0], scores[0][0]) if scores else (None, 0., 0.)
    scores.sort(reverse=True)
    (s1, n1), (s2, n2) = scores[0], scores[1]
    # Close call (e.g. 60 / 80): decide only on the pixels where those two numbers differ.
    if s1 - s2 < .1:
        t1, t2 = TEMPLATES[n1][0], TEMPLATES[n2][0]
        diff = np.abs(t1 - t2) > .35
        if diff.sum() >= 8:
            obs = v[diff] + v.mean()
            e1, e2 = np.abs(obs - t1[diff]).mean(), np.abs(obs - t2[diff]).mean()
            if e2 < e1:
                n1, n2 = n2, n1
            return n1, max(s1, s2), abs(e1 - e2)
    return n1, s1, s1 - s2


def read(frame, min_radius=9):
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    H, S, V = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    found = []

    # ---- speed limits: red ring ----
    red = (((H <= 10) | (H >= 165)) & (S > 80) & (V > 60)).astype(np.uint8) * 255
    red = cv2.morphologyEx(red, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    for c in cv2.findContours(red, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
        (cx, cy), r = cv2.minEnclosingCircle(c)
        x, y, w, h = cv2.boundingRect(c)
        if r < min_radius or not .75 < w / max(h, 1) < 1.33:
            continue
        # ring: red along the circle, not red (white) inside
        ring = np.zeros(red.shape, np.uint8); cv2.circle(ring, (int(cx), int(cy)), int(r * .93), 255, max(2, int(r * .1)))
        inner = np.zeros(red.shape, np.uint8); cv2.circle(inner, (int(cx), int(cy)), int(r * .62), 255, -1)
        if ring.sum() == 0 or inner.sum() == 0:
            continue
        ring_red = (red[ring > 0] > 0).mean(); inner_red = (red[inner > 0] > 0).mean()
        inner_bright = (V[inner > 0] > 110).mean()
        if ring_red < .6 or inner_red > .15 or inner_bright < .35:
            continue
        ink = disc_crop(gray, cx, cy, r * (371 / 440))
        if ink is None:
            continue
        n, score, margin = match_number(ink)
        if n is not None and score > .6 and margin > .04:
            found.append(dict(label='speed limit %d' % n, confidence=round(score, 3),
                              box=[x, y, w, h], method='phone_template'))

    # ---- stop: solid red octagon with white STOP; bump: red triangle (apex up), white inside ----
    for c in cv2.findContours(red, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
        x, y, w, h = cv2.boundingRect(c)
        if min(w, h) < 2 * min_radius or cv2.contourArea(c) < .3 * w * h:
            continue
        hull = cv2.convexHull(c); fill = cv2.contourArea(c) / max(cv2.contourArea(hull), 1)
        poly = cv2.approxPolyDP(hull, .04 * cv2.arcLength(hull, True), True)
        region = np.zeros(red.shape, np.uint8); cv2.drawContours(region, [hull], -1, 255, -1)
        inside = region > 0
        red_share = (red[inside] > 0).mean(); white_share = ((V[inside] > 150) & (S[inside] < 70)).mean()
        # a lit red lamp is also a red disc, but it sits in a dark box: the stop sign does not
        around = cv2.dilate(region, np.ones((5, 5), np.uint8), iterations=max(1, w // 20)) > 0
        around &= ~inside
        if .8 < w / h < 1.25 and 6 <= len(poly) <= 10 and fill > .75 and .45 < red_share < .98 and white_share > .05                 and np.median(V[around]) > 90:
            # STOP letters: the white sits in a horizontal band through the middle
            band = inside.copy(); band[:y + int(.3 * h)] = False; band[y + int(.7 * h):] = False
            if ((V[band] > 150) & (S[band] < 70)).mean() > white_share:
                found.append(dict(label='stop_sign', confidence=round(float(red_share), 3), box=[x, y, w, h], method='phone_template'))
                continue
        if len(poly) == 3 and .9 < w / h < 1.35:
            top = min(p[0][1] for p in poly); apex = [p[0] for p in poly if p[0][1] == top][0]
            inner_white = white_share
            if abs(apex[0] - (x + w / 2)) < .2 * w and .2 < inner_white < .7 and .25 < red_share < .75:
                # hump symbol: black inside the lower part
                low = inside.copy(); low[:y + int(.5 * h)] = False
                if (V[low] < 80).mean() > .05:
                    found.append(dict(label='bump_sign', confidence=.8, box=[x, y, w, h], method='phone_template'))

    # ---- parking: blue square with a white P ----
    blue = ((H >= 95) & (H <= 130) & (S > 110) & (V > 60)).astype(np.uint8) * 255
    for c in cv2.findContours(blue, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
        x, y, w, h = cv2.boundingRect(c)
        if min(w, h) < 2 * min_radius or not .75 < w / max(h, 1) < 1.33 or cv2.contourArea(c) < .8 * w * h:
            continue
        inside = gray[y + h // 8:y + h - h // 8, x + w // 8:x + w - w // 8]
        white = (inside > np.percentile(inside, 50) + 40).astype(np.float32)
        if not .12 < white.mean() < .5:
            continue
        cols = white.mean(axis=0); rows = white.mean(axis=1)
        # "P": a full-height left stem and a bowl only in the upper half
        stem = cols.max() > .45 and np.argmax(cols) < len(cols) * .55
        upper, lower = white[:len(rows) // 2, len(cols) // 2:].mean(), white[len(rows) // 2:, len(cols) // 2:].mean()
        if stem and upper > lower * 1.6:
            found.append(dict(label='parking_area', confidence=round(float(min(1, upper - lower + .5)), 3),
                              box=[x, y, w, h], method='phone_template'))

    # ---- traffic lights: dark box, one lit lamp ----
    dark = (V < 75).astype(np.uint8) * 255
    dark = cv2.morphologyEx(dark, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    for c in cv2.findContours(dark, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
        x, y, w, h = cv2.boundingRect(c)
        if w < 2 * min_radius or not 1.25 < h / max(w, 1) < 2.1 or cv2.contourArea(c) < .55 * w * h:
            continue
        box_hsv = hsv[y:y + h, x:x + w]
        lit = (box_hsv[..., 1] > 90) & (box_hsv[..., 2] > 150)
        if lit.mean() < .03:
            continue
        ys = np.nonzero(lit)[0]; pos = ys.mean() / h
        hue = float(np.median(box_hsv[..., 0][lit]))
        colour = ('red' if (hue <= 10 or hue >= 165) else 'yellow' if hue <= 35 else 'green' if 40 <= hue <= 90 else None)
        expected = 'red' if pos < .38 else 'yellow' if pos < .62 else 'green'
        if colour and colour == expected and ys.std() / h < .12:
            found.append(dict(label=colour + '_light', confidence=.8, box=[x, y, w, h], method='phone_template'))
    return found


load_templates()
