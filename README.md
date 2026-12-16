# Sesi 1 — Starter Code: Edge AI Deteksi Objek & Dashboard Cloud

Folder ini hanya berisi **kode aplikasi mentah** dan **script/folder model AI** (tanpa `Dockerfile`, `docker-compose.yml`, konfigurasi Nginx, maupun `.env`).

## Struktur Folder

```text
sesi-1-object-detection/
├── edge-ai/                  # Aplikasi Edge AI (dijalankan di NVIDIA Jetson)
│   ├── app.py                # Flask API Deteksi Objek (ONNX Runtime / OpenCV)
│   ├── detector.py           # Engine inferensi ONNX (YOLOv8n / COCO 80 kelas)
│   ├── requirements.txt      # Dependensi Python (termasuk gunicorn)
│   └── models/
│       └── download_model.py # Unduh model ONNX bila belum ada
└── dashboard/                # Aplikasi Dashboard Web (dijalankan di Azure VPS)
    ├── app.py                # Flask Web UI
    ├── templates/
    │   └── index.html        # Antarmuka responsif (upload foto & statistik)
    └── requirements.txt      # Dependensi Python (termasuk gunicorn)
```

## Ringkasan Teknis (Baca Kode untuk Detail Lengkap)

1. **Edge AI (`edge-ai/app.py`)**
   - WSGI Entrypoint: `app:app`
   - Port default: `5000` (variabel lingkungan: `PORT`)
   - Variabel lingkungan penting:
     - `EDGE_TOKEN` — token otorisasi internal yang wajib cocok dengan header `X-Edge-Token`
     - `DATA_DIR` — direktori penyimpanan riwayat statistik persisten (`stats.json`), default `./data`
     - `MODEL_PATH` — path file model ONNX, default `./models/yolov8n.onnx`
     - `MAX_UPLOAD_MB` — batas ukuran upload aplikasi dalam MB, default `10`
   - Endpoint:
     - `GET /health` — *healthcheck* (terbuka untuk pengecekan status container)
     - `POST /api/detect` — menerima *multipart form-data* field `image`, wajib menyertakan header `X-Edge-Token`
     - `GET /api/stats` — mengembalikan riwayat & ringkasan statistik deteksi, wajib menyertakan header `X-Edge-Token`

2. **Dashboard (`dashboard/app.py`)**
   - WSGI Entrypoint: `app:app`
   - Port default: `8000` (variabel lingkungan: `PORT`)
   - Endpoint:
     - `GET /` — halaman utama upload & tampilan hasil deteksi (memanggil `/api/detect` dan `/api/stats` pada origin yang sama, sehingga Nginx di Azure dapat meneruskan `/api/*` ke Jetson sambil menyisipkan header `X-Edge-Token`)
     - `GET /health` — *healthcheck* container dashboard
