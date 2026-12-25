"""Render offscreen satu frame HoloAvatar untuk verifikasi visual wajah + kacamata.

Bukan bagian dari aplikasi — hanya alat inspeksi: python tools/debug_avatar_preview.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
from PyQt6.QtGui import QColor, QImage, QPainter
from PyQt6.QtWidgets import QApplication

from core.avatar import HoloAvatar
from core.avatar_mesh import _load_obj, get_head_mesh


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    v1, _ = _load_obj(root / "core" / "face_model.obj")
    v2, _ = _load_obj(root / "core" / "face_model_canonical_backup.obj")
    d = np.abs(v1 - v2)
    print(f"Selisih maks face_model.obj vs kanonik: {d.max():.4f} "
          f"(per-sumbu: {d.max(axis=0).round(4)})")

    mesh = get_head_mesh()
    print(f"Mesh OK: {mesh['verts'].shape[0]} verts, {mesh['faces'].shape[0]} faces, "
          f"glasses: {list(mesh['glasses'])}")

    app = QApplication([])
    img = QImage(560, 680, QImage.Format.Format_ARGB32)
    bg = QColor(6, 10, 16)
    img.fill(bg)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    av = HoloAvatar()
    for _ in range(30):
        av.step(1.0 / 30.0, 0.0)
    av.paint(p, 280, 320, 190, QColor(90, 205, 255), QColor(255, 190, 80), bg)
    p.end()
    out = root / "tools" / "debug_avatar_preview.png"
    img.save(str(out))
    print(f"Preview disimpan ke {out}")


if __name__ == "__main__":
    main()