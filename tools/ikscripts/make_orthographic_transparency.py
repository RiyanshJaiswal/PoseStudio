# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Ion Hatzithomas and the PoseStudio contributors.
# Licensed under the GNU AGPL v3 with the additional terms in LICENSE-ADDITIONAL-TERMS.txt.
"""Produce overlapping translucent panels for the orthographic viewport check."""
import base64
import json
import struct
import sys
from pathlib import Path


def generate(folder):
    folder.mkdir(parents=True, exist_ok=True)
    data = bytearray()
    views = []
    accessors = []
    materials = []
    meshes = []

    # From the right (+X), red is nearer but its centre is much farther sideways.
    for name, x, z_max, rgb in (
        ("Near red", 0.3, 5.0, [0.7, 0, 0]),
        ("Far blue", 0.0, 1.0, [0, 0, 0.7]),
    ):
        low = (x, 0, -1)
        upper_left = (x, 2, -1)
        upper_right = (x, 2, z_max)
        lower_right = (x, 0, z_max)
        triangles = (low, upper_left, upper_right, low, upper_right, lower_right)
        offset = len(data)
        data.extend(struct.pack("<18f", *(c for vertex in triangles for c in vertex)))
        index = len(views)
        views.append({"buffer": 0, "byteOffset": offset, "byteLength": 72})
        accessors.append({
            "bufferView": index, "componentType": 5126, "count": 6, "type": "VEC3",
            "min": [x, 0, -1], "max": [x, 2, z_max],
        })
        materials.append({
            "name": name, "alphaMode": "BLEND", "doubleSided": True,
            "emissiveFactor": rgb,
            "pbrMetallicRoughness": {
                "baseColorFactor": [*rgb, 0.5], "metallicFactor": 0,
            },
        })
        meshes.append({"primitives": [{"attributes": {"POSITION": index}, "material": index}]})

    uri = "data:application/octet-stream;base64," + base64.b64encode(data).decode("ascii")
    (folder / "panels.gltf").write_text(json.dumps({
        "asset": {"version": "2.0"}, "scene": 0,
        "scenes": [{"nodes": [0, 1]}],
        "nodes": [{"mesh": 0}, {"mesh": 1}],
        "meshes": meshes, "materials": materials,
        "accessors": accessors, "bufferViews": views,
        "buffers": [{"byteLength": len(data), "uri": uri}],
    }), encoding="utf-8")
    (folder / "right_view.txt").write_text(
        "select 0\nexpect zones == 2\nview right\nlookat 0 1 0 0.8\nshot right_view\n",
        encoding="utf-8",
    )


def check(path):
    from PIL import Image

    image = Image.open(path).convert("RGB")
    x, y = image.width // 2, image.height // 2
    samples = list(image.crop((x - 4, y - 4, x + 5, y + 5)).getdata())
    red = sum(pixel[0] for pixel in samples) / len(samples)
    blue = sum(pixel[2] for pixel in samples) / len(samples)
    print(f"Overlapping panel colors: red={red:.1f}, blue={blue:.1f}")
    if red <= blue + 5:
        raise SystemExit("The nearer red panel should dominate the blue panel behind it")


if __name__ == "__main__":
    if sys.argv[1] == "--check":
        check(Path(sys.argv[2]))
    else:
        generate(Path(sys.argv[1]))
