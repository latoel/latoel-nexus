# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec for Latoel Nexus (Windows onedir build).
Run via: build_installer.bat
or:      .\\.venv\\Scripts\\pyinstaller.exe latoel_nexus.spec --noconfirm
"""
from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

ROOT = Path(SPECPATH).resolve()

# Static/resource directories bundled inside _internal (for core.paths.resource).
# Mutable folders (assets, config, plugins, skills) are also copied beside
# LatoelNexus.exe by installer.iss so BASE_DIR lookups and in-app swaps work.
DATA_DIRS = [
    ("dashboard/static", "dashboard/static"),
    ("locales", "locales"),
    ("models", "models"),
    ("plugins", "plugins"),
    ("skills", "skills"),
    ("references", "references"),
    ("assets", "assets"),
]

datas = []
for src_rel, dst_rel in DATA_DIRS:
    src = ROOT / src_rel
    if src.exists():
        datas.append((str(src), dst_rel))

# Allowlist only safe static icon assets under config/ (never bundle api_keys, logs, certs, or backups).
config_dir = ROOT / "config"
if config_dir.exists():
    for f in config_dir.iterdir():
        if f.is_file() and f.suffix.lower() == ".ico":
            datas.append((str(f), "config"))

hiddenimports = [
    "PyQt6.QtCore",
    "PyQt6.QtGui",
    "PyQt6.QtWidgets",
    "PyQt6.QtSvg",
    "PyQt6.QtNetwork",
    "PyQt6.QtMultimedia",
    "PyQt6.QtMultimediaWidgets",
    "psutil",
]

for pkg in ("actions", "agents", "core", "gui", "memory", "providers", "dashboard", "tools"):
    if (ROOT / pkg).exists():
        hiddenimports.extend(collect_submodules(pkg))

# Include yt-dlp extractors so YouTube playback inside the HUD works in frozen builds
try:
    hiddenimports.extend(collect_submodules("yt_dlp"))
except Exception:
    pass

# Collect package data for known data-heavy optional packages only if installed
for optional_pkg in ("google.genai", "pyttsx3", "speech_recognition", "websockets", "yt_dlp"):
    try:
        datas.extend(collect_data_files(optional_pkg))
    except Exception:
        pass

block_cipher = None

a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest", "matplotlib.tests"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="LatoelNexus",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ROOT / "assets" / "window_icon.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="LatoelNexus",
)
