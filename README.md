# AcneScan - Website Deteksi Jenis Acne

Website klasifikasi jenis acne dari foto wajah menggunakan **EfficientNetB0 (transfer learning)**
berbasis TensorFlow/Keras, dengan backend **FastAPI** dan frontend HTML/CSS/JS murni
(tanpa framework dan tanpa CDN).

Model dilatih pada dataset `Acne Dataset/` dengan 5 kelas:

| Kelas | Nama Ilmiah | Tingkat |
|---|---|---|
| Blackheads | Comedo Hitam (Open Comedones) | Ringan |
| Cyst | Nodul / Kista (Acne Nodularis) | Berat |
| Papules | Papula (Papule) | Sedang |
| Pustules | Pustula (Pustule) | Sedang |
| Whiteheads | Komedo Putih (Closed Comedones) | Ringan |

## Fitur

- Upload / drag-and-drop foto (JPG, PNG, WEBP, BMP, maks 8 MB) dengan pratinjau
- Deteksi jenis acne + **confidence ring** dan bar chart probabilitas semua kelas
- Penjelasan tiap jenis acne: ciri, penyebab, dan saran perawatan
- **Riwayat scan** tersimpan di `localStorage` (tidak ada data yang dikirim ke server)
- Halaman performa model: accuracy, macro F1, loss, dan confusion matrix
- Modal referensi untuk detail tiap jenis acne

## Struktur Proyek

```
.
├── app/
│   ├── main.py             # FastAPI: /, /api/predict, /api/model, /api/acne-types, /api/health
│   ├── model_service.py    # load model + preprocessing + prediksi
│   ├── acne_types.py       # data jenis acne & saran perawatan
│   ├── templates/index.html
│   └── static/{css,js}
├── training/train.py       # script training + evaluasi + simpan artefak model
├── models/                 # hasil training (di-gitignore)
│   ├── acnescan.keras
│   ├── labels.json
│   ├── config.json
│   └── metrics.json
├── requirements.txt
└── acneScan_Prediction.ipynb   # notebook acuan
```

## Cara Jalankan

### 1. Install dependency

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

### 2. Latih model (sekali saja, ~30 menit di CPU)

```bash
python training/train.py --epochs 20
```

Perintah ini menyimpan checkpoint terbaik (berdasarkan `val_accuracy`) ke `models/acnescan.keras`
setiap epoch, jadi website sudah bisa dipakai walau training belum sepenuhnya selesai.
Evaluasi akhir (test set) ditulis ke `models/metrics.json`.

Opsi lain:

```bash
python training/train.py --epochs 30 --batch-size 16   # batch kecil untuk RAM terbatas
python training/train.py --eval-only                  # evaluasi ulang checkpoint yang ada
```

### 3. Jalankan website

```bash
python -m uvicorn app.main:app --reload
```

Buka <http://127.0.0.1:8000>.

## Catatan Teknis

- **Preprocessing** harus konsisten dengan training: ubah ke RGB, resize 150x150,
  konversi ke `float32` rentang 0-255, **tanpa** `/255` dan **tanpa**
  `efficientnet.preprocess_input`. Lihat `app/model_service.py`.
- Bobot augmentasi hanya aktif saat training (model dilatih dengan dropout & augmentasi),
  sehingga inferensi berjalan deterministik.
- `Acne Dataset/test/google/` berisi screenshot pribadi, bukan bagian dataset.
  Script training mengabaikan folder di luar 5 kelas di atas lewat argumen `class_names`.
- Website ini hanya alat bantu edukatif, bukan alat diagnosis medis.
