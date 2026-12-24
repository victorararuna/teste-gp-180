#!/usr/bin/env python3
"""Compara a transcrição da imagem de 23/12/2026 com os 200 .prst reais do GP-180.

Fonte dos presets: majabojarska/Valeton-GP180-Rev-Eng (prst-dump/, 200 arquivos).
Fonte do catálogo de efeitos: effect-wire-schema.json do mesmo repositório.
Não altera nenhum arquivo; só imprime um resumo em JSON.
"""

from __future__ import annotations

import json
import math
import struct
from collections import Counter
from pathlib import Path


HERE = Path(__file__).resolve().parent
GP180 = HERE.parent
REF = GP180 / "ref" / "Valeton-GP180-Rev-Eng"


def main() -> None:
    files = sorted((REF / "prst-dump").glob("*.prst"))
    blobs = [path.read_bytes() for path in files]
    sizes = Counter(map(len, blobs))

    status: Counter[str] = Counter()
    families: Counter[str] = Counter()
    none_fxid_enabled = 0
    none_fxid_total = 0
    status_equals_none_id = 0
    finite_floats = 0
    float_count = 0
    mask_matches = 0
    names_at_2c = 0
    name_example = {}

    for path, blob in zip(files, blobs):
        raw_name = blob[0x2C:0x74].split(b"\0", 1)[0]
        if raw_name:
            names_at_2c += 1
        if len(name_example) < 3:
            name_example[path.name] = raw_name.decode("ascii", "replace")

        enabled_mask = 0
        for index in range(12):
            block = blob[0x84 + index * 0x44 : 0x84 + (index + 1) * 0x44]
            status_word = block[0:4]
            fxid = int.from_bytes(block[4:8], "little")
            status[hex(int.from_bytes(status_word, "little"))] += 1
            families[f"0x{fxid >> 24:02x}"] += 1
            if status_word == bytes.fromhex("03000006"):
                status_equals_none_id += 1
            if fxid == 0x06000003:
                none_fxid_total += 1
                if block[0] == 1:
                    none_fxid_enabled += 1
            if block[0] == 1:
                enabled_mask |= 1 << index
            for p in range(15):
                value = struct.unpack_from("<f", block, 8 + 4 * p)[0]
                float_count += 1
                finite_floats += int(math.isfinite(value))
        if int.from_bytes(blob[0x444:0x448], "little") == enabled_mask:
            mask_matches += 1

    schema = json.loads((REF / "effect-wire-schema.json").read_text(encoding="utf-8"))
    by_fxid = {entry["fxid"]: entry for entry in schema}
    image_ids = {
        "Standard Compressor": "01000000",
        "Opto Compressor": "01000004",
        "Scream OD": "08000003",
        "Tweedy": "01000007",
        "Boutique Clean": "14000007",
        "2x12 Clean": "0001001a",
        "Analog Chorus": "01000009",
        "Uni-Vibe": "20000004",
        "Analog/Digi Delay": "1f00000b",
        "Ethereal RVB": "0800000c",
    }
    id_check = {}
    for label, hex_le in image_ids.items():
        entry = by_fxid.get(int.from_bytes(bytes.fromhex(hex_le), "little"))
        id_check[label] = (
            {"module": entry["module"], "variant": entry["variant"], "fxidHex": entry["fxidHex"]}
            if entry
            else None
        )

    result = {
        "preset_files": len(files),
        "preset_sizes": {str(k): v for k, v in sizes.items()},
        "name_at_2c_nonempty": names_at_2c,
        "name_examples": name_example,
        "block_status_counts": dict(status),
        "blocks_with_status_word_03000006": status_equals_none_id,
        "blocks_with_none_fxid_06000003": none_fxid_total,
        "none_fxid_blocks_with_status_on": none_fxid_enabled,
        "block_fxid_family_counts": dict(families.most_common()),
        "float_params_checked": float_count,
        "finite_float_params": finite_floats,
        "global_mask_0x444_matches_enabled_bits": mask_matches,
        "image_ids_vs_gp180_suite_catalog": id_check,
        "catalog_size": len(schema),
        "nam_slot_fxids": [
            entry["fxidHex"]
            for entry in schema
            if entry["variant"].startswith("NAM Slot")
        ][:5],
        "nfs_snap_tone_count": sum(
            1 for entry in schema if entry["fxidModuleFamily"] == 0x0F
        ),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
