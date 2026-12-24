#!/usr/bin/env python3
"""Verifica o CRC-16 dos .prst do GP-180 contra o algoritmo descoberto para GP-150.

O fork valeton-gp150-editor documenta, para a GP-150:
  CRC-16, polinômio 0x8005 refletido (0xA001), init 0xE011, sem xor final,
  sobre bytes 0x10..0x463, big-endian em 0x0E..0x0F.

Nos 200 .prst do GP-180 o mesmo algoritmo só bate se o init for 0x2380.
"""

from __future__ import annotations

import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
GP180 = HERE.parent
REF = GP180 / "ref"


def crc16_reflected(data: bytes, init: int) -> int:
    crc = init
    for byte in data[0x10:1124]:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc & 0xFFFF


def check(files: list[Path], init: int) -> dict[str, object]:
    ok = 0
    mismatches = []
    for path in files:
        blob = path.read_bytes()
        if len(blob) != 1128:
            continue
        stored = int.from_bytes(blob[0x0E:0x10], "big")
        calc = crc16_reflected(blob, init)
        if stored == calc:
            ok += 1
        elif len(mismatches) < 5:
            mismatches.append(
                {"file": path.name, "stored": f"0x{stored:04x}", "calc": f"0x{calc:04x}"}
            )
    return {"ok": ok, "total": len(files), "mismatches": mismatches}


def main() -> None:
    gp180_files = sorted((REF / "Valeton-GP180-Rev-Eng" / "prst-dump").glob("*.prst"))
    gp150_root = REF / "valeton-gp150-editor"
    gp150_files = [p for p in gp150_root.rglob("*.prst") if p.stat().st_size == 1128]
    out = {
        "algorithm": "CRC-16, poly 0x8005 reflected (0xA001), no final xor, bytes [0x10:1124], big-endian stored at 0x0E",
        "gp180_init_0x2380": check(gp180_files, 0x2380),
        "gp180_init_0xe011_control": check(gp180_files, 0xE011),
        "gp150_samples_init_0xe011": check(gp150_files, 0xE011),
        "gp150_samples_init_0x2380_control": check(gp150_files, 0x2380),
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    (HERE / "preset-crc-validation.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
