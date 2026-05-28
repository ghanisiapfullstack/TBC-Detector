"""Training EfficientNetB0 untuk klasifikasi TB pada X-ray dada.

Usage:
    python train.py

Output: ../Backend/model/efficientnet_tb.h5

Catatan: EfficientNet menggunakan `preprocess_input` bawaan, bukan rescale 1/255.
Inference di Backend/main.py harus konsisten.
"""
import os
import numpy as np
import tensorflow as tf
from pathlib import Path
from sklearn.utils import class_weight
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.applications import EfficientNetB0
from tensorflow.keras.applications.efficientnet import preprocess_input
from tensorflow.keras.layers import Dense, GlobalAveragePooling2D, Dropout
from tensorflow.keras.models import Model
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import ModelCheckpoint

# ---------------------------------------------------------------------------
# Konfigurasi
# ---------------------------------------------------------------------------
SCRIPT_DIR = Path(__file__).resolve().parent
DATASET_DIR = SCRIPT_DIR / "dataset"
OUTPUT_DIR = SCRIPT_DIR.parent / "Backend" / "model"
MODEL_NAME = "efficientnet_tb.h5"

IMG_SIZE = 224
BATCH_SIZE = 16
EPOCHS = int(os.getenv("EPOCHS", "5"))

# ---------------------------------------------------------------------------
# Validasi struktur dataset
# ---------------------------------------------------------------------------
print("Memeriksa struktur dataset...")
if not DATASET_DIR.exists():
    raise SystemExit(
        f"Folder dataset tidak ditemukan: {DATASET_DIR}\n"
        "Buat struktur:\n  dataset/normal/\n  dataset/tuberculosis/"
    )

subdirs = sorted([d.name for d in DATASET_DIR.iterdir() if d.is_dir()])
print(f"Subfolder ditemukan: {subdirs}")
if len(subdirs) != 2:
    raise SystemExit("Dataset harus memiliki tepat 2 subfolder (normal & tuberculosis).")

# ---------------------------------------------------------------------------
# Generators - PENTING: EfficientNet pakai preprocess_input bawaan, BUKAN rescale 1/255
# ---------------------------------------------------------------------------
datagen = ImageDataGenerator(
    preprocessing_function=preprocess_input,
    validation_split=0.2,
    rotation_range=15,
    width_shift_range=0.1,
    height_shift_range=0.1,
    shear_range=0.1,
    zoom_range=0.1,
    horizontal_flip=True,
    fill_mode="nearest",
)

train_gen = datagen.flow_from_directory(
    DATASET_DIR,
    target_size=(IMG_SIZE, IMG_SIZE),
    batch_size=BATCH_SIZE,
    class_mode="binary",
    subset="training",
    color_mode="rgb",
    shuffle=True,
)

val_gen = datagen.flow_from_directory(
    DATASET_DIR,
    target_size=(IMG_SIZE, IMG_SIZE),
    batch_size=BATCH_SIZE,
    class_mode="binary",
    subset="validation",
    color_mode="rgb",
    shuffle=False,
)

print(f"Training samples  : {train_gen.samples}")
print(f"Validation samples: {val_gen.samples}")
print(f"Class indices     : {train_gen.class_indices}")

# Class weight untuk dataset tidak seimbang
y_train = train_gen.classes
weights = class_weight.compute_class_weight(
    class_weight="balanced",
    classes=np.unique(y_train),
    y=y_train,
)
class_weights = {i: float(w) for i, w in enumerate(weights)}
print(f"Class weights     : {class_weights}")

# ---------------------------------------------------------------------------
# Model
# ---------------------------------------------------------------------------
print("Membangun EfficientNetB0 (transfer learning, base frozen)...")
base_model = EfficientNetB0(
    weights="imagenet",
    include_top=False,
    input_shape=(IMG_SIZE, IMG_SIZE, 3),
)
base_model.trainable = False

x = base_model.output
x = GlobalAveragePooling2D()(x)
x = Dropout(0.3)(x)
output = Dense(1, activation="sigmoid")(x)
model = Model(inputs=base_model.input, outputs=output)

model.compile(
    optimizer=Adam(learning_rate=1e-3),
    loss="binary_crossentropy",
    metrics=["accuracy"],
)
model.summary()

# ---------------------------------------------------------------------------
# Training (simpan checkpoint terbaik berdasarkan val_loss)
# ---------------------------------------------------------------------------
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
output_path = OUTPUT_DIR / MODEL_NAME

checkpoint = ModelCheckpoint(
    filepath=str(output_path),
    monitor="val_loss",
    save_best_only=True,
    verbose=1,
)

print(f"\nMulai training: {EPOCHS} epoch...")
history = model.fit(
    train_gen,
    epochs=EPOCHS,
    validation_data=val_gen,
    class_weight=class_weights,
    callbacks=[checkpoint],
    verbose=1,
)

# Salinan lokal di folder Training
local_dir = SCRIPT_DIR / "model"
local_dir.mkdir(parents=True, exist_ok=True)
local_path = local_dir / MODEL_NAME
model.save(str(local_path))
print(f"\nModel terbaik tersimpan ke: {output_path}")
print(f"Salinan terakhir          : {local_path}")

print("\n=== Ringkasan ===")
print(f"Final train accuracy : {history.history['accuracy'][-1]:.4f}")
print(f"Final val   accuracy : {history.history['val_accuracy'][-1]:.4f}")
print(f"Final train loss     : {history.history['loss'][-1]:.4f}")
print(f"Final val   loss     : {history.history['val_loss'][-1]:.4f}")
print(f"Best  val   loss     : {min(history.history['val_loss']):.4f}")
print(f"Best  val   accuracy : {max(history.history['val_accuracy']):.4f}")
