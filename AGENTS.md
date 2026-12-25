# Rules for coding agents working on JARVIS

The built-in coding agent (`actions/dev_agent.py`) reads this file before every
change it makes to this project, and so should any other agent or contributor.
Each rule below exists because breaking it produced code that looked right,
passed a syntax check and did nothing when used.

## How the app runs

- `main.py` holds the voice session on an asyncio event loop in a background
  thread. The window — the `gui/` package, built by `ui.py` — lives on the
  **Qt main thread**.
- Tools — `actions/*.py` and `plugins/*.py` — run on **worker threads**, never
  on the Qt main thread.
- There is exactly **one** `QApplication`, created by `ui.py`.
- Long work the user asks for in the background — research, drafting — is the
  task engine's job (`core/tasks/`, agents in `agents/*.md`), not a plugin's.

## Threading: the rule that breaks most generated code

Code in `actions/` and `plugins/` must **never create or touch a Qt widget**.
That means no `QApplication`, `QWidget`, `QMainWindow`, `QDialog`, `QThread` or
anything else from `PyQt6.QtWidgets` or `PyQt6.QtGui`. Creating a widget from a
worker thread prints `QObject::setParent: Cannot set parent, new parent is in a
different thread` and nothing appears on screen.

To show something, call the **thread-safe methods on `player`** (the `JarvisUI`
object passed to every tool). They hand the work to the Qt thread for you. The
current list, with signatures, is appended below this file by the coding agent
automatically. The ones plugins usually need:

| Need | Call |
|---|---|
| A line in the activity log | `player.write_log("text")` |
| Text in the panel under the head | `player.show_content(title, text)` |
| A quiz the user answers on screen | `player.show_quiz(topic, questions, grade=None)` |
| A structured review | `player.show_review(title, summary, findings)` |
| Play a video in the HUD | `player.show_video(path_or_url, title)` |

`show_quiz` takes `questions` as a list of dicts:
`{"question": str, "options": [str, ...] (empty list for a typed answer),
"answer": str, "note": str (shown after answering, optional)}`.
`grade(question, given) -> True | False | None` is optional; `None` means
"let the assistant judge this answer". The user answers at their own pace and
the result comes back to the conversation by itself — `run()` returns at once.

Do **not** start a separate GUI program (`subprocess` running a PyQt script)
to work around this rule. It hides every error from the user, and the app
already has a screen for it.

## Plugins

A plugin is one file `plugins/<name>.py` (no leading underscore) with:

- `PLUGIN = {"name": ..., "description": ..., "parameters": {"type": "OBJECT", ...}}`
- `def run(parameters: dict, player=None, session_memory=None) -> str`

`run()` must:

- return a **short string** — the assistant turns it into speech;
- **never raise** — catch errors and return a sentence saying what went wrong;
- return **within a few seconds** — put slow work on a `threading.Thread`
  and show its result through `player` when it is done;
- treat `player` as possibly `None` (tests and the phone dashboard).

Helper modules may live beside it with a leading underscore
(`plugins/_helper.py`); the loader skips those. See `plugins/_template.py`.

A new plugin is **enabled automatically** the moment its file exists — nothing
needs to be registered or switched on. Never edit `config/api_keys.json` to
"enable" one; that file holds the user's API keys and settings.

Routing note: `studio_motion_grafis` (plugin `plugins/studio_motion_grafis.py`,
dahulu `render_video_liputan` / `buat_video_remotion.py`) menguasai pekerjaan
video motion grafis — kirim folder tugas/liputan yang berisi
`remotion_manifest.json` + foto, jangan menyusun ulang naskahnya di sini (untuk
naskah dinas pakai `naskah_srikandi`). Plugin ini umum/netral (instansi, UMKM,
kreator umum): identitas visual datang dari profil/preset opsional. Lokasi
proyek Remotion TIDAK di-hardcode: dibaca dari parameter `remotion_dir`,
manifest (`remotion_project_path`), profil, env `STUDIO_MOTION_REMOTION_DIR`,
atau konfigurasi AMI (`remotion_project_path` /
`plugin_config.studio_motion_grafis.remotion_project_path`). Aturan gerak &
tata letak mengacu pada `references/studio-motion-grafis/` (spring + stagger,
Ken Burns, kamera kontinu, transisi halus, zona aman 4:5 di 9:16, contain,
tanpa teks kanal/tanggal/penanda step di layar). Plugin memakai `Gemini TTS`
per babak (fallback otomatis `edge-tts` id-ID saat 429/mode draf) lalu merender
via Remotion; hanya boleh satu job sekaligus karena `berita.json` bersifat
global per proyek.

Naskah Dikdaya (plugin `plugins/dikdaya_naskah_berita.py`) mengikuti template
`references/studio-motion-grafis/templates/prompt_berita_outcome_dikdaya.md`:
babak disusun **5 berurutan berorientasi outcome** (pembuka ber-hook → 3 konten
→ penutup), `judul_layar` 3–6 kata, `teks_layar` 2 baris, dan 3 `poin_kunci`
per babak. `remotion_manifest.json`, `vo-tts-dot.txt`, `subtitle-eyd.txt`, dan
`timestamps.json` ditulis sinkron dari array `babak` yang sama
(`vo-eksternal.txt/json` lewat `plugins/_vo_eksternal.py`). Audit
`studio_motion_grafis` melaporkan struktur yang belum sesuai sebagai PERINGATAN
— tidak mengubah gerbang konfirmasi render.

Satu tool, empat `aksi`: `render` (default), `audit`, `hentikan`, `status`. Pembatalan
diantar ke thread pipeline, loop TTS (tidurnya memakai `Event.wait`), dan pohon
subproses Remotion (`taskkill /F /T`), lalu MP4 parsial dibuang dan kunci job
dilepas — jadi alur "hentikan → tambah file → render ulang" tidak menggantung.
Jawaban `hentikan` hanyalah `done` bila thread sudah benar-benar melepas
segalanya; selain itu `unverified`. Job-nya didaftarkan ke manajer tugas latar
(`TaskEngine.register_job`) sehingga muncul di panel TUGAS & RUTINITAS dan bisa
dihentikan dari sana lewat ×; baris yang dibatalkan dibaca lewat `status_label`
("DIBATALKAN"), bukan `BERHENTI` biasa.

Audit pra-render (wajib): sebelum TTS/render dimulai, pipeline mengaudit
kesesuaian file folder bahan — manifest & babak, `remotion_project_path`
bukan placeholder, narasi terisi, foto/media yang dirujuk benar-benar ada
(termasuk deteksi "foto" yang sebenarnya file logo), dan logo profil bila
dipakai. Temuan KURANG memblokir render penuh sampai pengguna melengkapi
file atau mengonfirmasi lewat parameter `paksa="ya"`; aksi `audit`
menjalankan pemeriksaan yang sama tanpa merender. Panduan:
`references/studio-motion-grafis/audit-folder-bahan.md`.

Berkas VO eksternal: `02_Naskah_dan_Manifest` selalu memuat `vo-eksternal.txt`
(narasi bersih siap dibacakan ElevenLabs / Google AI Studio, tanpa label babak,
nomor detik, atau catatan gaya) + `vo-eksternal.json` (metadata tiap babak: id,
tipe, teks_vo, estimasi_durasi_detik, catatan_gaya_suara, saran nama file
audio). Keduanya ditulis otomatis oleh helper bersama
`plugins/_vo_eksternal.py` dari tahap naskah (`dikdaya_naskah_berita`) dan
ditulis ulang di tahap render (`studio_motion_grafis`, sesudah gerbang
konfirmasi). Panduan: `references/studio-motion-grafis/vo-eksternal.md`.

Pemisahan lapisan: paket umum plugin selalu netral (tanpa logo/kop/aturan
instansi; arahan narasi TTS netral kecuali profil memberi `gaya_narasi`).
Preset khusus tinggal di `config/studio_motion_profiles/` dan hanya aktif saat
dipilih — nama polos (`profil="dikdaya_probolinggo"`), path JSON, atau inline di
manifest; aset logo/SFX yang belum ada dilewati tanpa error. Bootstrap fresh
install: `setup_studio_motion.py` (idempotent; panduannya di
`references/studio-motion-grafis/setup-fresh-install.md`).

## Asking a model for something

Always go through `core.gemini` — it has deadlines, a fallback ladder and the
user's chosen provider:

```python
from core import gemini
text = gemini.text(prompt, tier=gemini.FAST)       # short answers
data = gemini.as_json(prompt, tier=gemini.SMART)    # structured, may return None
```

Every call can fail or return `None`. Code must handle that — for example with
a small built-in fallback — instead of crashing.

## Changing the window (`gui/`)

- The window is the `gui/` package: `window.py` (MainWindow — columns, drawers,
  content panel), `widgets.py`, `overlays.py`, `providers_panel.py`, `hud.py`.
  `ui.py` keeps only `JarvisUI` and re-exports every older name.
- Widgets are created and changed only on the Qt thread.
- To let other threads trigger a change: add a `pyqtSignal` to `MainWindow` in
  `gui/window.py`, connect it to a slot in its `__init__`, and add a thin public
  method on `JarvisUI` in `ui.py` that only emits the signal. `show_content` /
  `_content_sig` / `_show_content` is the pattern to copy.
- Colours come from the `C` palette in `gui/theme.py`; stylesheets use only its
  hex values, so the live re-theme can repaint them. Fonts come from
  `gui/style.py` — `hud_font(size)`, `mono_font(size)`, `px_font(px)` — never a
  hard-coded family.

## General

- Never send a child process's output to `DEVNULL` without logging it, and
  never report success without checking that the thing actually happened.
- Settings and keys live in `config/api_keys.json` through
  `memory/config_manager.py`; never write that file directly.
- Keep to the libraries already in `requirements.txt`.

## Capability summary (what AMI can actually do)

Facts below come from the files in the repo; when the assistant is asked
"apa yang kamu bisa kerjakan?", `core/prompt.txt` section
`[ANSWERING "WHAT CAN YOU DO?"]` tells it to answer in this structure and to
claim only tools present in `{capabilities}`.

**Core tools declared in `main.py` (`TOOL_DECLARATIONS`)** — `system_status`,
`screen_process` (look at screen/webcam), `close_camera`, `manage_monitor`
(daily topic watch), `shutdown_latoel`, `save_memory`, `recall_memory`,
`remember_fact` (SQLite long-term memory), `forget_memory`, `optimize_memory`,
`vision_watch` (continuous camera), `tablet_mode` (touch dock), `undo`.

**Actions in `actions/` (one tool each)** — `background_tasks` (background
agents `researcher` / `general`; `agents/*.md`), `browser_control`,
`code_helper`, `computer_control`, `computer_settings`, `desktop_control`,
`dev_agent` (coding agent that reads this file; `mode=improve|build|status`),
`file_controller`, `file_processor` (uploaded PDF/Word/Excel/image/audio/video),
`flight_finder`, `game_updater` (Steam/Epic), `open_app`, `reminder` (Windows
Task Scheduler), `routines` (builtin briefing/checkin/news_watch + user
routines), `send_message` (WhatsApp via bridge with desktop fallback),
`video_player`, `weather_report`, `web_search`, `window_control`,
`youtube_video`.

**Plugins in `plugins/` (auto-discovered, enabled by default — opt-out model
in `memory/config_manager.py:get_plugin_enabled`; state in
`config/api_keys.json` → `plugins_enabled`)** — `baca_youtube`,
`buat_laporan_word`, `deep_research`, `dikdaya_folder_konten`,
`dikdaya_naskah_berita`, `document_review`, `drive_link_manager`,
`excel_writer`, `naskah_srikandi`, `pencari_isi_dokumen`, `pindai_dokumen`,
`studio_motion_grafis`, `whatsapp`. Helpers: `_template.py`,
`_vo_eksternal.py`, `_smoke_remotion.py` (leading underscore = skipped by loader).

**Other real capabilities in `core/`** — wake word (`core/wake_word.py`),
push-to-talk hotkey (`core/hotkey.py`), proactive engine
(`actions/proactive.py`), SQLite FTS5 cross-session memory
(`core/session_memory.py`), `long_term.json` memory (`memory/memory_manager.py`),
HTTPS phone dashboard with AES-256-GCM (`dashboard/server.py`), provider
pipeline STT/LLM/TTS (`providers/`), undo stack (`core/undo.py`), weather via
MET Norway (`core/weather_met.py`), input lock / PIN (`core/inputlock.py`),
`core/cloud.py` (Telegram/server body — only active if paired).

**Key workflows** —

- `studio_motion_grafis`: one tool, four `aksi` (`render`, `audit`,
  `hentikan`, `status`); first call audits the task folder and shows theme
  choices; render starts only after `konfirmasi="ya"`; TTS Gemini per babak
  with automatic `edge-tts` id-ID fallback; Remotion render via
  `remotion_project_path` (not hardcoded); job registered in the task engine.
- Dikdaya content pipeline: `dikdaya_folder_konten` (make `YYYYMMDD Judul`
  folders) → `dikdaya_naskah_berita` (5 outcome babak, writes
  `remotion_manifest.json`, `vo-tts-dot.txt`, `subtitle-eyd.txt`,
  `timestamps.json`, `vo-eksternal.txt/json`; `konfirmasi_bahan="ya"` only
  after the user confirms) → `studio_motion_grafis` (audit → confirmation →
  render to `05_Video_Hasil`).
- `naskah_srikandi`: 6 jenis naskah dinas (`memo`, `nota_dinas`,
  `surat_dinas`, `undangan`, `surat_tugas`, `sk`) with official kop +
  `${...}` SRIKANDI placeholders; `buat_laporan_word` / `excel_writer` for
  simple Word/Excel files.

**Honest limits** — everything runs locally on this Windows machine; tools with
`NON_BLOCKING`/`WHEN_IDLE` run in the background (results come later via the
task engine or HUD); no rendering or sending is reported as done until the tool
verifies it. Do not mention Academy-only plugins (Face Lock, Gmail/Calendar,
screen agent, etc.) — they are not in this repo.

