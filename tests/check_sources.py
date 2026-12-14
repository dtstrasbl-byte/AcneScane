"""Cek semua file sumber untuk karakter aneh / teks korup."""

from __future__ import annotations

import pathlib
import sys

FILES = [
    "app/main.py",
    "app/model_service.py",
    "app/acne_types.py",
    "app/templates/index.html",
    "app/static/css/style.css",
    "app/static/js/app.js",
    "training/train.py",
    "tests/smoke_test.py",
    "README.md",
    "requirements.txt",
]

ALLOWED = (
    set(chr(c) for c in range(0xC0, 0x250))
    | set("\u2018\u2019\u201c\u201d\u2013\u2014\u2026\u00d7\u00b0\u2192")
    | set(chr(c) for c in range(0x2500, 0x2580))
)


def main() -> int:
    total = 0
    for name in FILES:
        path = pathlib.Path(name)
        if not path.is_file():
            print(f"{name}: FILE NOT FOUND")
            total += 1
            continue
        for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            odd = sorted({c for c in line if ord(c) > 127 and c not in ALLOWED})
            if odd:
                total += 1
                hexes = " ".join(f"U+{ord(c):04X}" for c in odd)
                print(f"{name}:{i}  [{hexes}]  {line.strip()[:90]}")
    print("=" * 60)
    print("GARBLED LINES:", total)
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
