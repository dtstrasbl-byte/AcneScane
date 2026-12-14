"""Smoke test endpoint AcneScan: satu gambar per kelas + kasus error."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import requests

BASE = "http://127.0.0.1:8000"
TEST_DIR = Path("Acne Dataset/test")
CLASSES = ["Blackheads", "Cyst", "Papules", "Pustules", "Whiteheads"]


def check_health() -> bool:
    r = requests.get(f"{BASE}/api/health", timeout=30)
    data = r.json()
    print(f"health   : {data['status']} (model_ready={data['model_ready']})")
    return data["model_ready"]


def check_model() -> None:
    r = requests.get(f"{BASE}/api/model", timeout=30)
    d = r.json()
    m = d.get("metrics", {})
    print(f"model    : {d['model_name']} | labels={d['labels']} | img={d['img_size']}")
    print(f"metrics  : acc={m.get('test_accuracy')} f1={m.get('test_macro_f1')} epochs={m.get('epochs_run')}")


def check_index() -> None:
    r = requests.get(f"{BASE}/", timeout=30)
    body = r.text
    checks = {
        "status 200": r.status_code == 200,
        "ACNE_TYPES injected": "window.ACNE_TYPES" in body,
        "[hidden] fix served": "[hidden]" in requests.get(f"{BASE}/static/css/style.css", timeout=30).text,
        "tanpa teks korup": not any(t in body for t in ("\u4e00", "\ufffd", "??")),
    }
    for k, v in checks.items():
        print(f"index    : {k}: {v}")
    assert all(checks.values()), checks


def check_predict() -> list[tuple[str, str, float]]:
    results = []
    for cls in CLASSES:
        files = sorted((TEST_DIR / cls).glob("*"))
        files = [f for f in files if f.suffix.lower() in {".jpg", ".jpeg", ".png"}]
        if not files:
            print(f"predict  : {cls}: TIDAK ADA gambar di {TEST_DIR / cls}")
            continue
        with files[0].open("rb") as fh:
            r = requests.post(
                f"{BASE}/api/predict",
                files={"file": (files[0].name, fh, "image/jpeg")},
                timeout=120,
            )
        if r.status_code != 200:
            print(f"predict  : {cls}: HTTP {r.status_code} {r.text[:200]}")
            continue
        d = r.json()
        top3 = ", ".join(f"{s['label']} {s['percent']:.1f}%" for s in d["scores"][:3])
        print(f"predict  : {cls:11} -> {d['label']:11} {d['percent']:5.1f}%  {d['inference_ms']:6.1f}ms  [{top3}]")
        results.append((cls, d["label"], d["percent"]))

    hit = sum(1 for truth, pred, _ in results if truth == pred)
    print(f"\nakurasi smoke test : {hit}/{len(results)} benar")
    return results


def check_errors() -> None:
    r = requests.post(f"{BASE}/api/predict", files={"file": ("evil.txt", b"bukan gambar", "text/plain")}, timeout=60)
    print(f"error    : file bukan gambar -> HTTP {r.status_code} ({r.json().get('detail', '')[:60]})")

    r = requests.post(f"{BASE}/api/predict", files={"file": ("x.png", b"", "image/png")}, timeout=60)
    print(f"error    : file kosong        -> HTTP {r.status_code} ({r.json().get('detail', '')[:60]})")

    corrupt = b"\x89PNG\r\n\x1a\n" + b"0" * 200
    r = requests.post(f"{BASE}/api/predict", files={"file": ("x.png", corrupt, "image/png")}, timeout=60)
    print(f"error    : png rusak         -> HTTP {r.status_code} ({r.json().get('detail', '')[:60]})")

    r = requests.get(f"{BASE}/api/acne-types", timeout=30)
    d = r.json()
    print(f"acne-types: {len(d['types'])} kelas -> {[t['label'] for t in d['types']]}")


def main() -> int:
    print("=" * 78)
    print("AcneScan smoke test")
    print("=" * 78)
    if not check_health():
        print("Model belum siap, test dihentikan.")
        return 1
    check_model()
    check_index()
    results = check_predict()
    check_errors()
    print("=" * 78)
    print("SELESAI. Semua endpoint merespons.")
    print("Catatan: 1 gambar per kelas, jadi smoke test ini bukan ukuran performa model.")
    print(json.dumps({"results": [{"truth": t, "pred": p, "percent": c} for t, p, c in results]}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
