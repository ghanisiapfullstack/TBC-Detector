import io
import os
import logging
import numpy as np
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image, UnidentifiedImageError
import tensorflow as tf
from tensorflow.keras.applications.efficientnet import preprocess_input

# ---------------------------------------------------------------------------
# Konfigurasi
# ---------------------------------------------------------------------------
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("tb-detector")

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = Path(os.getenv("MODEL_PATH", BASE_DIR / "model" / "efficientnet_tb.h5"))
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", BASE_DIR / "uploads"))
ALLOWED_ORIGINS = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "*").split(",") if o.strip()]
CONF_THRESHOLD = float(os.getenv("CONF_THRESHOLD", "0.3"))
IMG_SIZE = 224
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/jpg", "image/png"}

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title="TB Detector API",
    description="API deteksi Tuberkulosis dari citra X-ray dada menggunakan EfficientNetB0.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Pemuatan model
# ---------------------------------------------------------------------------
model = None
if not MODEL_PATH.exists():
    logger.warning("Model file not found at %s. Endpoint /predict akan menolak request.", MODEL_PATH)
else:
    try:
        model = tf.keras.models.load_model(str(MODEL_PATH))
        logger.info("Model loaded from %s", MODEL_PATH)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Gagal memuat model: %s", exc)
        model = None


def preprocess_image(image_bytes: bytes) -> np.ndarray:
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    img = img.resize((IMG_SIZE, IMG_SIZE))
    arr = np.array(img, dtype=np.float32)
    # EfficientNet expects raw 0-255 input dengan preprocess_input bawaannya
    arr = preprocess_input(arr)
    return np.expand_dims(arr, axis=0)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@app.get("/")
def root():
    return {
        "service": "TB Detector API",
        "status": "ok",
        "model_loaded": model is not None,
    }


@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": model is not None}


@app.post("/predict")
async def predict(
    file: UploadFile = File(...),
    patient_name: str = Form(None),
    notes: str = Form(None),
):
    if model is None:
        raise HTTPException(status_code=503, detail="Model belum dimuat di server.")

    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=415,
            detail=f"Tipe file tidak didukung: {file.content_type}. Gunakan JPG/JPEG/PNG.",
        )

    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="File kosong.")

    try:
        img = preprocess_image(image_bytes)
    except UnidentifiedImageError:
        raise HTTPException(status_code=400, detail="File bukan gambar yang valid.")
    except Exception as exc:  # noqa: BLE001
        logger.exception("Preprocessing error: %s", exc)
        raise HTTPException(status_code=400, detail="Gagal memproses gambar.")

    try:
        pred = float(model.predict(img, verbose=0)[0][0])
    except Exception as exc:  # noqa: BLE001
        logger.exception("Inference error: %s", exc)
        raise HTTPException(status_code=500, detail="Inference gagal di server.")

    label = "Tuberculosis" if pred > CONF_THRESHOLD else "Normal"
    confidence = pred if pred > CONF_THRESHOLD else 1.0 - pred

    safe_name = os.path.basename(file.filename or "upload")
    filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{safe_name}"
    filepath = UPLOAD_DIR / filename
    try:
        with open(filepath, "wb") as f:
            f.write(image_bytes)
    except OSError as exc:
        logger.warning("Tidak dapat menyimpan upload: %s", exc)

    return {
        "label": label,
        "confidence": confidence,
        "filename": filename,
        "patient_name": patient_name,
        "notes": notes,
    }


@app.get("/uploads/{filename}")
def get_uploaded_image(filename: str):
    safe_name = os.path.basename(filename)
    file_path = UPLOAD_DIR / safe_name
    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="File tidak ditemukan.")
    return FileResponse(str(file_path))
