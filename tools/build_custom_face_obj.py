"""
tools/build_custom_face_obj.py
Konversi foto wajah referensi menjadi canonical face mesh MediaPipe (.obj)
dengan 468 vertices dan 898 triangles yang kompatibel dengan core/avatar_mesh.py.
"""

from __future__ import annotations

import argparse
import os
import urllib.request
from pathlib import Path

import cv2
import numpy as np


def load_canonical_obj(obj_path: Path) -> tuple[np.ndarray, list[str]]:
    """Baca 468 vertex kanonik dan 898 definisi segitiga (f) dari face_model.obj."""
    verts: list[list[float]] = []
    faces: list[str] = []
    for line in obj_path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s.startswith("v "):
            parts = s.split()
            verts.append([float(parts[1]), float(parts[2]), float(parts[3])])
        elif s.startswith("f "):
            faces.append(s)
    if len(verts) != 468:
        raise ValueError(f"Jumlah vertex harus 468, ditemukan {len(verts)}.")
    return np.asarray(verts, dtype=np.float64), faces


def crop_frontal_portrait(img: np.ndarray, debug_path: Path) -> np.ndarray:
    """Potong kotak potret depan di pojok kiri bawah character sheet secara akurat.

    Wilayah pencarian dibatasi ke kiri-bawah agar figur seluruh badan dan potret
    profil samping tidak ikut terpotong. Di dalamnya, cascade Haar mencari wajah
    frontal; kotaknya dilebarkan supaya rambut, telinga, dan dagu masuk penuh.
    Hasil crop selalu disimpan ke `debug_path` untuk inspeksi visual.
    """
    h, w = img.shape[:2]
    region = img[int(h * 0.45) : h, 0 : int(w * 0.45)]

    gray = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
    cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )
    hits = cascade.detectMultiScale(
        gray, scaleFactor=1.1, minNeighbors=5, minSize=(80, 80)
    )

    if len(hits):
        # Ambil kotak terbesar — wajah frontal close-up, bukan sisa profil samping.
        x, y, fw, fh = max(hits, key=lambda r: int(r[2]) * int(r[3]))
        rh, rw = region.shape[:2]
        # Margin ketat: cukup untuk telinga/rambut/dagu, tetapi tidak sampai
        # menyentuh potret profil samping di kanan atau figur di baris atas.
        x0 = max(0, x - int(fw * 0.15))
        x1 = min(rw, x + fw + int(fw * 0.15))
        y0 = max(0, y - int(fh * 0.30))   # ruang untuk rambut/dahi
        y1 = min(rh, y + fh + int(fh * 0.35))
        crop = region[y0:y1, x0:x1]
        print(f"Wajah frontal terdeteksi pada kotak ({x}, {y}, {fw}, {fh}) "
              f"di wilayah kiri-bawah; crop diperlebar menjadi {crop.shape[1]}x{crop.shape[0]}.")
    else:
        # Fallback rasio tetap yang sudah diverifikasi tidak menyentuh profil samping.
        crop = img[int(h * 0.50) : int(h * 0.90), 0 : int(w * 0.36)]
        print("Cascade tidak menemukan wajah; memakai crop rasio tetap kiri-bawah.")

    debug_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(debug_path), crop)
    print(f"Crop sementara disimpan ke {debug_path}.")
    return crop


def extract_468_landmarks(image_bgr: np.ndarray) -> np.ndarray:
    """Ekstrak 468 landmark wajah 3D menggunakan MediaPipe (solutions atau tasks API)."""
    import mediapipe as mp

    rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)

    # Jalur 1: MediaPipe Solutions API
    if hasattr(mp, "solutions") and hasattr(mp.solutions, "face_mesh"):
        with mp.solutions.face_mesh.FaceMesh(
            static_image_mode=True,
            max_num_faces=1,
            refine_landmarks=False,
            min_detection_confidence=0.5,
        ) as fm:
            res = fm.process(rgb)
            if not res.multi_face_landmarks:
                raise RuntimeError("Wajah tidak terdeteksi pada area crop gambar.")
            lm = res.multi_face_landmarks[0].landmark
            return np.array([[p.x, p.y, p.z] for p in lm[:468]], dtype=np.float64)

    # Jalur 2: MediaPipe Tasks API (versi MediaPipe terbaru)
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision

    task_path = Path("tools/face_landmarker.task")
    if not task_path.exists():
        task_path.parent.mkdir(parents=True, exist_ok=True)
        url = (
            "https://storage.googleapis.com/mediapipe-models/"
            "face_landmarker/face_landmarker/float16/1/face_landmarker.task"
        )
        print("Mengunduh model face_landmarker.task...")
        urllib.request.urlretrieve(url, task_path)

    base_opts = mp_python.BaseOptions(model_asset_path=str(task_path))
    opts = vision.FaceLandmarkerOptions(
        base_options=base_opts,
        num_faces=1,
        min_face_detection_confidence=0.5,
    )
    with vision.FaceLandmarker.create_from_options(opts) as detector:
        mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        res = detector.detect(mp_img)
        if not res.face_landmarks:
            raise RuntimeError("Wajah tidak terdeteksi pada area crop gambar.")
        lm = res.face_landmarks[0]
        return np.array([[p.x, p.y, p.z] for p in lm[:468]], dtype=np.float64)


def umeyama_align(src: np.ndarray, dst: np.ndarray) -> np.ndarray:
    """Penyelarasan kesebangunan 3D (rotasi, skala, translasi) dari src ke dst."""
    mu_src = src.mean(axis=0)
    mu_dst = dst.mean(axis=0)
    src_c = src - mu_src
    dst_c = dst - mu_dst

    var_src = np.mean(np.sum(src_c**2, axis=1))
    cov = (dst_c.T @ src_c) / src.shape[0]
    u, d, vt = np.linalg.svd(cov)

    s = np.eye(3)
    if np.linalg.det(u) * np.linalg.det(vt) < 0:
        s[2, 2] = -1.0

    rot = u @ s @ vt
    scale = np.trace(np.diag(d) @ s) / max(var_src, 1e-8)
    trans = mu_dst - scale * (rot @ mu_src)
    return scale * (src @ rot.T) + trans


def build_obj(
    image_path: Path,
    canonical_obj_path: Path,
    output_obj_path: Path,
    crop_sheet: bool = True,
    blend: float = 1.0,
    amplify: float = 1.75,
) -> None:
    canon_verts, faces = load_canonical_obj(canonical_obj_path)

    img = cv2.imread(str(image_path))
    if img is None:
        raise FileNotFoundError(f"Gambar tidak ditemukan: {image_path}")

    # Potong potret close-up depan di pojok kiri bawah jika memakai character sheet
    if crop_sheet:
        debug_path = Path(__file__).resolve().parent / "debug_crop.png"
        img = crop_frontal_portrait(img, debug_path)

    raw_lm = extract_468_landmarks(img)

    # Konversi ruang gambar MediaPipe (Y ke bawah, Z menjauh) ke koordinat .obj (+Y atas, +Z depan)
    h_crop, w_crop = img.shape[:2]
    pts = np.zeros_like(raw_lm)
    pts[:, 0] = raw_lm[:, 0] * w_crop
    pts[:, 1] = -raw_lm[:, 1] * h_crop
    pts[:, 2] = -raw_lm[:, 2] * w_crop

    # Selaraskan ke 468 vertex kanonik agar posisi rahang, mata, dan kepala pas dengan rig
    aligned = umeyama_align(pts, canon_verts)

    # Blend penuh: geometri hasil pengukuran dipakai apa adanya, tanpa peredaman
    # sumbu Z (campuran 0.72/0.28 versi lama memipihkan hidung dan tulang pipi).
    final_verts = (blend * aligned) + ((1.0 - blend) * canon_verts)

    # Perkuat selisih terhadap kanonik agar rahang, dagu, tulang pipi, dan hidung
    # terbaca tegas pada hologram: v' = canon + amplify * (v - canon).
    final_verts = canon_verts + amplify * (final_verts - canon_verts)

    diff = np.abs(final_verts - canon_verts)
    print(f"Selisih terhadap kanonik — maks: {diff.max():.4f}, "
          f"rata-rata: {diff.mean():.4f}, per-sumbu maks: {diff.max(axis=0).round(4)}")

    lines = [
        "# Custom canonical human face mesh — 468 vertices, 898 triangles.",
        f"# Generated from: {image_path.name}",
        "# Compatible with MediaPipe canonical topology & core/avatar_mesh.py",
    ]
    for vx, vy, vz in final_verts:
        lines.append(f"v {vx:.4f} {vy:.4f} {vz:.4f}")
    lines.extend(faces)

    output_obj_path.parent.mkdir(parents=True, exist_ok=True)
    output_obj_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Berhasil membuat {output_obj_path} (468 vertices, {len(faces)} triangles).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", required=True, help="Path gambar wajah referensi")
    parser.add_argument("--canonical", required=True, help="Path face_model.obj asli")
    parser.add_argument("--out", required=True, help="Path output .obj baru")
    parser.add_argument(
        "--full-image",
        action="store_true",
        help="Gunakan seluruh gambar tanpa memotong pojok kiri bawah",
    )
    parser.add_argument(
        "--blend",
        type=float,
        default=1.0,
        help="Tingkat kemiripan geometri (0.0 - 1.0, default 1.0)",
    )
    parser.add_argument(
        "--amplify",
        type=float,
        default=1.75,
        help="Faktor penguatan selisih geometri terhadap kanonik (default 1.75)",
    )
    args = parser.parse_args()

    build_obj(
        image_path=Path(args.image),
        canonical_obj_path=Path(args.canonical),
        output_obj_path=Path(args.out),
        crop_sheet=not args.full_image,
        blend=args.blend,
        amplify=args.amplify,
    )