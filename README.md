# Sudanese ANPR — YOLOv5 + MobileNetV2 + Desktop App + Backend

Real-time recognition of Sudanese license plates.  
Detect full plate and sub-regions with YOLOv5. Segment + classify Arabic digits and Arabic state code with MobileNetV2. Operates a gate (Entry/Exit) via a Tkinter desktop app and logs events to a PHP/MongoDB backend.

## Table of Contents
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Project Structure](#project-structure)
- [Setup](#setup)
- [Training (YOLOv5)](#training-yolov5)
- [Running the Desktop App](#running-the-desktop-app)
- [Backend (PHP + MongoDB)](#backend-php--mongodb)
- [API Contract](#api-contract)
- [Configuration](#configuration)
- [Evaluation & Metrics](#evaluation--metrics)
- [Troubleshooting](#troubleshooting)
- [Roadmap](#roadmap)
- [License & Notes](#license--notes)

---

## Architecture

```mermaid
flowchart LR
  CAM[Camera] --> GUI[Desktop App (Tkinter)]
  GUI -->|frame| REC[PlateRecognizer (YOLOv5 + preprocess + MobileNetV2)]
  REC -->|full_plate string| GUI
  GUI -->|POST JSON| API[api.php]
  API --> DB[(MongoDB)]
  DB --> DASH[Dashboard (index.php)]
  GUI -->|Manual Entry (bypass camera)| API
```

**Key constants**  
- Detector classes: `LP`, `Arabic number`, `State code`  
- State region cleanup: **top 70%** crop  
- State region split: **40% left** (digits) / **60% right** (letters)  
- Classifier cutoffs: **digits ≥ 0.70**, **state letters ≥ 0.80**  
- Arabic leading zero is stripped in the final number block

---

## Prerequisites

**OS / Toolchain**
- Windows 11 (64-bit) recommended (works on Linux/macOS with minor tweaks)
- Python **3.10**
- Git, pip / venv
- PHP **8.x**, Composer
- MongoDB **6.x** (local)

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
├─ recognized_regions/      # Saved crops, binaries, segmented chars
├─ backend/
│  ├─ api.php
│  ├─ CarRepository.php
│  ├─ ParkingService.php
│  ├─ db.php
│  ├─ index.php
│  ├─ composer.json
│  └─ public/styles.css
├─ data/                    # YOLO data + labels (if repo contains them)
├─ runs/                    # YOLO training outputs (optional)
└─ docs/figures/            # Screenshots & plots for documentation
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

Useful artifacts:
- `runs/train/sudan_lp/results.png` — learning curves
- `runs/train/sudan_lp/F1_curve.png`, `P_curve.png` — threshold curves
- `runs/train/sudan_lp/confusion_matrix.png`
- `runs/train/sudan_lp/weights/best.pt`

Copy `best.pt` to your project (or keep the original path referenced in `plate_recognizer.py`).

---

## Running the Desktop App

```bash
# Activate venv first
python app_gui.py
```

- **Entry Gate** tab posts events with `status="parked"`.
- **Exit Gate** tab posts events with `status="left"`.
- **Start Camera** → live capture, detection + recognition, overlay, send to backend.
- **Manual License Plate Entry** → bypass camera; directly post and animate gate.
- Press **q** in the OpenCV window to cancel camera.

**Outputs**
- UI overlays: plate box, recognized text
- Artifacts: `recognized_regions/…` (original plate crop, binaries, segmented chars)

---

## Backend (PHP + MongoDB)

```bash
cd backend
composer install    # installs mongodb/mongodb
# Configure db.php for your MongoDB URI and DB name (default: parking_system)
# Serve with built-in PHP server or your stack (XAMPP, Nginx, Apache)
php -S localhost:8000
```

- `api.php` — accepts events from desktop app
- `index.php` — simple dashboard: lists entries, pairs with exits, computes fees
- `ParkingService.php` — pricing rules:
  - first 10 min free
  - 50/hr up to 6 h (rounded up)
  - 80/hr beyond (rounded up)
  - cap 1000 per 24 h (also for remainder)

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
```

---

## Evaluation & Metrics

**Detector** (YOLOv5, 100 epochs, img 640):
- Learning curves: `docs/figures/yolo/results.png`
- Threshold curves: `docs/figures/yolo/F1_curve.png`, `docs/figures/yolo/P_curve.png`
- Confusion matrix: `docs/figures/yolo/confusion_matrix.png`
- Qualitative: `docs/figures/yolo/train_batch2.jpg`, `docs/figures/yolo/val_batch1_pred.jpg`
- Labels diagnostics: `docs/figures/yolo/labels.jpg`, `docs/figures/yolo/labels_correlogram.jpg`

**Headline numbers**
- Character-level accuracy: **90.08%**
- Plate-level accuracy: **84.44%**
- Typical failure modes: tiny state fonts, glare/blur, confusable Arabic letters (e.g., ج vs خ)

**Operating point**
- F1 peak near **conf ≈ 0.681**
- Precision saturates near **conf ≈ 0.928**
- Strategy: moderate detector conf; stricter classifier cutoffs (0.70/0.80)

> Put the image assets under `docs/figures/yolo/` or similar. In your thesis, reference these with `\\includegraphics{...}`.

---

## Troubleshooting

- **OpenCV error “create a window” / GUI freeze**: run the camera loop on a thread if your UI blocks; ensure a visible window exists before `cv2.imshow`.
- **No plate recognized**: check weights path; confirm the three classes exist; verify image size and conf thresholds.
- **Arabic zero disappears**: intended—leading Arabic zero is stripped in number block; tune if needed.
- **Backend 500 or CORS**: confirm PHP runs at `localhost:8000`, `db.php` connects to Mongo, and `api.php` allows your origin.
- **Duplicate inserts**: client retries can double-post—add idempotency (e.g., hash request) if needed.

---

## Roadmap

- Move camera loop to a worker thread; post results to Tk via queue.
- Try a newer YOLO variant for small text; add light rectification or TTA.
- Replace per-char heads with sequence OCR for state code (CRNN/CTC or small Transformer).
- Add lexicon/grammar checks for valid state codes.
- Backend hardening: auth, rate limits, revenue totals, live occupancy, configurable tariffs.

---

## License & Notes

- Research/educational use. Ensure local regulations for plate capture/processing are followed.
- Data privacy: avoid storing non-plate PII; keep deployment on a trusted LAN unless security is implemented.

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
