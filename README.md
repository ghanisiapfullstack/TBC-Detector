# TB Detector — Sistem Deteksi Tuberkulosis dari X-ray Dada

Aplikasi web full-stack untuk deteksi Tuberkulosis (TB) pada citra X-ray dada
menggunakan model deep learning EfficientNetB0 (transfer learning).

- **Backend**: FastAPI + TensorFlow (Python)
- **Frontend**: React 18 + Tailwind CSS 3
- **Model**: EfficientNetB0 (klasifikasi biner: Normal vs Tuberculosis)
- **Akurasi validasi**: ~98% (best) pada 5 epoch

---

## Daftar Isi

- [Struktur Proyek](#struktur-proyek)
- [Arsitektur](#arsitektur)
- [Prasyarat](#prasyarat)
- [Quick Start](#quick-start)
- [Docker](#docker)
- [Backend](#backend)
- [Frontend](#frontend)
- [Training Model](#training-model)
- [Evaluasi Model](#evaluasi-model)
- [Sample Demo](#sample-demo)
- [API Reference](#api-reference)
- [Konfigurasi Environment](#konfigurasi-environment)
- [Troubleshooting](#troubleshooting)
- [Catatan Penting](#catatan-penting)

---

## Struktur Proyek

```
TBC-Detector/
├── Backend/                   # FastAPI inference server
│   ├── main.py                # Endpoint /predict, /uploads, /health
│   ├── model/
│   │   └── efficientnet_tb.h5 # Model terlatih (~16 MB)
│   ├── requirements.txt
│   ├── .env.example
│   └── uploads/               # (auto-created) hasil upload
│
├── Frontend/                  # React SPA (CRA)
│   ├── public/
│   │   └── index.html
│   ├── src/
│   │   ├── App.js
│   │   ├── Header.js
│   │   ├── AnalysisPage.js    # Form upload + tampil hasil
│   │   ├── index.js
│   │   └── index.css
│   ├── tailwind.config.js
│   ├── postcss.config.js
│   ├── package.json
│   └── .env.example
│
├── Training/                  # Skrip training model
│   ├── train.py
│   ├── requirements.txt
│   ├── model/                 # Salinan model hasil training
│   └── dataset/
│       ├── normal/            # X-ray normal
│       └── tuberculosis/      # X-ray dengan TB
│
└── Dataset/
    └── Testing Dataset/
        ├── testing.py         # Hitung accuracy/precision/recall/F1
        └── dataset_test/
            ├── normal/
            └── tuberculosis/

Sample Demo/                   # Sample X-ray untuk uji cepat
├── Normal-93.png
├── Normal-941.png
├── Tuberculosis-560.png
└── Tuberculosis-684.png

docker-compose.yml             # Orchestrasi backend + frontend
```

---

## Arsitektur

```
 ┌────────────────┐    HTTP multipart      ┌──────────────────────┐
 │  React SPA     │ ─────────────────────► │  FastAPI /predict    │
 │ (AnalysisPage) │   file + patient_name  │                      │
 │                │ ◄───────────────────── │  EfficientNetB0 .h5  │
 └────────────────┘   {label, confidence}  └──────────────────────┘
       Browser               JSON                  Uvicorn
```

Alur prediksi:
1. User memilih atau drag X-ray (JPG/PNG) di SPA.
2. SPA POST `multipart/form-data` ke `POST /predict`.
3. Backend: validasi MIME, resize 224×224, jalankan
   `efficientnet.preprocess_input`, lalu `model.predict`.
4. Threshold default `0.3`: label `Tuberculosis` jika `pred > 0.3`, else `Normal`.
5. File asli disimpan di `uploads/` dengan prefix timestamp; bisa diakses ulang
   via `GET /uploads/{filename}`.

---

## Prasyarat

| Komponen | Versi yang diuji      |
|----------|-----------------------|
| Python   | 3.11                  |
| Node.js  | 18+ (diuji 24)        |
| npm      | 9+                    |
| OS       | Windows / Linux / macOS |

---

## Quick Start

### 1. Backend
```powershell
cd Backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env       # opsional
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```
Server: `http://localhost:8000` &middot; Swagger: `/docs`

### 2. Frontend
```powershell
cd Frontend
npm install
copy .env.example .env       # set REACT_APP_API_URL=http://localhost:8000
npm start
```
SPA: `http://localhost:3000`

---

## Docker

Cara tercepat menjalankan keduanya tanpa setup Python/Node.

### Prasyarat
- Docker Desktop (Windows/macOS) atau Docker Engine + Compose plugin (Linux)
- Model `Backend/model/efficientnet_tb.h5` tersedia (hasil training atau download)

### Jalankan
```bash
docker compose up --build
```

- Backend: `http://localhost:8000`
- Frontend: `http://localhost:3000`
- Swagger: `http://localhost:8000/docs`

Stop:
```bash
docker compose down
```

Hapus volume upload juga:
```bash
docker compose down -v
```

### Override API URL frontend (mis. untuk produksi)
```bash
docker compose build --build-arg REACT_APP_API_URL=https://api.example.com frontend
```

### Build manual (tanpa compose)
```bash
# Backend
docker build -t tb-detector-backend ./Backend
docker run -p 8000:8000 -v tb-uploads:/app/uploads tb-detector-backend

# Frontend
docker build -t tb-detector-frontend \
  --build-arg REACT_APP_API_URL=http://localhost:8000 ./Frontend
docker run -p 3000:80 tb-detector-frontend
```

### Catatan image
- **Backend**: `python:3.11-slim` + tensorflow-cpu + non-root user, healthcheck `/health`
- **Frontend**: multi-stage build (`node:20-alpine` → `nginx:1.27-alpine`),
  SPA fallback, gzip, cache static aggressive, security headers

---

## Backend

### Menjalankan
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### Path resolution
`main.py` menggunakan path relatif terhadap file (bukan CWD), jadi server bisa
dijalankan dari folder manapun selama `model/efficientnet_tb.h5` ada di
sebelahnya, atau diset via env `MODEL_PATH`.

### Validasi & error handling
- `415` jika `Content-Type` bukan `image/jpeg|jpg|png`
- `400` untuk file kosong atau bukan gambar valid (`UnidentifiedImageError`)
- `500` untuk inference error
- `503` jika model belum ter-load
- Path traversal pada `/uploads/{filename}` dicegah dengan `os.path.basename`

### Preprocessing
EfficientNet **tidak** menerima rescale `1/255`; gunakan
`tensorflow.keras.applications.efficientnet.preprocess_input` (sudah
terintegrasi di `main.py` dan `train.py`). Salah preprocessing =
prediksi sama untuk semua gambar (~0.5).

### Produksi
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 2
```
Atur `ALLOWED_ORIGINS` ke domain frontend (jangan biarkan `*` di produksi).

---

## Frontend

### Stack
- React 18 (CRA / `react-scripts`)
- Tailwind CSS 3 (PostCSS pipeline) dengan tema brand biru medis
- Inter font dari Google Fonts
- Tidak ada router — single-page form sederhana

### Script npm
| Perintah        | Aksi                          |
|-----------------|-------------------------------|
| `npm start`     | Dev server di port 3000       |
| `npm run build` | Bundle produksi ke `build/`   |
| `npm test`      | Jest (CRA default)            |

### Konfigurasi API URL
URL backend dibaca dari `process.env.REACT_APP_API_URL` (lihat
`AnalysisPage.js`). Default fallback: `http://localhost:8000`.

```env
# .env
REACT_APP_API_URL=https://api.example.com
```

> CRA mem-bake env var saat **build time**. Setiap perubahan `.env`
> memerlukan restart `npm start` atau rebuild.

### UI Features
- Drag & drop upload dengan preview gambar inline
- Form opsional untuk nama pasien dan catatan klinis
- Indikator hasil dengan dot + confidence bar
- Rekomendasi tindak lanjut sesuai hasil
- Reset form satu klik

### Deploy ke Vercel/Netlify
1. Set env `REACT_APP_API_URL` di dashboard hosting
2. Build command: `npm run build`, output: `build/`
3. Pastikan `ALLOWED_ORIGINS` di backend memuat domain SPA

---

## Training Model

### Persiapan dataset
```
Training/dataset/
├── normal/         # X-ray normal
└── tuberculosis/   # X-ray dengan TB
```

Dataset rujukan: kumpulan X-ray dada dengan label biner (mis. dataset
tuberkulosis dari Kaggle/NIH). Dataset yang digunakan dalam pengujian:
3502 normal + 701 tuberculosis.

### Setup
```powershell
cd Training
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python train.py
```

> Bisa juga pakai venv `Backend` (sama-sama tensorflow-cpu 2.17). Hemat
> ruang ~3 GB.

### Hyperparameter (di `train.py`)
| Parameter        | Nilai default                    |
|------------------|----------------------------------|
| `IMG_SIZE`       | 224                              |
| `BATCH_SIZE`     | 16                               |
| `EPOCHS`         | 5 (override via env `EPOCHS`)    |
| Optimizer        | Adam (lr=1e-3)                   |
| Loss             | binary_crossentropy              |
| Augmentasi       | rotation 15°, shift 0.1, zoom 0.1, h-flip |
| Validation split | 0.2                              |
| Base model       | EfficientNetB0 (ImageNet, frozen)|
| Class weight     | balanced (sklearn)               |
| Callback         | ModelCheckpoint (best val_loss)  |

### Hasil training pengujian
| Metrik              | Nilai     |
|---------------------|-----------|
| Train accuracy      | 0.9700    |
| Validation accuracy | 0.9762    |
| Best val accuracy   | 0.9845    |
| Best val loss       | 0.0735    |

Output:
- `Backend/model/efficientnet_tb.h5` (model terbaik via checkpoint)
- `Training/model/efficientnet_tb.h5` (salinan epoch terakhir)

---

## Evaluasi Model

```
Dataset/Testing Dataset/
├── testing.py
└── dataset_test/
    ├── normal/
    └── tuberculosis/
```

Jalankan:
```powershell
cd "Dataset\Testing Dataset"
python testing.py
```

Skrip otomatis mencari model di urutan berikut:
1. `MODEL_PATH` (env var)
2. `<folder ini>/efficientnet_tb.h5`
3. `Backend/model/efficientnet_tb.h5`
4. `Training/model/efficientnet_tb.h5`

Output: confusion matrix, accuracy, precision, recall, F1, specificity.

---

## Sample Demo

Folder `Sample Demo/` berisi 4 X-ray siap pakai untuk uji cepat:

| File                      | Ground truth |
|---------------------------|--------------|
| `Normal-93.png`           | Normal       |
| `Normal-941.png`          | Normal       |
| `Tuberculosis-560.png`    | Tuberculosis |
| `Tuberculosis-684.png`    | Tuberculosis |

Cara pakai: drag salah satu file ke area upload SPA, atau via curl:

```bash
curl -X POST http://localhost:8000/predict \
  -F "file=@Sample Demo/Tuberculosis-560.png"
```

---

## API Reference

### `GET /`
Info layanan.
```json
{ "service": "TB Detector API", "status": "ok", "model_loaded": true }
```

### `GET /health`
Health-check ringan untuk load balancer.
```json
{ "status": "ok", "model_loaded": true }
```

### `POST /predict`
Form-data:

| Field          | Tipe              | Wajib | Keterangan                       |
|----------------|-------------------|-------|----------------------------------|
| `file`         | image/jpeg \| png | ya    | X-ray dada                       |
| `patient_name` | string            | tidak | Diteruskan kembali di response   |
| `notes`        | string            | tidak | Catatan klinis bebas             |

Response 200:
```json
{
  "label": "Tuberculosis",
  "confidence": 0.9234,
  "filename": "20260528131500_xray.jpg",
  "patient_name": "Budi",
  "notes": null
}
```

Error responses:
| Status | Kondisi                                    |
|--------|--------------------------------------------|
| 400    | File kosong / bukan gambar valid           |
| 415    | Content-Type bukan jpeg/jpg/png            |
| 500    | Inference error internal                   |
| 503    | Model belum ter-load                       |

### `GET /uploads/{filename}`
Mengambil kembali file yang barusan diupload.

### Contoh `curl`
```bash
curl -X POST http://localhost:8000/predict \
  -F "file=@xray.jpg" \
  -F "patient_name=Budi" \
  -F "notes=Batuk 3 minggu"
```

---

## Konfigurasi Environment

### Backend (`Backend/.env`)
| Variabel          | Default                          | Keterangan                                |
|-------------------|----------------------------------|-------------------------------------------|
| `MODEL_PATH`      | `model/efficientnet_tb.h5`       | Path absolut/relatif ke `.h5`             |
| `UPLOAD_DIR`      | `uploads`                        | Direktori penyimpanan upload              |
| `ALLOWED_ORIGINS` | `*`                              | CORS origins, dipisah koma                |
| `CONF_THRESHOLD`  | `0.3`                            | Threshold sigmoid → label `Tuberculosis`  |

### Frontend (`Frontend/.env`)
| Variabel              | Default                  | Keterangan        |
|-----------------------|--------------------------|-------------------|
| `REACT_APP_API_URL`   | `http://localhost:8000`  | URL backend API   |

### Training (`Training`)
| Variabel | Default | Keterangan                       |
|----------|---------|----------------------------------|
| `EPOCHS` | `5`     | Jumlah epoch (override saat run) |

---

## Troubleshooting

**Backend log `Model file not found`**
Pastikan `Backend/model/efficientnet_tb.h5` ada, atau set `MODEL_PATH` ke
lokasi yang benar.

**Frontend: CORS error**
Tambahkan domain SPA ke `ALLOWED_ORIGINS` (mis.
`ALLOWED_ORIGINS=http://localhost:3000`) lalu restart server.

**`npm start` masih pakai URL lama**
CRA mem-bake `REACT_APP_*` saat startup. Stop dan jalankan ulang
`npm start` setelah mengubah `.env`.

**Hasil prediksi selalu sekitar 0.5 untuk semua gambar**
Preprocessing tidak konsisten antara training dan inference. Pastikan
keduanya menggunakan
`tensorflow.keras.applications.efficientnet.preprocess_input` (bukan
rescale `1/255`). Ini sudah benar di `main.py`, `train.py`, dan
`testing.py`.

**TensorFlow lambat saat load pertama**
Wajar — TF mem-warm cache JIT/oneDNN. Untuk produksi, model di-load saat
startup (sudah dilakukan) dan tahan worker tetap hidup
(`uvicorn --workers N`).

**Out-of-memory saat training**
Turunkan `BATCH_SIZE` (8 atau 4) di `train.py`, atau jalankan di GPU
dengan paket `tensorflow` (bukan `tensorflow-cpu`).

**Folder lama (`Project_AI_Backend` / `Project_AI_FrontEnd`) muncul kembali**
Folder tersebut sudah di-rename menjadi `Backend` dan `Frontend`. Jika
masih muncul, kemungkinan terminal lain CWD-nya ada di folder lama;
pindah ke `TBC-Detector/` lalu hapus.

---

## Catatan Penting

> **Disclaimer medis**: Aplikasi ini adalah _proof of concept_ pendidikan,
> **bukan alat diagnostik medis**. Hasil prediksi tidak menggantikan
> evaluasi radiolog/dokter. Untuk diagnosis pasti diperlukan tes sputum,
> kultur, atau pemeriksaan klinis lain.

- Model dilatih hanya untuk klasifikasi biner Normal vs TB; kondisi paru
  lain (pneumonia, COVID, kanker) **tidak** dibedakan.
- Threshold `0.3` di-tune untuk sensitivitas tinggi (mengurangi false
  negatives) dengan trade-off lebih banyak false positives. Sesuaikan via
  `CONF_THRESHOLD`.
- Folder `uploads/` menyimpan citra medis pasien. Perlakukan sebagai data
  sensitif: tambahkan retention policy dan enkripsi untuk produksi.
- Dataset training tidak seimbang (~5:1 normal vs TB) — `class_weight`
  balanced otomatis diterapkan di `train.py`.
