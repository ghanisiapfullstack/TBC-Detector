import os
from PIL import Image
import numpy as np
import io
import tensorflow as tf
from tensorflow.keras.applications.efficientnet import preprocess_input

IMG_SIZE = 224
script_dir = os.path.dirname(os.path.abspath(__file__))

# Cari model di lokasi umum: folder testing, folder Backend, atau env var.
_default_candidates = [
    os.path.join(script_dir, "efficientnet_tb.h5"),
    os.path.normpath(os.path.join(script_dir, "..", "..", "Backend", "model", "efficientnet_tb.h5")),
    os.path.normpath(os.path.join(script_dir, "..", "..", "Training", "model", "efficientnet_tb.h5")),
]
MODEL_PATH = os.environ.get("MODEL_PATH") or next(
    (p for p in _default_candidates if os.path.exists(p)), _default_candidates[0]
)

if not os.path.exists(MODEL_PATH):
    raise FileNotFoundError(
        f"Model tidak ditemukan. Set env MODEL_PATH atau letakkan efficientnet_tb.h5 di salah satu lokasi:\n  - "
        + "\n  - ".join(_default_candidates)
    )

print(f"Loading model from: {MODEL_PATH}")
model = tf.keras.models.load_model(MODEL_PATH)

DATASET_DIR = os.path.join(script_dir, "dataset_test")
normal_dir = os.path.join(DATASET_DIR, "normal")
tuberculosis_dir = os.path.join(DATASET_DIR, "tuberculosis")

def preprocess_image(image_bytes):
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    img = img.resize((IMG_SIZE, IMG_SIZE))
    arr = np.array(img, dtype=np.float32)
    # EfficientNet expects raw 0-255 input dengan preprocess_input bawaannya
    arr = preprocess_input(arr)
    return np.expand_dims(arr, axis=0)

def predict_image(image_bytes):
    img = preprocess_image(image_bytes)
    pred = float(model.predict(img, verbose=0)[0][0])
    label = "Tuberculosis" if pred > 0.3 else "Normal"
    confidence = pred if pred > 0.3 else 1 - pred
    return label, confidence

def evaluate_model():
    TP = 0
    TN = 0
    FP = 0
    FN = 0
    total_images = 0

    print("--- Starting Evaluation ---")
    if os.path.exists(normal_dir):
        for filename in os.listdir(normal_dir):
            file_path = os.path.join(normal_dir, filename)
            if os.path.isfile(file_path):
                with open(file_path, "rb") as f:
                    image_bytes = f.read()
                    label, conf = predict_image(image_bytes)
                    total_images += 1
                    
                    if label == "Normal":
                        TN += 1 
                    else:
                        FP += 1 
                        print(f"[False Positive] {filename} predicted as TB")
    if os.path.exists(tuberculosis_dir):
        for filename in os.listdir(tuberculosis_dir):
            file_path = os.path.join(tuberculosis_dir, filename)
            if os.path.isfile(file_path):
                with open(file_path, "rb") as f:
                    image_bytes = f.read()
                    label, conf = predict_image(image_bytes)
                    total_images += 1
                    
                    if label == "Tuberculosis":
                        TP += 1  
                    else:
                        FN += 1 
                        print(f"[False Negative] {filename} predicted as Normal")

    # 1. Accuracy
    accuracy = (TP + TN) / total_images if total_images > 0 else 0

    # 2. Precision 
    precision = TP / (TP + FP) if (TP + FP) > 0 else 0

    # 3. Recall / Sensitivity 
    recall = TP / (TP + FN) if (TP + FN) > 0 else 0

    # 4. F1-Score 
    f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
    
    # Optional: Specificity 
    specificity = TN / (TN + FP) if (TN + FP) > 0 else 0

    print("\n" + "="*30)
    print(f"CONFUSION MATRIX:")
    print(f"TP: {TP} | FN: {FN}")
    print(f"FP: {FP} | TN: {TN}")
    print("="*30)
    print(f"Model Accuracy  : {accuracy * 100:.2f}%")
    print(f"Model Precision : {precision * 100:.2f}%")
    print(f"Model Recall    : {recall * 100:.2f}%")
    print(f"Model F1-Score  : {f1_score * 100:.2f}%")
    print(f"Specificity     : {specificity * 100:.2f}%")
    print("="*30)


evaluate_model()