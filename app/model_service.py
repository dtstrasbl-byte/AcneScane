"""Service layer: load model EfficientNetB0 dan jalankan prediksi."""

from __future__ import annotations

import json
import os
import threading
from io import BytesIO
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

ROOT = Path(__file__).resolve().parent.parent
MODEL_DIR = ROOT / "models"
MODEL_PATH = MODEL_DIR / "acnescan.keras"

MAX_UPLOAD_BYTES = 8 * 1024 * 1024
ALLOWED_MIME = {"image/jpeg", "image/png", "image/webp", "image/bmp"}
ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


class ModelNotReadyError(RuntimeError):
    """Dipakai saat model belum dilatih / file .keras tidak ada."""


class AcneModel:
    def __init__(self) -> None:
        if not MODEL_PATH.is_file():
            raise ModelNotReadyError(
                f"Model belum tersedia di {MODEL_PATH}. Jalankan: python training/train.py --epochs 20"
            )

        import tensorflow as tf  # diimpor malas supaya app tetap bisa start tanpa TF

        self.tf = tf
        self.model = tf.keras.models.load_model(MODEL_PATH, compile=False)
        self.img_size = int(self.model.input_shape[1])
        self.labels: list[str] = self._read_labels()
        self.metrics: dict[str, Any] = self._read_json("metrics.json", {})
        self.config: dict[str, Any] = self._read_json("config.json", {})
        self._lock = threading.Lock()

    def _read_json(self, name: str, default: Any) -> Any:
        path = MODEL_DIR / name
        if not path.is_file():
            return default
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return default

    def _read_labels(self) -> list[str]:
        labels = self._read_json("labels.json", None)
        if isinstance(labels, list) and labels:
            return [str(x) for x in labels]
        # fallback: ambil dari output layer
        n = int(self.model.output_shape[-1])
        return [f"class_{i}" for i in range(n)]

    def is_ready(self) -> bool:
        return MODEL_PATH.is_file()

    def _preprocess(self, data: bytes) -> np.ndarray:
        """Samakan dengan training: RGB, resize 150x150, float32 0-255 tanpa normalisasi."""
        try:
            img = Image.open(BytesIO(data))
            img = ImageOps.exif_transpose(img)
            img = img.convert("RGB")
        except (UnidentifiedImageError, OSError) as exc:
            raise ValueError("File yang diunggah bukan gambar yang valid.") from exc

        img = img.resize((self.img_size, self.img_size))
        arr = np.asarray(img, dtype=np.float32)
        if arr.ndim != 3 or arr.shape[2] != 3:
            raise ValueError("Gambar harus memiliki 3 channel (RGB).")
        return np.expand_dims(arr, axis=0)

    def predict(self, data: bytes) -> dict[str, Any]:
        batch = self._preprocess(data)
        with self._lock:
            probs = self.model.predict(batch, verbose=0)[0]
        probs = np.asarray(probs, dtype=float)

        scores = [
            {
                "label": label,
                "id": label.lower(),
                "probability": round(float(p), 6),
                "percent": round(float(p) * 100, 2),
            }
            for label, p in zip(self.labels, probs)
        ]
        scores.sort(key=lambda s: s["probability"], reverse=True)
        top = scores[0]
        runner_up = scores[1] if len(scores) > 1 else None
        return {
            "label": top["label"],
            "confidence": top["probability"],
            "percent": top["percent"],
            "margin": round(top["probability"] - runner_up["probability"], 6) if runner_up else None,
            "scores": scores,
            "img_size": self.img_size,
        }

    def info(self) -> dict[str, Any]:
        return {
            "ready": self.is_ready(),
            "model_name": "AcneScan EfficientNetB0",
            "base_model": self.config.get("base_model", "EfficientNetB0"),
            "labels": self.labels,
            "img_size": self.img_size,
            "metrics": self.metrics,
            "model_path": str(MODEL_PATH),
        }


_service: AcneModel | None = None
_service_lock = threading.Lock()
_service_error: str | None = None


def get_service() -> AcneModel | None:
    """Load model sekali (lazy) lalu pakai singleton."""
    global _service, _service_error
    if _service is not None:
        return _service
    with _service_lock:
        if _service is None:
            try:
                _service = AcneModel()
                _service_error = None
            except Exception as exc:  # model belum dilatih / gagal load
                _service_error = str(exc)
    return _service


def service_error() -> str | None:
    get_service()
    return _service_error
