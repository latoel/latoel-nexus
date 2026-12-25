"""core/plugin_packages.py — .lxp / .zip plugin package manager for Latoel Nexus.

A package (.lxp or .zip) is a standard ZIP archive containing:
  - manifest.json  (required): id, name, version, category, entry, description,
                               plan (free|trial|pro|business|enterprise),
                               permissions (list[str]), min_app_version,
                               checksum_sha256 (optional, of entry file)
  - <entry>.py     (required): standard Latoel Nexus plugin (PLUGIN + run())
  - lib/           (optional): pure-Python helper packages added to sys.path
  - config.example.json / assets/ (optional)

Nothing is executed during inspect_package(). All archive member paths are
checked against zip-slip traversal before extraction.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import zipfile
from pathlib import Path
from typing import Any

from core.paths import data as _data_path

SUPPORTED_EXTS = (".lxp", ".zip")
VALID_PLANS = ("free", "trial", "pro", "business", "enterprise")
_ID_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_-]{1,47}$")


def user_plugins_dir() -> Path:
    """Writable folder for user-imported plugins (separate from built-in plugins/)."""
    d = _data_path("user_plugins")
    d.mkdir(parents=True, exist_ok=True)
    return d


def normalize_plan(value: Any) -> str:
    v = str(value or "free").strip().lower()
    if v in VALID_PLANS:
        return v
    if v == "bisnis":
        return "business"
    return "free"


def _is_safe_member(name: str) -> bool:
    if not name or name.startswith("/") or name.startswith("\\"):
        return False
    if ":" in name.split("/")[0]:  # Windows drive prefix
        return False
    parts = Path(name.replace("\\", "/")).parts
    return ".." not in parts


def _normalize_manifest(raw: dict[str, Any], fallback_id: str) -> dict[str, Any]:
    pkg_id = str(raw.get("id") or fallback_id).strip().lower()
    if not _ID_RE.match(pkg_id):
        raise ValueError(
            f"ID plugin tidak valid: '{pkg_id}'. Gunakan huruf, angka, '_' atau '-' (2–48 karakter)."
        )
    name = str(raw.get("name") or pkg_id).strip()
    version = str(raw.get("version") or "1.0.0").strip()
    category = str(raw.get("category") or "Umum").strip()
    entry = str(raw.get("entry") or "plugin.py").strip().replace("\\", "/")
    if not _is_safe_member(entry) or not entry.endswith(".py"):
        raise ValueError(f"File entry tidak valid di manifest.json: '{entry}'.")
    description = str(raw.get("description") or "").strip()
    raw_perms = raw.get("permissions") or []
    permissions = (
        [str(p).strip() for p in raw_perms if str(p).strip()]
        if isinstance(raw_perms, list)
        else [str(raw_perms).strip()] if str(raw_perms).strip() else []
    )
    return {
        "id": pkg_id,
        "name": name,
        "version": version,
        "category": category,
        "entry": entry,
        "description": description,
        "plan": normalize_plan(raw.get("plan") or raw.get("license")),
        "permissions": permissions,
        "min_app_version": str(raw.get("min_app_version") or "").strip(),
        "author": str(raw.get("author") or "").strip(),
        "checksum_sha256": str(raw.get("checksum_sha256") or "").strip().lower(),
    }


def _find_manifest_root(names: list[str]) -> tuple[str, str]:
    """Return (prefix, manifest_member) supporting root or single top-level folder."""
    if "manifest.json" in names:
        return "", "manifest.json"
    candidates = [n for n in names if n.endswith("/manifest.json") and n.count("/") == 1]
    if len(candidates) == 1:
        prefix = candidates[0].rsplit("/", 1)[0] + "/"
        return prefix, candidates[0]
    raise ValueError("File manifest.json tidak ditemukan di dalam paket plugin.")


def inspect_package(archive_path: str | Path) -> dict[str, Any]:
    """Validate a .lxp / .zip plugin archive WITHOUT extracting or running code."""
    path = Path(archive_path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"File tidak ditemukan: {path}")
    if path.suffix.lower() not in SUPPORTED_EXTS:
        raise ValueError("Format paket harus .lxp atau .zip.")

    with zipfile.ZipFile(path, "r") as zf:
        names = [n.replace("\\", "/") for n in zf.namelist()]
        for n in names:
            if not _is_safe_member(n):
                raise ValueError(f"Paket ditolak: jalur file tidak aman ('{n}').")
        prefix, manifest_member = _find_manifest_root(names)
        try:
            raw = json.loads(zf.read(manifest_member).decode("utf-8"))
        except Exception as e:
            raise ValueError(f"manifest.json rusak atau bukan JSON valid: {e}") from e
        if not isinstance(raw, dict):
            raise ValueError("manifest.json harus berupa objek JSON.")

        manifest = _normalize_manifest(raw, path.stem)
        entry_member = prefix + manifest["entry"]
        if entry_member not in names:
            raise ValueError(f"File entry '{manifest['entry']}' tidak ditemukan di paket.")

        expected_sha = manifest["checksum_sha256"]
        if expected_sha:
            actual_sha = hashlib.sha256(zf.read(entry_member)).hexdigest().lower()
            if actual_sha != expected_sha:
                raise ValueError(
                    "Checksum SHA-256 file plugin tidak cocok — paket mungkin rusak atau diubah."
                )

    dest = user_plugins_dir() / manifest["id"]
    manifest["archive_path"] = str(path)
    manifest["installed"] = dest.is_dir()
    manifest["has_lib"] = any(n.startswith(prefix + "lib/") for n in names)
    return manifest


def install_package(archive_path: str | Path) -> tuple[bool, str, dict[str, Any] | None]:
    """Validate and safely extract a .lxp / .zip package into user_plugins/<id>/."""
    try:
        manifest = inspect_package(archive_path)
    except Exception as e:
        return False, str(e), None

    src_path = Path(archive_path).expanduser().resolve()
    target_root = user_plugins_dir()
    dest = (target_root / manifest["id"]).resolve()
    if target_root.resolve() not in dest.parents:
        return False, "Jalur tujuan plugin tidak valid.", None

    staging = (target_root / f".staging_{manifest['id']}").resolve()
    try:
        if staging.exists():
            shutil.rmtree(staging)
        staging.mkdir(parents=True, exist_ok=True)

        with zipfile.ZipFile(src_path, "r") as zf:
            names = [n.replace("\\", "/") for n in zf.namelist()]
            prefix, _ = _find_manifest_root(names)
            for info in zf.infolist():
                member_norm = info.filename.replace("\\", "/")
                if not member_norm.startswith(prefix):
                    continue
                rel = member_norm[len(prefix):]
                if not rel or rel.endswith("/"):
                    continue
                if not _is_safe_member(rel):
                    raise ValueError(f"Jalur file tidak aman: {rel}")
                out_file = (staging / rel).resolve()
                if staging not in out_file.parents and out_file != staging:
                    raise ValueError(f"Jalur ekstraksi keluar folder staging: {rel}")
                out_file.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info, "r") as src_f, open(out_file, "wb") as dst_f:
                    shutil.copyfileobj(src_f, dst_f)

        # Persist normalized manifest for fast lookup
        (staging / "manifest.json").write_text(
            json.dumps(
                {k: v for k, v in manifest.items() if k not in ("archive_path", "installed", "has_lib")},
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        if dest.exists():
            shutil.rmtree(dest)
        staging.rename(dest)
        action_word = "diperbarui" if manifest.get("installed") else "dipasang"
        return True, f"Plugin '{manifest['name']}' v{manifest['version']} berhasil {action_word}.", manifest
    except Exception as e:
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)
        return False, f"Gagal memasang plugin: {e}", None


def uninstall_package(plugin_id: str) -> tuple[bool, str]:
    """Remove an installed user plugin folder safely."""
    pid = str(plugin_id or "").strip().lower()
    if not _ID_RE.match(pid):
        return False, f"ID plugin tidak valid: '{plugin_id}'."
    root = user_plugins_dir().resolve()
    dest = (root / pid).resolve()
    if root not in dest.parents or not dest.is_dir():
        return False, f"Plugin pengguna '{pid}' tidak ditemukan."
    try:
        shutil.rmtree(dest)
        return True, f"Plugin '{pid}' berhasil dihapus."
    except Exception as e:
        return False, f"Gagal menghapus plugin '{pid}': {e}"


def list_installed_manifests() -> list[dict[str, Any]]:
    """Read manifest.json of every folder inside user_plugins/."""
    out: list[dict[str, Any]] = []
    root = user_plugins_dir()
    for child in sorted(root.iterdir(), key=lambda p: p.name):
        if not child.is_dir() or child.name.startswith("."):
            continue
        mf = child / "manifest.json"
        if not mf.is_file():
            continue
        try:
            raw = json.loads(mf.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                out.append(_normalize_manifest(raw, child.name))
        except Exception:
            continue
    return out
