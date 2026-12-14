"""AcneScan - FastAPI application.

Menjalankan:
    python -m uvicorn app.main:app --reload
"""

from __future__ import annotations

import time
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.requests import Request

from app.acne_types import ACNE_TYPES, DISCLAIMER, get_acne_type
from app.model_service import (
    ALLOWED_EXT,
    ALLOWED_MIME,
    MAX_UPLOAD_BYTES,
    get_service,
    service_error,
)

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

app = FastAPI(
    title="AcneScan",
    description="Website deteksi jenis acne berbasis CNN EfficientNetB0 (transfer learning).",
    version="1.0.0",
)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


@app.on_event("startup")
def warm_up() -> None:
    svc = get_service()
    if svc is None:
        print(f"[Peringatan] Model belum siap: {service_error()}")
    else:
        print(f"[Siap] Model termuat. Label: {svc.labels}")


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "acne_types": ACNE_TYPES,
            "disclaimer": DISCLAIMER,
        },
    )


@app.get("/api/health")
def health():
    svc = get_service()
    return {
        "status": "ok" if svc else "model_not_ready",
        "model_ready": svc is not None,
        "detail": None if svc else service_error(),
    }


@app.get("/api/model")
def model_info():
    svc = get_service()
    if svc is None:
        raise HTTPException(
            status_code=503,
            detail=f"Model belum siap: {service_error()}. Jalankan python training/train.py --epochs 20",
        )
    return svc.info()


@app.get("/api/acne-types")
def acne_types():
    return {"types": [{"label": k, **v} for k, v in ACNE_TYPES.items()], "disclaimer": DISCLAIMER}


@app.post("/api/predict")
async def predict(file: UploadFile = File(...)):
    svc = get_service()
    if svc is None:
        raise HTTPException(
            status_code=503,
            detail=f"Model belum siap: {service_error()}. Jalankan python training/train.py --epochs 20",
        )

    ext = Path(file.filename or "").suffix.lower()
    if file.content_type not in ALLOWED_MIME and ext not in ALLOWED_EXT:
        raise HTTPException(
            status_code=415,
            detail="Format tidak didukung. Gunakan JPG, PNG, WEBP, atau BMP.",
        )

    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="File kosong.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Ukuran file maksimal {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.",
        )

    started = time.perf_counter()
    try:
        result = svc.predict(data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    result["info"] = get_acne_type(result["label"])
    result["filename"] = file.filename
    result["inference_ms"] = round((time.perf_counter() - started) * 1000, 1)
    result["disclaimer"] = DISCLAIMER
    return result
