"""Original YOLO OpenVINO models, latest-frame worker; never owns the motors."""
import queue
import threading
import time
from pathlib import Path
import cv2
import numpy as np

TRAFFIC = ['bump_sign','green_light','parking_area','red_light','speed_sign','stop_sign','yellow_light']
SPEEDS = ['speed limit '+str(n) for n in (10,100,110,120,130,20,30,40,50,60,70,80,90)]
YOLO_SKIP = {'parking_area'}
# Recognise only the project's own phone sign images (phone_signs/*.png), read by
# phone_sign_reader. The old YOLO models mixed them up (speed signs as parking, 20 as 120 ...).
PHONE_ONLY = True
# Which detector the car uses:
#   'phone_model'  - YOLO11n trained on the 19 phone sign images (sign_models/phone_signs)
#   'phone_reader' - colour / shape / template reader (phone_sign_reader.py), no model
#   'yolo'         - the two original YOLO models
MODE = 'phone_model'
PHONE_CLASSES = ['stop_sign', 'red_light', 'yellow_light', 'green_light', 'bump_sign', 'parking_area'] +                 ['speed limit %d' % n for n in (10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120, 130)]
PHONE_MODEL = Path(__file__).parent / 'sign_models' / 'phone_signs' / 'phone_signs.xml'
ALLOWED = {'stop_sign','red_light','green_light','yellow_light','bump_sign','parking_area'} | set(SPEEDS)


class SignDetector:
    def __init__(self):
        self.mode = MODE if (MODE != 'phone_model' or PHONE_MODEL.exists()) else 'phone_reader'
        if self.mode == 'phone_model':
            import openvino as ov
            core = ov.Core()
            model = core.compile_model(str(PHONE_MODEL), 'CPU', {'INFERENCE_NUM_THREADS': 2})
            self.models = [(model, PHONE_CLASSES)]
            # Speed limits come from the original speed-sign model (trained on the physical printed signs).
            speed = core.compile_model(str(Path(__file__).parent/'sign_models'/'best_speed_limits'/'best_speed_limits.xml'), 'CPU', {'INFERENCE_NUM_THREADS': 2})
            self.speed_model = [(speed, SPEEDS)]
            return
        if self.mode == 'phone_reader':
            return
        import openvino as ov
        core = ov.Core()
        self.orb = cv2.ORB_create(nfeatures=1000, fastThreshold=10)
        self.reference = cv2.imread(str(Path(__file__).parent/'sign_models/stop_reference.png'),0)
        self.ref_points,self.ref_desc = self.orb.detectAndCompute(self.reference,None)
        self.models = []
        for name, labels in [('best_traffic_signs', TRAFFIC), ('best_speed_limits', SPEEDS)]:
            path = Path(__file__).parent/'sign_models'/name/(name+'.xml')
            model = core.compile_model(str(path), 'CPU', {'INFERENCE_NUM_THREADS': 2})
            self.models.append((model, labels))

    # Far-away signs are small: besides the whole frame, look again at the centre of the
    # picture at about twice the resolution (where a sign held in front of the car appears).
    ZOOM = (0.25, 0.08, 0.75, 0.75)   # x0, y0, x1, y1 as fractions of the frame

    def detect(self, frame):
        if self.mode == 'phone_model':
            return self.detect_combined(frame)
        if self.mode == 'phone_reader':
            return self.read_phone_signs(frame)
        h, w = frame.shape[:2]
        x0, y0, x1, y1 = (int(self.ZOOM[0]*w), int(self.ZOOM[1]*h), int(self.ZOOM[2]*w), int(self.ZOOM[3]*h))
        found = self.detect_view(frame) + [dict(d, box=[d['box'][0]+x0, d['box'][1]+y0, d['box'][2], d['box'][3]], view='zoom')
                                            for d in self.detect_view(frame[y0:y1, x0:x1], min_px=8, models=self.models[:1])]
        found += self.read_phone_signs(frame)
        # Merge duplicates of the same label seen more than once.
        merged = []
        for d in sorted(found, key=lambda d: -d['confidence']):
            bx, by, bw, bh = d['box']
            if not any(m['label'] == d['label'] and abs((m['box'][0]+m['box'][2]/2)-(bx+bw/2)) < max(bw, m['box'][2]) and
                       abs((m['box'][1]+m['box'][3]/2)-(by+bh/2)) < max(bh, m['box'][3]) for m in merged):
                merged.append(d)
        return merged + self.detect_prop(frame)

    def detect_combined(self, frame):
        """Trained model finds the signs; the image reader confirms what they say.
        - speed signs: the number is read inside the model's box (the model mixes up 100/110, 90/80)
        - traffic lights: the lit lamp inside the box decides the colour
        - STOP / bump / parking: the model alone (it is reliable for these)
        - the reader also scans the whole frame and adds speed signs / lights the model missed."""
        try:
            import phone_sign_reader as reader
        except Exception:
            reader = None
        H, W = frame.shape[:2]
        out = []
        for d in self.detect_view(frame, min_px=8, conf=.35):
            label, conf = d['label'], d['confidence']
            if label.startswith('speed limit'):
                continue          # speed limits: original speed model below (physical signs)
            speed, light = label.startswith('speed limit'), label.endswith('_light')
            if (speed or light) and reader is not None:
                x, y, w, h = d['box']; px, py = int(.35 * w) + 4, int(.35 * h) + 4
                x0, y0, x1, y1 = max(0, x - px), max(0, y - py), min(W, x + w + px), min(H, y + h + py)
                crop = frame[y0:y1, x0:x1]
                k = 2 if max(w, h) < 70 else 1                       # small signs: read at twice the size
                if k > 1:
                    crop = cv2.resize(crop, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
                hits = [r for r in reader.read(crop) if r['label'].startswith('speed limit') == speed and r['label'].endswith('_light') == light]
                if hits:
                    best = max(hits, key=lambda r: r['confidence'])
                    out.append(dict(label=best['label'], confidence=round(max(conf, best['confidence']), 3), box=d['box'], method='model+reader'))
                    continue
                if conf < .7:                                         # not confirmed and not sure: skip
                    continue
            elif conf < .55:
                continue
            out.append(dict(d, method='model'))
        # Lights: red/yellow only when the trained model finds the light box (a false red/yellow stops the
        # car until green). Green may also come from the whole-frame reader, so a wait is always released.
        if reader is not None:
            for r in reader.read(frame):
                if r['label'] == 'green_light' and not self.overlaps(r, out):
                    out.append(r)
        # a speed reading on top of a sign already identified (e.g. STOP) is the speed model misreading it
        out += [dict(d, method='speed_model') for d in self.detect_view(frame, models=self.speed_model) if not self.overlaps(d, out)]
        return out

    @staticmethod
    def overlaps(r, found):
        x, y, w, h = r['box']
        for d in found:
            X, Y, Wd, Hd = d['box']
            if x < X + Wd and X < x + w and y < Y + Hd and Y < y + h:
                return True
        return False

    def read_phone_signs(self, frame):
        try:
            import phone_sign_reader
            return phone_sign_reader.read(frame)
        except Exception:
            return []

    def detect_view(self, frame, min_px=12, models=None, conf=.55):
        # The zoomed view runs only the traffic-sign model: speed limits are read by
        # phone_sign_reader at long range, so a second speed-model pass is not needed.
        h, w = frame.shape[:2]
        results = []
        for model, names in (models or self.models):
            shape = model.input(0).shape
            size = int(shape[2])
            scale = min(size/w, size/h)
            nw, nh = round(w*scale), round(h*scale)
            px, py = (size-nw)//2, (size-nh)//2
            canvas = np.full((size,size,3), 114, np.uint8)
            canvas[py:py+nh,px:px+nw] = cv2.resize(frame,(nw,nh))
            inp = canvas[:,:,::-1].transpose(2,0,1)[None].astype(np.float32)/255.
            pred = np.asarray(model(inp)[model.output(0)])[0]
            if pred.shape[0] == 4+len(names):
                pred = pred.T
            boxes, scores, labels = [], [], []
            for row in pred:
                cls = int(np.argmax(row[4:]))
                confidence = float(row[4+cls])
                # The YOLO model's 'parking_area' fires on speed signs and other phone signs;
                # parking comes only from phone_sign_reader (blue square with a white P).
                if names[cls] not in ALLOWED or (names is not PHONE_CLASSES and names[cls] in YOLO_SKIP) or confidence < conf:
                    continue
                cx,cy,bw,bh = row[:4]
                x,y = (cx-bw/2-px)/scale,(cy-bh/2-py)/scale
                bw,bh = bw/scale,bh/scale
                if min(bw,bh) < min_px:
                    continue
                boxes.append([int(x),int(y),int(bw),int(bh)])
                scores.append(confidence);labels.append(names[cls])
            if boxes:
                for i in np.asarray(cv2.dnn.NMSBoxes(boxes,scores,.55,.45)).reshape(-1):
                    results.append(dict(label=labels[i],confidence=round(scores[i],3),box=boxes[i]))
        return results

    def detect_prop(self, frame):
        h, w = frame.shape[:2]
        results = []
        # The supplied handwritten white STOP prop is absent from the original
        # model's training distribution. Match its actual printed lettering using
        # local features and a geometrically consistent planar transformation.
        gray=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
        points,desc=self.orb.detectAndCompute(gray,None)
        if desc is not None and self.ref_desc is not None:
            pairs=cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(self.ref_desc,desc,k=2)
            matches=[pair[0] for pair in pairs if len(pair)==2 and pair[0].distance<.7*pair[1].distance]
            if len(matches)>=12:
                src=np.float32([self.ref_points[m.queryIdx].pt for m in matches])
                dst=np.float32([points[m.trainIdx].pt for m in matches])
                homography,mask=cv2.findHomography(src,dst,cv2.RANSAC,3.)
                if homography is not None and mask is not None and mask.sum()>=12 and mask.mean()>=.55:
                    rh,rw=self.reference.shape
                    corners=np.float32([[0,0],[rw,0],[rw,rh],[0,rh]]).reshape(-1,1,2)
                    quad=cv2.perspectiveTransform(corners,homography)
                    x,y,bw,bh=cv2.boundingRect(quad)
                    area=abs(cv2.contourArea(quad))
                    if (cv2.isContourConvex(quad) and 300<area<w*h*.6 and
                        .5<bw/max(1,bh)<3 and x>=-10 and y>=-10 and x+bw<w+10 and y+bh<h+10):
                        results.append(dict(label='stop_sign',confidence=round(float(mask.mean()),3),
                                            box=[x,y,bw,bh],method='prop_feature_match'))
        return results


class SignWorker:
    def __init__(self, policy, stop):
        self.policy, self.stop = policy, stop
        self.frames = queue.Queue(maxsize=1)
        self.boxes = []
        self.thread = threading.Thread(target=self.run,daemon=True)
        self.thread.start()

    def submit(self, frame, captured):
        try:self.frames.put_nowait((frame.copy(),captured))
        except queue.Full:
            try:self.frames.get_nowait()
            except queue.Empty:pass
            try:self.frames.put_nowait((frame.copy(),captured))
            except queue.Full:pass

    def run(self):
        try:
            detector = SignDetector()
            while not self.stop.is_set():
                try:frame,captured = self.frames.get(timeout=.2)
                except queue.Empty:continue
                if time.monotonic()-captured > .5:continue
                boxes = detector.detect(frame)
                self.boxes = boxes;self.boxes_at = time.monotonic()
                self.policy.observe([b['label'] for b in boxes],captured)
        except Exception as exc:
            self.policy.observe([],time.monotonic(),str(exc))

    def recent_boxes(self, max_age=1.):
        """Sign boxes seen in the last max_age seconds (the lane detector ignores these areas)."""
        if time.monotonic()-getattr(self,'boxes_at',-1e9) > max_age:return []
        return [b['box'] for b in self.boxes]

    def draw(self, frame):
        if self.policy.at is None or time.monotonic()-self.policy.at > 2:return
        for b in self.boxes:
            x,y,w,h=b['box']
            cv2.rectangle(frame,(x,y),(x+w,y+h),(0,140,255),2)
            cv2.putText(frame,b['label'],(max(0,x),max(15,y-5)),cv2.FONT_HERSHEY_SIMPLEX,.5,(0,140,255),2)
