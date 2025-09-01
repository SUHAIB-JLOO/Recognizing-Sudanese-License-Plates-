# Sudanese ANPR — YOLOv5 + MobileNetV2 + Desktop App + Backend

Real-time recognition of Sudanese license plates.  
Detect full plate and sub-regions with YOLOv5. Segment + classify Arabic digits and Arabic state code with MobileNetV2. Operates a gate (Entry/Exit) via a Tkinter desktop app and logs events to a PHP/MongoDB backend.

---



**Python libs (main)**
- torch (as installed for your GPU/CPU)
- opencv-python
- pillow
- numpy
- tkinter (bundled with Python on Windows)

**Backend PHP deps**
- `mongodb/mongodb` (Composer)

---

## Project Structure

Adjust to your repo, but this is the typical layout:

```
.
├─ app_gui.py               # Tkinter UI (Entry/Exit tabs, barrier)
├─ camera_manager.py        # Webcam loop, overlays, returns full_plate
├─ plate_recognizer.py      # YOLOv5 + preprocessing + MobileNetV2 pipeline
├─ api_client.py            # Minimal HTTP client to backend
├─ weights/
│  └─ plate.pt              # YOLOv5 weights (custom). Or set path in code.
├─ recognized_regions/      
├─ backend/
│  ├─ api.php
│  ├─ CarRepository.php
│  ├─ ParkingService.php
│  ├─ db.php
│  ├─ index.php
│  ├─ composer.json
│  └─ public/styles.css
├─ data/                    # YOLO data + labels 
├─ runs/                    # YOLO training outputs (optional)
└─ docs/figures/            
```

---

## Setup

```bash
# 1) Python venv
python -m venv .venv
. .venv/Scripts/activate         # Windows
# source .venv/bin/activate      # Linux/macOS

# 2) Install Python deps
pip install --upgrade pip
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121  # adjust for your CUDA/CPU
pip install opencv-python pillow numpy requests

# 3) Get YOLOv5 code (if you train locally)
git clone https://github.com/ultralytics/yolov5
pip install -r yolov5/requirements.txt

# 4) Place weights
# Option A: plate_recognizer.py points to yolov5\runs\train\exp10\weights\best.pt
# Option B: copy to ./weights/plate.pt and update the path in plate_recognizer.py
```

**GPU note:** If you don’t have CUDA, PyTorch CPU wheels are fine; expect lower FPS.

---

## Training (YOLOv5)

Dataset: **~491 train / 91 test** (Sudanese plates; 3 classes).

`data.yaml` example:
```yaml
train: data/images/train
val:   data/images/val
test:  data/images/test
nc: 3
names: [LP, Arabic number, State code]
```

Train (example):
```bash
cd yolov5
python train.py --img 640 --epochs 100 --batch 16 \
  --data ../data/data.yaml --weights yolov5s.pt \
  --project runs/train --name sudan_lp --seed 42
```



Copy `best.pt` to your project (or keep the original path referenced in `plate_recognizer.py`).

---

## Running the Desktop App

```bash
# Activate venv first
python app_gui.py
```



## Backend (PHP + MongoDB)

```bash
cd backend
composer install    # installs mongodb/mongodb
# Configure db.php for your MongoDB URI and DB name (default: parking_system)
# Serve with built-in PHP server or your stack (XAMPP, Nginx, Apache)
php -S localhost:8000
```




> **Security:** CORS is open; no auth. Fine on a trusted LAN. If exposed, add API keys or mTLS and rate limits.

---

## API Contract

**POST** `/api.php`  
Content-Type: `application/json`

Request:
```json
{
  "licensePlate": "١٢٣٤٥ ٥ج",
  "entryTime": "2025-08-21 15:04:05",
  "status": "parked"   // or "left"
}
```

Response (success):
```json
{"status":"success"}
```

Response (error):
```json
{"status":"error","message":"..."}
```

---

## Configuration

You can hardcode or centralize in a `config.json`:

```json
{
  "yolo": {
    "weights": "weights/plate.pt",
    "imgsz": 640,
    "conf_thres": 0.35,
    "iou_thres": 0.45,
    "device": "auto"
  },
  "preprocess": {
    "median_ksize": 3,
    "adaptive_block": 35,
    "adaptive_C": 7,
    "morph_close": 3
  },
  "state_region": {
    "top_crop_ratio": 0.70,
    "left_split_ratio": 0.40
  },
  "thresholds": {
    "digits": 0.70,
    "state_letters": 0.80
  },
  "api": {
    "url": "http://localhost:8000/api.php",
    "timeout_sec": 5
  }
}


---

### Quick Commands (copy/paste)

```bash
# Train detector (example)
python yolov5/train.py --img 640 --epochs 100 --data data/data.yaml \
  --weights yolov5s.pt --project runs/train --name sudan_lp --seed 42

# Run desktop app
python app_gui.py

# Start backend
cd backend && composer install && php -S localhost:8000
```
