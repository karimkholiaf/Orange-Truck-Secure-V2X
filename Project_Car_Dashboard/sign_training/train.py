"""Train the phone-sign YOLO model: python sign_training/train.py EPOCHS
Run with the training environment (Grad2/train_env)."""
import sys
from pathlib import Path

import truststore
truststore.inject_into_ssl()   # use the Windows certificate store for the weights download

from ultralytics import YOLO

HERE = Path(__file__).resolve().parent
epochs = int(sys.argv[1]) if len(sys.argv) > 1 else 15
model = YOLO(sys.argv[2] if len(sys.argv) > 2 else 'yolo11n.pt')
model.train(data=str(HERE / 'dataset' / 'data.yaml'), epochs=epochs, imgsz=320, batch=32, device='cpu',
            workers=8, project=str(HERE / 'runs'), name='phone_signs', exist_ok=True, patience=0,
            # the dataset already has tilt / blur / glare; keep the built-in augmentation light and
            # never flip left-right (it would mirror the numbers)
            fliplr=0.0, mosaic=0.5, degrees=0, scale=0.3, translate=0.1, hsv_h=0.01, hsv_s=0.4, hsv_v=0.3,
            plots=False, verbose=False, lr0=float(sys.argv[3]) if len(sys.argv) > 3 else 0.01, warmup_epochs=0 if len(sys.argv) > 2 else 3)
