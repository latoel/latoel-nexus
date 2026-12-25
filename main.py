import platform as _platform
import subprocess as _subprocess

# ── Nuclear: force CREATE_NO_WINDOW on EVERY subprocess call on Windows ───────
if _platform.system() == "Windows":
    _OrigPopen = _subprocess.Popen

    class _Popen(_OrigPopen):
        def __init__(self, args, **kw):
            kw["creationflags"] = kw.get("creationflags", 0) | _subprocess.CREATE_NO_WINDOW
            kw.pop("startupinfo", None)
            super().__init__(args, **kw)

    _subprocess.Popen = _Popen


# ── Console must survive non-UTF-8 code pages ────────────────────────────────
import sys as _sys

for _stream in ("stdout", "stderr"):
    try:
        _s = getattr(_sys, _stream, None)
        if _s is not None and hasattr(_s, "reconfigure"):
            _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# ─────────────────────────────────────────────────────────────────────────────

import asyncio
import re
import threading
import time
import json
import queue
import sys
import traceback
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

import sounddevice as sd
import numpy as np
from google import genai
from google.genai import types
from ui import JarvisUI
from memory.memory_manager import (
    load_memory, update_memory, format_memory_for_prompt,
    save_session_summary, pop_last_session,
    search_memory, set_trim_notifier,
)

from core import inputlock, outcome
from core.action_loader import strip_meta
from actions.screen_processor  import _capture_camera, _capture_screen
from actions.system_monitor    import SystemMonitor
from core                      import system_tools
from actions.proactive         import ProactiveEngine
from actions.background_monitor import (
    add_monitor, remove_monitor, list_monitors, check_all as monitor_check_all,
)
from actions.web_search        import _news as _fetch_news_sync
from memory.config_manager     import (
    get_barge_in, get_brief_enabled, get_media_resolution,
    get_proactive_audio_enabled, get_push_to_talk_enabled, get_thinking_enabled,
    get_turn_tuning, get_voice, get_wake_word_enabled, save_wake_word_enabled,
    get_input_device, get_output_device, load_api_keys,
)
from core                     import gemini as _gemini
from core.plugin_loader        import discover_plugins
from core                      import undo as undo_stack
from core                      import confirm as confirm_gate
from core                      import audio_devices
from core                      import activity as _activity   # noqa: F401
from core.action_loader        import discover_actions
from core.barge_in            import BargeInDetector
from core.echo                 import EchoGuard
from core.viseme               import VisemeStream
from core.vad                  import VADDetector
from core.sentence_splitter    import split_sentences
from core.sentence_tts         import SentenceTTSPlayer
from memory.config_manager import get_vad
from core.wake_word            import (
    WakeWordDetector, is_ready as wake_is_ready, install_and_download as wake_install,
)

# Lazy-load: hindari import cv2 + mediapipe saat startup (berat di Windows).
VisionWatcher = None
VisionWatchConfig = None

from core.session_memory import LongTermSessionMemory
from core.device_optimizer import DeviceOptimizer


class _VisionWatchOff:
    """Pengganti VisionWatcher saat opencv-python belum terpasang."""

    enabled = False
    person_present = False
    _loop = None

    def start(self, loop=None) -> bool:
        return False

    def stop(self) -> None:
        pass

    def suspend(self) -> None:
        pass

    def resume(self) -> None:
        pass

    async def stream_loop(self, get_session) -> None:
        await asyncio.Event().wait()

WAKE_SLEEP_TIMEOUT = 120.0   # seconds (2 minutes)


class _TkBridge:
    "Jembatan Tkinter untuk DeviceOptimizer."

    "`ui.root` milik UI ini adalah shim di atas QApplication, jadi ia tidak "
    "punya `after` dan bukan `tk.Tk`. Optimizer butuh keduanya: timer untuk "
    "memantau RAM / Slate Mode, dan induk `tk.Tk` untuk Touch Dock. Kelas ini "
    "menjalankan satu root Tk tersembunyi di thread-nya sendiri dan meneruskan "
    "`after` dari thread mana pun ke thread itu lewat antrean."

    def __init__(self) -> None:
        self.root = None
        self._queue: queue.Queue = queue.Queue()
        self._ready = threading.Event()
        threading.Thread(target=self._run, name="tk-bridge", daemon=True).start()
        self._ready.wait(5.0)

    def _run(self) -> None:
        try:
            import tkinter as tk
            root = tk.Tk()
            root.withdraw()
            root.title("AMI touch bridge")
        except Exception as e:
            print(f"[TouchDock] Tk unavailable: {e}")
            self._ready.set()
            return
        self.root = root
        self._ready.set()
        try:
            root.after(30, self._pump)
            root.mainloop()
        except Exception as e:
            print(f"[TouchDock] Tk loop stopped: {e}")

    def _pump(self) -> None:
        while True:
            try:
                fn, a, kw = self._queue.get_nowait()
            except queue.Empty:
                break
            try:
                fn(*a, **kw)
            except Exception as e:
                print(f"[TouchDock] job failed: {e}")
        if self.root is not None:
            try:
                self.root.after(30, self._pump)
            except Exception:
                pass

    def after(self, _ms, fn, *a, **kw) -> None:
        "Seperti `tk.Tk.after`, tetapi aman dipanggil dari thread mana pun."
        if self.root is None:
            return
        self._queue.put((fn, a, kw))

    def after_cancel(self, _job=None) -> None:
        "Antrean ini tidak menyimpan id job; tick optimizer berhenti sendiri."
        pass

def get_base_dir():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent

BASE_DIR        = get_base_dir()
API_CONFIG_PATH = BASE_DIR / "config" / "api_keys.json"
PROMPT_PATH     = BASE_DIR / "core" / "prompt.txt"
LIVE_MODEL          = "models/gemini-3.1-flash-live-preview"
CHANNELS            = 1
SEND_SAMPLE_RATE    = 16000 
RECEIVE_SAMPLE_RATE = 24000
CHUNK_SIZE          = 1024

_LEVEL_FLOOR = 60.0
_LEVEL_FULL  = 2600.0


def _pcm_level(samples) -> float:
    try:
        x = np.asarray(samples, dtype=np.float32)
        if x.size == 0:
            return 0.0
        rms = float(np.sqrt(np.mean(x * x)))
    except Exception:
        return 0.0
    if rms <= _LEVEL_FLOOR:
        return 0.0
    return min(1.0, (rms - _LEVEL_FLOOR) / (_LEVEL_FULL - _LEVEL_FLOOR))


_TAIL_MARGIN = 0.12
_STALL_LIMIT = 30.0

_VIS_WIN = 1024
_VIS_HOP = 480

_FIRST_SOUND = CHUNK_SIZE / RECEIVE_SAMPLE_RATE
_CURSOR_SLACK = 0.15


def _pcm_visemes(samples, sr: int = 24000):
    try:
        x = np.asarray(samples, dtype=np.float32)
        if x.size < _VIS_WIN:
            return []
        win = np.hanning(_VIS_WIN).astype(np.float32)
        freqs = np.fft.rfftfreq(_VIS_WIN, 1.0 / sr)
        b_f1_lo = (freqs >= 150) & (freqs < 450)
        b_f1_hi = (freqs >= 450) & (freqs < 1100)
        b_f2_bk = (freqs >= 600) & (freqs < 1300)
        b_f2_fr = (freqs >= 1700) & (freqs < 3200)
        b_hiss = (freqs >= 3800) & (freqs < 8000)

        out = []
        for start in range(0, x.size, _VIS_HOP):
            level = _pcm_level(x[start:start + _VIS_HOP])
            seg = x[start:start + _VIS_WIN]
            if seg.size < _VIS_WIN:
                seg = np.concatenate([seg, np.zeros(_VIS_WIN - seg.size,
                                                    dtype=np.float32)])
            if level <= 0.0:
                out.append((0.0, 0.0, 0.0))
                continue
            mag = np.abs(np.fft.rfft((seg - seg.mean()) * win))
            f1l, f1h = float(mag[b_f1_lo].sum()), float(mag[b_f1_hi].sum())
            f2b, f2f = float(mag[b_f2_bk].sum()), float(mag[b_f2_fr].sum())
            hiss = float(mag[b_hiss].sum())

            openness = f1h / (f1l + f1h + 1e-6)
            width = (f2f - f2b) / (f2f + f2b + 1e-6)
            width *= (1.0 - openness) ** 0.8
            h = hiss / (f1l + f1h + f2b + f2f + hiss + 1e-6)
            openness *= 1.0 - 0.65 * min(1.0, h * 2.5)
            out.append((level,
                        float(min(1.0, max(0.0, openness))),
                        float(min(1.0, max(-1.0, width)))))
        return out
    except Exception:
        return []


def _describe_tools(declarations) -> str:
    """Indeks nama tool saja — deskripsi penuh sudah sampai lewat JSON `tools`,
    jadi mengulanginya di prompt cuma membakar token dan memotong kalimat."""
    names = []
    for d in declarations or ():
        try:
            name = d.get("name") if isinstance(d, dict) else getattr(d, "name", None)
        except Exception:
            continue
        if name and name not in names:
            names.append(str(name))
    if not names:
        return "- (no tools registered)"
    names.sort()
    return ("Its name is enough — read the full description and parameter list "
            "from the tool schema you were given:\n- " + "\n- ".join(names))


def _describe_limits(has_vision: bool, has_mic: bool,
                     vision_watch_active: bool = False,
                     long_memory_block: str = "") -> str:
    out = []
    if long_memory_block:
        out.append(
            "- Memory carried over from earlier sessions (facts you saved "
            "yourself, plus follow-ups still open):")
        out.append(long_memory_block.strip())
    out += [
        "- Anything not listed above is outside your reach. Say so in one clause "
        "and offer the nearest thing you can actually do — never mime an action "
        "you cannot take, and never report a result you did not get.",
        "- You act on this machine only. You cannot reach the user's other "
        "devices, accounts or hardware except through the tools listed above.",
        "- You remember what is in the memory block and what has been said this "
        "session. Anything else you were told before is gone unless it was saved.",
    ]
    try:
        from core import platform_support
        out.extend(platform_support.describe_for_model(platform_support.detect()))
    except Exception as _e:
        print(f"[Limits] platform capabilities unavailable: {_e}")

    if vision_watch_active:
        out.append(
            "- Continuous camera watching is ON: a low-rate live view reaches "
            "you by itself and local gestures work (open palm = stop, thumbs "
            "up = confirm), so you notice someone arriving, leaving or a "
            "gesture without any vision tool. Screen frames stay one-shot.")
    elif has_vision:
        out.append(
            "- Your sight is not continuous. You see nothing until you call a "
            "vision tool, and then only that single frame at that moment — you "
            "cannot watch, monitor or notice something changing on screen.")
    else:
        out.append("- You have no sight at all in this build.")
    if has_mic:
        out.append(
            "- You hear nothing while the microphone is muted, and you cannot "
            "unmute it yourself.")
    return "\n".join(out)


def _render_prompt(template: str, values: dict) -> str:
    out = template or ""
    for key, val in values.items():
        out = out.replace("{" + key + "}", str(val))
    return out


def _get_api_key() -> str:
    from memory.config_manager import get_gemini_key
    key = get_gemini_key()
    if key:
        return key
    with open(API_CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)["gemini_api_key"]


def _safe_api_key():
    try:
        return _get_api_key() or None
    except Exception:
        return None


def _gemini_usable() -> bool:
    try:
        from memory.config_manager import get_gemini_key, load_api_keys
        cfg = load_api_keys()
        key = get_gemini_key()
    except Exception:
        return False
    return bool(key) and not cfg.get("local_only")


def _load_system_prompt() -> str:
    try:
        return PROMPT_PATH.read_text(encoding="utf-8")
    except Exception:
        return (
            "You are Latoel Nexus, a personal AI assistant. "
            "Be concise, direct, and always use the provided tools to complete tasks. "
            "Never simulate or guess results — always call the appropriate tool."
        )

_CTRL_RE = re.compile(r"<ctrl\d+>", re.IGNORECASE)

# Rentang aksara non-Latin. Tidak lagi dipakai untuk membuang transkrip,
# hanya sebagai rujukan saat perlu membedakan skrip.
_NON_LATIN_RE = re.compile(
    r"[\u0400-\u04FF"
    r"\u0600-\u06FF"
    r"\u1100-\u11FF"
    r"\u3040-\u30FF"
    r"\u3130-\u318F"
    r"\u4E00-\u9FFF"
    r"\uAC00-\uD7AF]+"
)

# Sampah yang benar-benar boleh dibuang: U+FFFD (glyph rusak), BOM, dan
# noncharacter Unicode. Aksara asing sendiri tidak termasuk — dulu seluruh
# transkrip non-Latin dibuang dan perintah Arab/Mandarin hilang dari log,
# memori, serta riwayat.
_STRAY_GLYPH_RE = re.compile(r"[\ufffd\ufeff\ufffe\uffff\ufdd0-\ufdef]")

# Batas panjang satu hasil tool sebelum masuk konteks model. web_search dan
# file_processor bisa mengembalikan puluhan ribu karakter dan membanjiri
# context window; sisanya dipotong dengan catatan supaya model bisa menyempit.
RESULT_CAP = 4000

# ── Mini-loop jalur Live ─────────────────────────────────────────────────────
# Satu tugas boleh berjalan beberapa langkah berurutan, tetapi tidak tanpa
# batas: maksimal 4 langkah atau 20 detik. Lewat dari itu, sisanya diserahkan
# ke mesin tugas latar (core/tasks) dan pengguna diberi tahu, bukan dibiarkan
# menunggu satu turn yang makin panjang.
LOOP_MAX_STEPS = 4
LOOP_MAX_SECONDS = 20.0

# Tool yang butuh internet. Saat benar-benar offline ditandai tidak tersedia
# dengan kalimat Suroboyoan yang jelas; tool lokal tetap jalan penuh.
NET_TOOLS = frozenset({
    "web_search", "browser_control", "deep_research", "weather_report",
    "youtube_video", "send_message", "game_updater",
})


class _MiniLoop:
    """Checkpoint satu tugas: langkah, waktu, dan hasil tiap langkah.

    `tick` dipanggil sebelum sebuah tool dijalankan dan `note` sesudahnya.
    Verifikasi sengaja dilakukan per langkah, jadi kegagalan tengah rangkaian
    terlihat dan bisa dipulihkan alih-alih tenggelam di kalimat terakhir.
    """

    def __init__(self):
        self.start()

    def start(self) -> None:
        self.steps = 0
        self.started = time.monotonic()
        self.estimated = 0.0
        self.checkpoints: list[dict] = []
        self.escalated = False
        self.last_failed = ""

    def estimate(self, name: str, args: dict | None = None) -> float:
        """Perkiraan durasi tool dalam detik (bukan waktu yang sudah terpakai).

        Nilai eksplisit dari model/configuration selalu menang. Default konservatif
        dipakai supaya rangkaian tool jaringan tidak menumpuk diam-diam.
        """
        args = args if isinstance(args, dict) else {}
        for key in ("estimated_seconds", "duration_seconds", "timeout_seconds"):
            try:
                value = float(args.get(key) or 0)
                if value > 0:
                    return min(300.0, value)
            except (TypeError, ValueError):
                pass
        try:
            minutes = float(args.get("minutes") or 0)
            if minutes > 0:
                return min(300.0, minutes * 60.0)
        except (TypeError, ValueError):
            pass
        return {
            "web_search": 8.0, "browser_control": 10.0,
            "deep_research": 30.0, "pencari_isi_dokumen": 12.0,
            "file_processor": 8.0, "dev_agent": 20.0,
        }.get(name, 1.0)

    def tick(self, name: str = "", args: dict | None = None) -> tuple[int, float, bool]:
        now = time.monotonic()
        if self.steps == 0:
            self.started = now
        self.steps += 1
        self.estimated += self.estimate(name, args)
        elapsed = now - self.started
        return (self.steps, self.estimated,
                self.steps > LOOP_MAX_STEPS
                or self.estimated > LOOP_MAX_SECONDS
                or elapsed > LOOP_MAX_SECONDS)

    def note(self, name: str, ok: bool, result: str = "") -> None:
        self.checkpoints.append({
            "step": self.steps,
            "tool": name,
            "ok": bool(ok),
            "result": str(result or "")[:500],
        })
        if not ok:
            self.last_failed = name

    def summary(self) -> str:
        parts = []
        for cp in self.checkpoints:
            state = "ok" if cp.get("ok") else "gagal"
            detail = str(cp.get("result") or "").replace("\n", " ")[:120]
            parts.append(f"{cp.get('step')}.{cp.get('tool')}:{state}"
                         + (f" ({detail})" if detail else ""))
        return "; ".join(parts)


_FAIL_MARKERS = (
    "gagal", "failed", "unknown tool", "not found", "no results",
    "error", "ora onok", "could not", "cannot", "tidak ditemukan",
)


def _step_ok(result: str) -> bool:
    """Apakah hasil satu langkah terlihat berhasil?

    `core.outcome` memberi status terstruktur (`status=done/failed/...`),
    sedangkan tool lama sometimes hanya mengembalikan kalimat biasa. Dua bentuk
    itu sama-sama diperiksa supaya checkpoint tidak salah-benar sukses.
    """
    head = (result or "").strip()[:300].lower()
    if not head:
        return False
    if any(marker in head for marker in (
            "status=failed", "status=unverified", "status=ask",
            "status=started")):
        return False
    return not head.startswith(_FAIL_MARKERS)

class _LocalWhisperSTT:
    """Adapter `core.stt.WhisperSTT` ke kontrak pipeline async.

    Model Whisper dimuat malas di worker thread. Dengan begitu kernel suara
    lokal tetap bisa dipakai sebagai cadangan tanpa memperlambat event loop.
    """

    def __init__(self, model_name: str = "base"):
        self.model_name = model_name
        self.detected_language = ""
        self._engine = None

    async def _load(self):
        if self._engine is None:
            def _make():
                from core.stt import WhisperSTT
                return WhisperSTT(model_name=self.model_name)
            self._engine = await asyncio.to_thread(_make)
        return self._engine

    async def transcribe(self, pcm: bytes, sample_rate: int = 16000) -> str:
        if not pcm:
            return ""
        engine = await self._load()
        samples = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768.0
        if sample_rate != 16000:
            count = int(round(len(samples) * 16000 / sample_rate))
            samples = np.interp(
                np.linspace(0, len(samples) - 1, count),
                np.arange(len(samples)), samples).astype(np.float32)
        return await asyncio.to_thread(engine.transcribe, samples)


_REPEAT_MIN = 12


def _is_repeat_chunk(txt: str, buf: list) -> bool:
    if len(txt) < _REPEAT_MIN:
        return bool(buf) and txt == buf[-1]
    joined = " ".join(buf)
    return txt in joined


def _clean_transcript(text: str) -> str:
    text = _CTRL_RE.sub("", text)
    text = re.sub(r"[\x00-\x08\x0b-\x1f]", "", text)
    return text.strip()


_NON_LATIN_NOISE_RE = re.compile(
    r"[\u0400-\u052F\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF"
    r"\u0E00-\u0E7F\u1100-\u11FF\u3040-\u30FF\u3130-\u318F"
    r"\u3400-\u4DBF\u4E00-\u9FFF\uAC00-\uD7AF\uF900-\uFAFF"
    r"\uFB50-\uFDFF\uFE70-\uFEFF]+"
)


def _clean_user_transcript(text: str) -> str:
    """Buang karakter rusak dan salah-deteksi aksara asing (Mandarin/Arab/dll.)."""
    cleaned = _clean_transcript(text)
    if not cleaned:
        return ""
    cleaned = _STRAY_GLYPH_RE.sub("", cleaned)
    cleaned = _NON_LATIN_NOISE_RE.sub("", cleaned)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    return cleaned.strip()


TOOL_DECLARATIONS = [
    {
        "name": "system_status",
        "description": (
            "Returns real-time system metrics: CPU usage percent, RAM used/total, "
            "disk usage of the system drive, and the 5 application processes using "
            "the most RAM right now, plus GPU load, CPU temperature, uptime and "
            "process count when available. Use when the user asks about computer "
            "performance, temperature, memory, disk space, or which apps are heavy."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {},
        }
    },
    {
        "name": "screen_process",
        "description": (
            "Captures the screen or webcam image and lets you analyze it. "
            "MUST be called when user asks what is on screen, what you see, "
            "look at camera, analyze my screen, etc. "
            "You have NO visual ability without this tool. "
            "After the image is captured it is sent directly to you — describe what you see and answer the user's question. "
            "When the user says 'this window', 'layar ini' or 'jendela ini', send region='active_window'. "
            "When using camera: the live view stays open until user says close it or calls close_camera."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "angle": {"type": "STRING", "description": "'screen' to capture display, 'camera' for webcam. Default: 'screen'"},
                "region": {
                    "type": "STRING",
                    "description": (
                        "'active_window' (only the window in front — use whenever the user "
                        "points at 'this window'/'jendela ini'), 'full' (whole display, default) "
                        "or 'crop' (central area, tighter detail)."
                    )
                },
                "zoom": {
                    "type": "NUMBER",
                    "description": "1.0-4.0 magnification of the captured area, default 1.0. Raise it for small text."
                },
                "text":  {"type": "STRING", "description": "The question or instruction about the captured image"}
            },
            "required": ["text"]
        }
    },
    {
        "name": "close_camera",
        "description": (
            "Closes the live camera view shown on screen. "
            "Call when the user says (in ANY language): close camera, stop camera, "
            "turn off camera, that's creepy, etc."
        ),
        "parameters": {"type": "OBJECT", "properties": {}, "required": []}
    },
    {
        "name": "manage_monitor",
        "description": (
            "Add, remove, or list background monitoring topics. "
            "Latoel Nexus checks these topics once a day and alerts the user when there is a new development. "
            "Use 'add' when the user says 'monitor X', 'track X', 'follow X'. "
            "Use 'remove' when the user says 'stop monitoring X'. "
            "Use 'list' when the user asks what is being monitored. "
            "Do NOT add crypto, financial, or trading topics."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {
                    "type":        "STRING",
                    "description": "add | remove | list",
                },
                "topic": {
                    "type":        "STRING",
                    "description": "Topic to monitor or stop monitoring (e.g. 'space exploration', 'AI news')",
                },
            },
            "required": ["action"],
        },
    },
    {
        "name": "shutdown_latoel",
        "description": (
            "Shuts the assistant's program down completely - it closes at once. "
            "Only when the user explicitly asks to quit, close, exit or turn off "
            "the assistant itself ('shut down', 'close Latoel', 'exit'), in any "
            "language. NOT for thanks, 'that's all', 'bye', 'see you' or the end "
            "of a topic: then just answer briefly - the assistant stays on."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {},
        }
    },
    {
        "name": "save_memory",
        "description": (
            "Save an important personal fact about the user to long-term memory. "
            "Call this silently whenever the user STATES something about themselves "
            "or their life worth remembering: name, age, city, job, preferences, hobbies, "
            "relationships, projects, or future plans. A question they ask or a task they "
            "give is not such a fact, and neither is the conversation itself - a greeting, "
            "what was just asked, how it went. "
            "Do NOT call for: weather, reminders, searches, or one-time commands. "
            "Do NOT announce that you are saving — just call it silently. "
            "Values must be in English regardless of the conversation language."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "category": {
                    "type": "STRING",
                    "description": (
                        "identity — name, age, birthday, city, job, language, nationality | "
                        "preferences — favorite food/color/music/film/game/sport, hobbies | "
                        "projects — active projects, goals, things being built | "
                        "relationships — friends, family, partner, colleagues | "
                        "wishes — future plans, things to buy, travel dreams | "
                        "notes — habits, schedule, anything else worth remembering"
                    )
                },
                "key":   {"type": "STRING", "description": "Short snake_case key (e.g. name, favorite_food, sister_name)"},
                "value": {"type": "STRING", "description": "Concise value in English (e.g. Fatih, pizza, older sister)"},
            },
            "required": ["category", "key", "value"]
        }
    },
    {
        "name": "recall_memory",
        "description": (
            "Look up a fact you have stored about the user but which is NOT in "
            "the memory block of your system prompt. "
            "The prompt lists the keys it did not have room for under "
            "'[ALSO REMEMBERED]' — if the user asks about anything named there, "
            "call this FIRST. "
            "Also call it before saying you do not know something personal, and "
            "when the user asks what you remember about them (pass a broad word or "
            "a category to list everything). "
            "This is a local file search: it is instant and costs nothing. "
            "It also searches the permanent long-term memory of past sessions: "
            "use it for questions about earlier sessions, old notes or yesterday progress."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "query": {
                    "type": "STRING",
                    "description": (
                        "Optional keyword to search for — a name, a topic, a "
                        "category (e.g. 'ayse', 'coffee', 'projects'). "
                        "Omit it or leave it empty to list everything stored, "
                        "newest first."
                    ),
                },
            },
            "required": [],
        },
    },
    {
        "name": "remember_fact",
        "description": (
            "Simpan catatan permanen lintas sesi ke memori jangka panjang "
            "berbasis SQLite. Panggil saat user minta mencatat atau mengingat "
            "sesuatu secara permanen: nomor surat, tenggat, lokasi berkas, "
            "keputusan rapat, atau tugas yang masih menggantung. "
            "Jangan panggil untuk basa-basi atau hal yang cuma berlaku sekali."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "content": {"type": "STRING", "description": "Fakta ringkas yang wajib diingat, satu kalimat utuh"},
                "category": {"type": "STRING", "description": "kedinasan | usaha | tugas | umum"},
                "importance": {"type": "INTEGER", "description": "1-5; makin tinggi makin sering diingat. Default 4"},
            },
            "required": ["content"],
        },
    },
    {
        "name": "forget_memory",
        "description": (
            "Hapus catatan memori permanen yang cocok dengan kata kunci. "
            "Panggil saat user bilang lupakan, hapus catatan itu, atau "
            "menyatakan sebuah catatan lama sudah tidak berlaku lagi. "
            "Bila kata kunci cocok dengan lebih dari satu catatan, tool hanya "
            "mengembalikan pratinjau dan belum menghapus apa pun — bacakan "
            "singkat, lalu panggil lagi dengan kata kunci yang lebih sempit "
            "setelah user memilih."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "query": {"type": "STRING", "description": "Kata kunci catatan yang mau dihapus"},
            },
            "required": ["query"],
        },
    },
    {
        "name": "undo",
        "description": (
            "Reverse the last change YOU made to this computer — a file you "
            "moved, renamed, created or wrote, or a setting you changed such as "
            "volume, brightness, dark mode or WiFi. "
            "Call this whenever the user says undo, revert, take it back, put it "
            "back, cancel that, or tells you that you did the wrong thing, in ANY "
            "language. "
            "Use action='list' when they ask what can be undone. "
            "This only covers your own actions — it is not the Ctrl+Z of whatever "
            "application is on screen (that is computer_settings with action 'undo')."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "action": {
                    "type": "STRING",
                    "description": "undo (default) — reverse the last change | list — show what can be undone",
                },
            },
            "required": [],
        },
    },
    {
        "name": "vision_watch",
        "description": (
            "Turns the continuous camera watcher on or off. While it is on you "
            "keep receiving a low-rate live camera stream by yourself (no extra "
            "calls needed), the assistant wakes up when the user sits down and "
            "sleeps when the desk is left, and local hand gestures work: open "
            "palm = stop/interrupt, thumbs up = confirm. Use it when the user "
            "says watch me, keep an eye on the camera, monitor whether I am "
            "here, or wants to stop/start that watching. The camera is released "
            "automatically while screen_process uses it."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "enabled": {
                    "type": "BOOLEAN",
                    "description": "true to start watching the camera continuously, false to stop it",
                },
            },
            "required": ["enabled"],
        },
    },
    {
        "name": "optimize_memory",
        "description": (
            "Bersihkan RAM: jalankan pengumpul sampah Python dan kosongkan "
            "working set proses yang tidak aktif lewat Windows API, lalu "
            "kembalikan selisih RAM sistem sebelum dan sesudah pembersihan. "
            "Panggil saat user minta membersihkan RAM, meringankan laptop, "
            "atau menyebut aplikasi terasa berat. Tidak perlu parameter."
        ),
        "parameters": {"type": "OBJECT", "properties": {}, "required": []},
    },
    {
        "name": "tablet_mode",
        "description": (
            "Tampilkan atau sembunyikan bilah tombol besar layar sentuh "
            "(Touch Dock) untuk perangkat mode tablet. Panggil saat user "
            "minta mode tablet dinyalakan atau dimatikan."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "enabled": {"type": "BOOLEAN", "description": "true untuk menyalakan, false untuk mematikan mode tablet"},
            },
            "required": ["enabled"],
        },
    },
]

class _ReconnectSignal(Exception):
    def __init__(self, keep_context: bool = True):
        super().__init__()
        self.keep_context = keep_context


def _is_reconnect_signal(exc: BaseException) -> bool:
    if isinstance(exc, _ReconnectSignal):
        return True
    if isinstance(exc, BaseExceptionGroup):
        return any(_is_reconnect_signal(sub) for sub in exc.exceptions)
    return False


def _keep_context_of(exc: BaseException) -> bool:
    if isinstance(exc, _ReconnectSignal):
        return getattr(exc, "keep_context", True)
    if isinstance(exc, BaseExceptionGroup):
        for sub in exc.exceptions:
            if _is_reconnect_signal(sub):
                return _keep_context_of(sub)
    return True


class JarvisLive:
    def __init__(self, ui: JarvisUI):
        self._platform_notes_shown = False
        self.ui             = ui
        self._asst_name     = "AMI"
        self.session              = None
        self.audio_in_queue       = None
        self.out_queue            = None
        self._loop                = None
        self._is_speaking         = False
        self._speaking_lock       = threading.Lock()
        self._phone_active        = False
        self._pending_vision       = None
        self._vision_cam_active    = False
        self._vision_close_pending = False
        self._vision_last_time     = 0.0
        self._vision_busy          = False
        self._interrupted          = False
        self._engine_caps          = None
        self._tool_loop            = _MiniLoop()
        self._last_user_text       = ""
        self._offline_mode         = False
        self._force_local          = False
        self._offline_parts        = None
        self._stalls               = 0
        self._live_failures        = 0
        self._engine               = None
        self._rx_deadline          = None
        self._visemes              = VisemeStream()
        self._last_out_logged      = ""
        self._ptt_enabled          = False
        self._ptt_held             = False
        self._ptt                  = None
        self._out_level            = 0.0
        self._echo                 = EchoGuard()
        self._out_latency          = 0.20
        self._tail_until           = 0.0
        self._play_cursor          = 0.0
        self._barge_in             = BargeInDetector.from_config()
        self._vad                  = VADDetector.from_config()
        _boot_cfg = load_api_keys()
        self._sentence_tts         = None
        self._sentence_tts_enabled = bool(_boot_cfg.get("local_tts_enabled", False))
        self._sentence_tts_cfg     = {
            "tts_engine": str(_boot_cfg.get("tts_engine", "edgetts")),
            "tts_voice": str(_boot_cfg.get("tts_voice", "en-US-GuyNeural")),
            "tts_speed": float(_boot_cfg.get("tts_speed", 1.0) or 1.0),
        }
        self._last_sentence_count = 0
        self._play_stream          = None
        self._play_epoch           = 0
        self._play_aborted         = False
        self.ui.on_push_to_talk   = self.set_push_to_talk
        self.ui.ptt_hold          = self._on_ptt
        self.ui.on_text_command   = self._on_text_command
        self.ui.on_remote_clicked = self._make_remote_key
        self.ui.on_interrupt      = self.interrupt
        self.ui.on_voice_change   = self._on_voice_change
        self.ui.on_audio_device_change = self._on_audio_device_change
        self._reconnect_event: asyncio.Event | None = None
        self._reconnect_keep = True

        self._resume_handle: str | None = None
        self._turn_done_event: asyncio.Event | None = None
        self._dashboard     = None
        self._briefing_sent    = False
        self._sys_monitor      = SystemMonitor()
        self._proactive        = ProactiveEngine()
        self._last_user_speech = time.monotonic()
        self._session_log: list[str] = []
        self._long_memory     = LongTermSessionMemory()
        self._tk             = _TkBridge()
        self._optimizer      = DeviceOptimizer(
            ui_ref=self._tk,
            on_toggle_mic=self.toggle_mute,
            on_stop_speech=self.interrupt,
            on_toggle_camera=self._toggle_vision_watch_ui,
            on_toggle_sleep=self._toggle_sleep_wake_ui,
            logger=lambda m: self.ui.write_log(f"SYS: {m}"),
        )

        if VisionWatcher is not None:
            try:
                self._vision_watch = VisionWatcher(
                    on_presence_enter=self._on_cam_presence_enter,
                    on_presence_leave=self._on_cam_presence_leave,
                    on_stop_gesture=self._on_cam_stop_gesture,
                    on_confirm_gesture=self._on_cam_confirm_gesture,
                    logger=lambda m: print(f"[VisionWatch] {m}"),
                    config=VisionWatchConfig(),
                )
            except Exception as e:
                print(f"[VisionWatch] ⚠ Could not start the watcher: {e}")
                self._vision_watch = _VisionWatchOff()
        else:
            self._vision_watch = _VisionWatchOff()

        self._enhanced_live = True
        self._tuned_live    = True
        # SDK/API versi lama menolak `behavior`/`scheduling` pada deklarasi
        # tool. Selama masih diterima kita kirim; kalau ditolak, sekali saja
        # kita jatuh ke deklarasi telanjang dan tetap tersambung.
        self._tool_behavior_ok = True

        _base_dir = Path(__file__).resolve().parent
        _inline_names = {t["name"] for t in TOOL_DECLARATIONS}

        self._action_registry = discover_actions(
            actions_dir=_base_dir / "actions",
            reserved_names=_inline_names,
            logger=lambda msg: print(f"[Actions] {msg}"),
        )

        _core_names = _inline_names | self._action_registry.names()
        self._plugins_core_names = _core_names
        self._plugins_base_dir = _base_dir
        try:
            from core.plugin_packages import user_plugins_dir as _user_plugins_dir
            _user_dir = _user_plugins_dir()
        except Exception:
            _user_dir = _base_dir / "user_plugins"
        self._plugin_registry = discover_plugins(
            plugins_dir=_base_dir / "plugins",
            core_tool_names=_core_names,
            logger=lambda msg: print(f"[Plugins] {msg}"),
            notify=lambda msg: self.ui.write_log(f"SYS: {msg}"),
            user_plugins_dir=_user_dir,
        )
        self.ui.get_plugins = self._plugin_registry.list_for_ui
        self.ui.get_plugin_settings = self._plugin_registry.settings_schemas
        self.ui.reload_plugins = self._reload_plugins
        self.ui.request_say = self.plugin_say

        self.ui.tool_catalog = self._tool_catalog
        self.ui.run_tool     = self._run_tool_for_plugin

        try:
            from core.tasks import desktop as _tasks_desktop
            _tasks_desktop.attach(self.ui)
        except Exception as e:
            print(f"[Tasks] background tasks unavailable: {e}")

        self._routines = None
        try:
            from core.routines import desktop as _routines_desktop
            self._routines = _routines_desktop.attach(_routines_desktop.CallbackHost(
                ready=self._routine_ready,
                idle_seconds=lambda: time.monotonic() - self._last_user_speech,
                say=self._routine_say,
                prompt=self.plugin_say,
                builtin=self._routine_builtin,
                log=self.ui.write_log,
            ))
        except Exception as e:
            print(f"[Routines] unavailable, using the fixed schedules: {e}")

        inputlock.attach(self.ui, can_speak=lambda: bool(getattr(self, "session", None)
                                                         and getattr(self, "_loop", None)))
        inputlock.on_release(self._after_unlock)

        self._wake_enabled     = get_wake_word_enabled()
        self._awake            = not self._wake_enabled
        self._wake_detector: WakeWordDetector | None = None
        self._wake_sleep_timeout = WAKE_SLEEP_TIMEOUT

        if get_push_to_talk_enabled():
            try:
                self.set_push_to_talk(True)
            except Exception as e:
                print(f"[NEXUS] ⚠ Push-to-talk unavailable: {e}")
        self.ui.wake_is_ready    = wake_is_ready
        self.ui.wake_get_state   = self._wake_state
        self.ui.on_wake_toggle   = self._ui_wake_toggle
        self.ui.on_wake_manual   = self._ui_wake_manual
        self.ui.on_wake_install  = self._ui_wake_install

        # ── WhatsApp Bridge: important lines into the activity log ───────────
        # The GUI panel/tray get every filtered line via MainWindow's own
        # subscription; here only the lines worth interrupting the stream for
        # (errors, connect/QR events) reach write_log. Noise like
        # status@broadcast is already dropped by the manager's filter.
        try:
            from core import bridge_manager

            def _bridge_line(line: str, important: bool) -> None:
                if important:
                    low = line.lower()
                    tag = "ERR" if any(k in low for k in
                                       ("error", "panic", "fatal", "failed")) else "SYS"
                    self.ui.write_log(f"{tag}: [WA-Bridge] {line}")

            def _bridge_status(status: str, detail: str) -> None:
                self.ui.write_log(
                    f"SYS: [WA-Bridge] {status}" + (f" — {detail}" if detail else ""))
                if status == "PERLU SCAN QR":
                    # A broken / out-of-sync WhatsApp session needs a human
                    # with a phone. Say exactly where the scan window lives;
                    # the manager holds auto-restart until the scan is done.
                    self.ui.write_log(
                        "SYS: [WA-Bridge] Sesi WhatsApp perlu scan QR ulang — "
                        "buka ATUR → TAMPILKAN JENDELA / QR BRIDGE (atau menu "
                        "tray → Tampilkan QR Bridge), pindai dengan WhatsApp → "
                        "Perangkat tertaut, lalu sembunyikan kembali ke latar "
                        "belakang. Auto-restart ditahan selama menunggu scan.")

            bridge_manager.manager().subscribe(
                on_line=_bridge_line, on_status=_bridge_status)
        except Exception as e:
            print(f"[WA-Bridge] manager unavailable: {e}")

    # ── Wake word: state machine ─────────────────────────────────────────────

    def _wake_state(self) -> dict:
        ready = bool(self._wake_detector and self._wake_detector.ready) or wake_is_ready()
        return {"enabled": self._wake_enabled, "awake": self._awake, "ready": ready}

    def _ensure_wake_detector(self) -> bool:
        if self._wake_detector is None:
            self._wake_detector = WakeWordDetector(
                on_detect=self._on_wake_detected,
                logger=lambda m: print(f"[Wake] {m}"),
                notify=lambda m: self.ui.write_log(f"SYS: {m}"),
            )
        if not self._wake_detector.ready:
            return self._wake_detector.start()
        return True

    def _on_wake_detected(self) -> None:
        self.wake(reason="kata panggilan")

    def toggle_mute(self) -> None:
        "Touch Dock: bisukan atau aktifkan mikrofon lewat UI."
        try:
            self.ui.muted = not self.ui.muted
        except Exception as e:
            print(f"[TouchDock] mute toggle failed: {e}")

    def _toggle_vision_watch_ui(self) -> None:
        "Touch Dock: nyalakan atau matikan pemantau kamera, lalu sambung ulang."
        try:
            if self._vision_watch.enabled:
                self._vision_watch.stop()
                self.ui.write_log("SYS: Pemantau kamera dimatikan dari Touch Dock.")
            else:
                if not self._vision_watch.start():
                    self.ui.write_log("SYS: Kamera tidak bisa dinyalakan di mesin ini.")
                    return
                self.ui.write_log("SYS: Pemantau kamera dinyalakan dari Touch Dock.")
            self.request_reconnect(keep_context=True, reason="kamera touch dock")
        except Exception as e:
            self.ui.write_log(f"ERR: Gagal mengubah pemantau kamera - {e}")

    def _toggle_sleep_wake_ui(self) -> None:
        "Touch Dock: tidurkan atau bangunkan asisten."
        try:
            if self._awake:
                self.sleep(reason="touch dock")
            else:
                self.wake(reason="touch dock")
        except Exception as e:
            print(f"[TouchDock] sleep/wake failed: {e}")

    def wake(self, reason: str = "kata panggilan") -> None:
        if self._awake:
            return
        self._awake = True
        self._last_user_speech = time.monotonic()
        if not self.ui.muted:
            self.ui.set_state("LISTENING")
        self.ui.write_log(f"SYS: Bangun — {reason}.")

    def sleep(self, reason: str = "waktu habis") -> None:
        if not self._awake:
            return
        try:
            self._long_memory.flush_session(api_key=_safe_api_key() if _gemini_usable() else None, blocking=False)
        except Exception as e:
            print(f"[Memory] flush on sleep failed: {e}")
        try:
            if self._tk.root is not None:
                self._tk.after(0, self._optimizer.optimize_ram, "auto-sleep", True)
            else:
                self._optimizer.optimize_ram(reason="auto-sleep", silent=True)
        except Exception as e:
            print(f"[Optimizer] auto-sleep failed: {e}")
        self._awake = False
        detector = getattr(self, "_wake_detector", None)
        if detector is not None:
            detector.reset()
        self.set_speaking(False)
        self.ui.set_state("SLEEPING")
        self.ui.write_log(f"SYS: Tidur — {reason}. Ucapkan 'Hey Jarvis' untuk membangunkan saya.")

    # ── Camera watchdog callbacks (worker thread → hand off) ─────────────────

    def _on_cam_presence_enter(self) -> None:
        try:
            if self._wake_enabled and not self._awake:
                self.wake(reason="Anda baru duduk")
            if not self.session:
                return
            self.plugin_say(
                "[CAMERA WATCH] The user just sat down in front of the camera. "
                "Greet them warmly in one short sentence in natural Bahasa Indonesia "
                "(e.g. 'Halo, ada yang bisa saya bantu?'), without calling "
                "any tool."
            )
        except Exception as e:
            print(f"[VisionWatch] presence enter: {e}")

    def _on_cam_presence_leave(self) -> None:
        try:
            if self._wake_enabled and self._awake:
                self.sleep(reason="Anda meninggalkan meja")
        except Exception as e:
            print(f"[VisionWatch] presence leave: {e}")

    def _on_cam_stop_gesture(self) -> None:
        try:
            with self._speaking_lock:
                speaking = self._is_speaking
            if speaking:
                self.ui.write_log("SYS: Telapak tangan terbuka — menghentikan.")
                self.interrupt()
        except Exception as e:
            print(f"[VisionWatch] stop gesture: {e}")

    def _on_cam_confirm_gesture(self) -> None:
        try:
            accept = getattr(self.ui, "accept_confirm", None)
            if accept is not None:
                accept()
                return
            since = confirm_gate.pending_since()
            # The banner must already have been up for a moment, so the same
            # thumbs-up that raised it cannot answer it.
            if since is None or (time.monotonic() - since) < 0.6:
                return
            self.ui.write_log("SYS: Jempol — dikonfirmasi.")
            confirm_gate.resolve(True)
        except Exception as e:
            print(f"[VisionWatch] confirm gesture: {e}")

    async def _run_sleep_watch(self) -> None:
        while True:
            await asyncio.sleep(5)
            if not self._wake_enabled or not self._awake:
                continue
            if not (self._wake_detector and self._wake_detector.ready):
                continue
            with self._speaking_lock:
                speaking = self._is_speaking
            if speaking:
                continue
            if self._vision_watch.person_present:
                self._last_user_speech = time.monotonic()
                continue
            if (time.monotonic() - self._last_user_speech) > self._wake_sleep_timeout:
                self.sleep(reason="tidak ada ucapan selama 2 menit")

    # ── Wake word: UI callbacks ──────────────────────────────────────────────

    def _ui_wake_toggle(self, enable: bool) -> str:
        if enable:
            if not wake_is_ready():
                return "need_download"
            self._wake_enabled = True
            save_wake_word_enabled(True)
            if not self._ensure_wake_detector():
                self.ui.write_log("SYS: Kata panggilan aktif, tetapi detektor gagal dimulai — "
                                  "mendengar seperti biasa.")
                return "enabled"
            self.sleep(reason="kata panggilan diaktifkan")
            return "enabled"
        else:
            self._wake_enabled = False
            save_wake_word_enabled(False)
            self.wake(reason="kata panggilan dinonaktifkan")
            return "disabled"

    def _ui_wake_manual(self) -> None:
        if not self._wake_enabled:
            return
        if self._awake:
            self.sleep(reason="Anda menekan tidur")
        else:
            self.wake(reason="Anda menekan bangun")

    def _ui_wake_install(self) -> tuple[bool, str]:
        return wake_install(logger=lambda m: print(f"[Wake] {m}"),
                            notify=lambda m: self.ui.write_log(f"SYS: {m}"))

    def _reload_plugins(self) -> list[dict]:
        """Hot-reload built-in + user-imported plugins without restarting."""
        try:
            from core.plugin_packages import user_plugins_dir as _user_plugins_dir
            _user_dir = _user_plugins_dir()
        except Exception:
            _user_dir = self._plugins_base_dir / "user_plugins"
        fresh = discover_plugins(
            plugins_dir=self._plugins_base_dir / "plugins",
            core_tool_names=self._plugins_core_names,
            logger=lambda msg: print(f"[Plugins] {msg}"),
            notify=lambda msg: self.ui.write_log(f"SYS: {msg}"),
            user_plugins_dir=_user_dir,
        )
        self._plugin_registry.reload_from(fresh)
        return self._plugin_registry.list_for_ui()

    def _tool_catalog(self) -> list[dict]:
        try:
            return (self._action_registry.get_tool_declarations()
                    + self._plugin_registry.get_tool_declarations())
        except Exception as e:
            print(f"[ToolCatalog] {e}")
            return []

    def _run_tool_for_plugin(self, name: str, parameters: dict) -> str:
        from core import outcome
        parameters = parameters or {}
        try:
            if self._action_registry.has(name):
                return self._action_registry.run(name, parameters,
                                                 {"player": self.ui})
            if self._plugin_registry.has(name):
                return self._plugin_registry.run(name, parameters,
                                                 player=self.ui,
                                                 session_memory=None)
        except Exception as e:
            return outcome.failed(name, f"the tool raised an error: {e}")
        return outcome.failed(name, "no tool with this name is available")

    # ── Leaving ──────────────────────────────────────────────────────────────

    def _keep_task(self, task: asyncio.Task) -> asyncio.Task:
        tasks = self.__dict__.setdefault("_bg_tasks", set())
        tasks.add(task)
        task.add_done_callback(tasks.discard)
        return task

    async def _wrap_up(self) -> None:
        try:
            await asyncio.wait_for(self._save_session_summary(), timeout=12)
        except Exception as e:
            print(f"[NEXUS] session summary not saved on exit: {e!r}")

    def _stop_engines(self) -> None:
        try:
            self._long_memory.flush_session(api_key=_safe_api_key() if _gemini_usable() else None, blocking=True)
        except Exception as e:
            print(f"[Memory] flush on exit failed: {e}")
        try:
            if self._tk.root is not None:
                self._tk.after(0, self._optimizer.stop)
                deadline = time.monotonic() + 1.0
                while self._optimizer._running and time.monotonic() < deadline:
                    time.sleep(0.02)
        except Exception as e:
            print(f"[Optimizer] stop failed: {e}")
        try:
            self._vision_watch.stop()
        except Exception as e:
            print(f"[VisionWatch] stop: {e}")
        try:
            if getattr(self, "_routines", None) is not None:
                self._routines.shutdown()
        except Exception as e:
            print(f"[Routines] shutdown: {e}")
        try:
            from core.tasks import desktop as _tasks_desktop
            eng = _tasks_desktop.engine()
            if eng is not None:
                eng.shutdown(wait=2.0)
        except Exception as e:
            print(f"[Tasks] shutdown: {e}")
        try:
            from core import bridge_manager
            bridge_manager.manager().stop()   # only the child we own, if any
        except Exception as e:
            print(f"[WA-Bridge] stop: {e}")

    def finish(self, timeout: float = 4.0) -> None:
        # Hentikan audio & stream speaker SEKETIKA sebelum menunggu wrap-up /
        # taskkill bridge, supaya AMI tidak terus berbicara saat proses menutup.
        try:
            self._play_aborted = True
            self._play_epoch = getattr(self, "_play_epoch", 0) + 1
            self.set_speaking(False)
        except Exception:
            pass
        try:
            st = getattr(self, "_play_stream", None)
            if st is not None:
                st.abort()
        except Exception:
            pass
        try:
            sd.stop()
        except Exception:
            pass
        loop = getattr(self, "_loop", None)
        if loop is not None and loop.is_running():
            try:
                loop.call_soon_threadsafe(self.interrupt)
            except Exception:
                pass
            try:
                asyncio.run_coroutine_threadsafe(self._wrap_up(), loop).result(timeout)
            except Exception as e:
                print(f"[NEXUS] wrap-up cut short: {e!r}")
        self._stop_engines()

    # ── Routines ─────────────────────────────────────────────────────────────

    def _after_unlock(self) -> None:
        self._last_user_speech = time.monotonic()
        poke = getattr(getattr(self, "_routines", None), "poke", None)
        if callable(poke):
            try:
                poke()
            except Exception:
                pass

    def _routine_ready(self) -> bool:
        if not getattr(self, "session", None) or not getattr(self, "_loop", None):
            return False
        if inputlock.held():
            return False
        if not getattr(self, "_awake", False):
            return False
        lock = getattr(self, "_speaking_lock", None)
        if lock is not None:
            with lock:
                if self._is_speaking:
                    return False
        return True

    def _routine_say(self, text: str) -> None:
        self.plugin_say(
            "[REMINDER — the user asked earlier to be reminded of this now]\n"
            f"{text}\n"
            "Remind them now, briefly, in the language they speak with you. Do not call any tools."
        )

    def _routine_builtin(self, name: str, options: dict) -> None:
        loop = getattr(self, "_loop", None)
        if not loop or not self.session:
            raise RuntimeError("the assistant is not connected")
        if name == "briefing":
            coro = self._send_startup_briefing(options)
        elif name == "checkin":
            coro = self._routine_checkin(options)
        elif name == "news_watch":
            coro = self._routine_news_watch()
        else:
            raise ValueError(f"unknown built-in routine '{name}'")
        asyncio.run_coroutine_threadsafe(coro, loop)

    async def _routine_checkin(self, options: dict) -> None:
        if not self.session:
            return
        self._proactive.mark_triggered()
        try:
            memory       = await asyncio.to_thread(load_memory)
            monitors     = await asyncio.to_thread(list_monitors)
            recent_turns = self._session_log[-8:] if self._session_log else []
            prompt = self._proactive.build_prompt(
                memory       = memory,
                monitors     = monitors or None,
                recent_turns = recent_turns or None,
                focuses      = [str(f) for f in (options.get("focuses") or []) if str(f).strip()] or None,
            )
            await self.session.send_client_content(
                turns={"role": "user", "parts": [{"text": prompt}]},
                turn_complete=True,
            )
            print("[NEXUS] Proactive check-in.")
        except Exception as e:
            print(f"[Proactive] ⚠️ {e}")

    async def _routine_news_watch(self) -> None:
        try:
            alerts = await asyncio.to_thread(monitor_check_all)
            if not alerts:
                return
            memory = load_memory()
            lang_e = memory.get("identity", {}).get("language", {})
            lang   = (lang_e.get("value", "") if isinstance(lang_e, dict) else str(lang_e)).strip() or "English"
            for alert in alerts:
                if not self.session:
                    return
                msg = (
                    f"{alert}\n\n"
                    f"Inform the user about this development naturally in {lang}. "
                    "One brief sentence only."
                )
                await self.session.send_client_content(
                    turns={"role": "user", "parts": [{"text": msg}]},
                    turn_complete=True,
                )
                print("[NEXUS] Monitor alert sent.")
                await asyncio.sleep(6)
        except Exception as e:
            print(f"[Monitor] ⚠️ Background check error: {e}")

    def plugin_say(self, instruction: str) -> None:
        loop = getattr(self, "_loop", None)
        if not loop or not self.session:
            return

        async def _say():
            try:
                await self.session.send_client_content(
                    turns={"role": "user", "parts": [{"text": instruction}]},
                    turn_complete=True,
                )
            except Exception as e:
                print(f"[PluginSay] {e}")

        try:
            asyncio.run_coroutine_threadsafe(_say(), loop)
        except Exception as e:
            print(f"[PluginSay] {e}")

    # ── stall watchdog ───────────────────────────────────────────────────────

    def _arm_stall(self) -> None:
        if self._rx_deadline is None:
            self._rx_deadline = time.monotonic() + _STALL_LIMIT

    def _clear_stall(self) -> None:
        self._rx_deadline = None

    async def _watch_stall(self) -> None:
        while True:
            await asyncio.sleep(2)
            deadline = self._rx_deadline
            if deadline is None or time.monotonic() < deadline:
                continue
            self._clear_stall()
            if self._engine is not None:
                # Local models may need longer than a Live round-trip. The
                # pipeline itself reports errors; do not reconnect mid-answer.
                print("[NEXUS] Local engine is still working — stall timer reset.")
                continue
            self._stalls += 1
            if self._stalls >= 2:
                self._force_local = True
                self.ui.write_log(
                    "SYS: Gemini Live tidak menjawab dua kali — beralih ke mesin lokal."
                )
                self.request_reconnect(keep_context=True, reason="cadangan lokal")
                return
            print(f"[NEXUS] ⚠️  No response for {_STALL_LIMIT:.0f}s — "
                  f"the live session is not answering. Rebuilding it.")
            self.ui.write_log("SYS: Model berhenti menjawab — menyambung ulang.")
            self.request_reconnect(keep_context=True, reason="tanpa respons")
            return

    def request_reconnect(self, keep_context: bool = True, reason: str = ""):
        loop = getattr(self, "_loop", None)
        ev   = self._reconnect_event
        self._reconnect_keep   = keep_context
        self._reconnect_reason = reason
        if loop and ev is not None:
            loop.call_soon_threadsafe(ev.set)

    def _on_voice_change(self):
        self.request_reconnect(keep_context=False, reason="suara baru")

    def _on_audio_device_change(self):
        # Provider settings may now point at a usable local engine. Clear the
        # temporary fallback so the next connection can select it afresh.
        self._offline_mode = False
        self._force_local = False
        self._offline_parts = None
        self.request_reconnect(keep_context=True, reason="perangkat audio")

    def _ensure_executor(self):
        from concurrent.futures import ThreadPoolExecutor
        loop = asyncio.get_running_loop()
        ex = getattr(loop, "_default_executor", None)
        dead = ex is not None and (getattr(ex, "_shutdown", False)
                                   or getattr(ex, "_broken", False))
        if ex is None or dead or getattr(loop, "_executor_shutdown_called", False):
            if dead:
                print("[NEXUS] ⚠️  Thread pool was shut down — replacing it")
                self.ui.write_log("SYS: Pulih dari worker pool yang berhenti.")
            if getattr(loop, "_executor_shutdown_called", False):
                loop._executor_shutdown_called = False
            loop.set_default_executor(
                ThreadPoolExecutor(max_workers=32, thread_name_prefix="jarvis"))

    async def _watch_reconnect(self):
        assert self._reconnect_event is not None
        await self._reconnect_event.wait()
        self._reconnect_event.clear()
        keep   = self._reconnect_keep
        reason = getattr(self, "_reconnect_reason", "") or "pengaturan"
        self.ui.write_log(
            f"SYS: Menerapkan {reason} — menyambung ulang"
            + ("..." if keep else " (memulai percakapan baru)...")
        )
        raise _ReconnectSignal(keep_context=keep)

    def _make_remote_key(self):
        if self._dashboard is None:
            self.ui.write_log(
                "SYS: Dasbor tidak tersedia. "
                "Jalankan: pip install fastapi \"uvicorn[standard]\" cryptography"
            )
            return None
        try:
            from dashboard.server import PORT, SECURE_PORT, fix_network_access
            threading.Thread(target=fix_network_access, args=(PORT, SECURE_PORT),
                             daemon=True, name="dashboard-firewall").start()
        except Exception as e:
            print(f"[Dashboard] Firewall check skipped: {e}")
        key    = self._dashboard.new_key()
        url    = self._dashboard.get_url()
        manual = self._dashboard.get_manual_url()
        return (url, key, f"{url}/auto-login?key={key}", manual,
                getattr(self._dashboard, "_bind_error", "") or "")

    def _on_text_command(self, text: str):
        if not self._loop or not self.session:
            return
        if self._wake_enabled and not self._awake:
            self.ui.write_log("SYS: Saya sedang tidur — ucapkan 'Hey Jarvis' atau tekan BANGUNKAN dulu.")
            return
        self._tool_loop.start()
        self._last_user_text = text
        asyncio.run_coroutine_threadsafe(
            self.session.send_client_content(
                turns={"role": "user", "parts": [{"text": text}]},
                turn_complete=True
            ),
            self._loop
        )

    def _tail_active(self) -> bool:
        return time.monotonic() < self._tail_until

    def set_speaking(self, value: bool):
        with self._speaking_lock:
            self._is_speaking = value
        if value:
            self._tail_until = 0.0
        else:
            self._tail_until = time.monotonic() + min(self._out_latency, 0.15) + _TAIL_MARGIN
        if not value:
            self._out_level = 0.0
            self._barge_in.reset()
        if value:
            self.ui.set_state("SPEAKING")
        elif not self.ui.muted:
            self.ui.set_state("LISTENING")

    def set_push_to_talk(self, enabled: bool) -> str:
        from core.hotkey import PushToTalk

        self._ptt_enabled = bool(enabled)
        self._ptt_held = False
        if not enabled:
            if self._ptt is not None:
                self._ptt.stop()
                self._ptt = None
            return "off"

        if self._ptt is None:
            self._ptt = PushToTalk(self._on_ptt)
        scope = self._ptt.start()
        try:
            self.ui.write_log(
                f"SYS: Tekan-bicara aktif — tahan {self._ptt.label}"
                + ("." if scope == "global"
                   else " (berfungsi saat jendela ini fokus)."))
        except Exception:
            pass
        return scope

    def _on_ptt(self, held: bool) -> None:
        self._ptt_held = held
        if held:
            if self._wake_enabled and not self._awake:
                self._awake = True
                self._last_user_speech = time.monotonic()
        if not held and self._engine is not None and self._loop is not None:
            try:
                asyncio.run_coroutine_threadsafe(
                    self._engine.flush_microphone(SEND_SAMPLE_RATE), self._loop)
            except Exception as e:
                print(f"[NEXUS] PTT flush failed: {e}")
        try:
            if held:
                state = "LISTENING"
            else:
                state = ("SLEEPING" if (self._wake_enabled and not self._awake)
                         else "LISTENING")
            self.ui.set_state(state)
        except Exception:
            pass

    def _drain_playback(self) -> int:
        """Kosongkan antrean audio lokal + hentikan suara yang masih di device.

        Dipanggil dari interrupt() (manual / barge-in) dan dari sinyal
        `interrupted` Gemini Live. Menambah epoch supaya chunk yang sudah
        diambil _play_audio tapi belum ditulis ikut dibuang.
        """
        drained = 0
        q = self.audio_in_queue
        if q is not None:
            while True:
                try:
                    q.get_nowait()
                    drained += 1
                except Exception:
                    break
        self._play_epoch += 1
        self._play_aborted = True
        stream = getattr(self, "_play_stream", None)
        if stream is not None:
            try:
                stream.abort()          # buang buffer PortAudio → suara berhenti seketika
            except Exception:
                pass
        return drained

    def interrupt(self) -> None:
        self._interrupted = True
        drained = self._drain_playback()
        if drained:
            print(f"[NEXUS] ✋ Interrupted — {drained} audio chunks discarded")
        self.set_speaking(False)
        self._barge_in.reset()
        self._vad.reset()
        self._visemes.reset()
        self._play_cursor = 0.0
        if self._turn_done_event:
            self._turn_done_event.clear()
        # Buang juga antrian sentence-level TTS lokal jika aktif.
        if self._sentence_tts is not None:
            try:
                self._sentence_tts.stop()
            except Exception:
                pass
        if self._engine is not None:
            try:
                self._engine.interrupt()
            except Exception:
                pass
        self.ui.write_log("SYS: Dihentikan — mendengarkan...")

    def speak(self, text: str, sentence_stream: bool = False):
        if not text or not text.strip():
            return
        # Sentence-level streaming TTS lokal: pecah per kalimat dan putar
        # kalimat pertama segera tanpa menunggu seluruh respons selesai.
        # Jalan di thread latar belakang, tidak memblokir loop utama maupun
        # tugas/tugas berat plugin.
        if sentence_stream and self._sentence_tts_enabled:
            if self._sentence_tts is None:
                self._sentence_tts = SentenceTTSPlayer(
                    config=self._sentence_tts_cfg,
                    on_start=lambda s: self.set_speaking(True),
                    on_done=lambda s: None,
                    on_all_done=lambda: self.set_speaking(False),
                )
            self._sentence_tts.enqueue(text)
            return
        if not self._loop or not self.session:
            return
        asyncio.run_coroutine_threadsafe(
            self.session.send_client_content(
                turns={"role": "user", "parts": [{"text": text}]},
                turn_complete=True
            ),
            self._loop
        )

    def speak_error(self, tool_name: str, error: str):
        short = str(error)[:120]
        self.ui.write_log(f"ERR: {tool_name} — {short}")
        self.speak(f"Maaf, {tool_name} gagal dijalankan. {short}")

    def _build_config(self) -> types.LiveConnectConfig:
        from datetime import datetime

        try:
            _cfg = json.loads(open(API_CONFIG_PATH, encoding="utf-8").read())
            self._asst_name = (_cfg.get("assistant_name") or "Latoel Nexus").strip()
            _user_name = (_cfg.get("user_name") or "").strip()
        except Exception:
            self._asst_name = "Latoel Nexus"
            _user_name = ""

        memory     = load_memory()
        mem_str    = format_memory_for_prompt(memory)
        sys_prompt = _load_system_prompt()

        now      = datetime.now()
        time_str = now.strftime("%A, %B %d, %Y — %I:%M %p")
        time_ctx = (
            f"[CURRENT DATE & TIME]\n"
            f"Right now it is: {time_str}\n"
            f"Use this to calculate exact times for reminders.\n\n"
        )

        _addr = (f"ADDRESS: Always call the user '{_user_name}'."
                 if _user_name
                 else 'ADDRESS: The user has no name configured. Address them the way a '
                      'helpful assistant in Bahasa Indonesia does — "Anda" — polite and natural, '
                      'without regional slang or stiff phrasing.')
        identity_ctx = (
            f"[IDENTITY]\n"
            f"Your name is {self._asst_name}. "
            f"Always refer to yourself as {self._asst_name}.\n"
            f"{_addr}\n\n"
        )

        _all_decls = (TOOL_DECLARATIONS
                      + self._action_registry.get_tool_declarations()
                      + self._plugin_registry.get_tool_declarations())

        if self._offline_mode:
            _all_decls = [
                d for d in _all_decls
                if (d.get("name") if isinstance(d, dict)
                    else getattr(d, "name", "")) not in NET_TOOLS
            ]

        if self._engine_caps is not None:
            _caps = self._engine_caps
            _blocked = set()
            if not _caps.get("vision"):
                _blocked |= {"screen_process", "close_camera"}
            if not _caps.get("tools"):
                _blocked = {(d.get("name") if isinstance(d, dict)
                             else getattr(d, "name", "")) for d in _all_decls}
            if _blocked:
                _all_decls = [d for d in _all_decls
                              if (d.get("name") if isinstance(d, dict)
                                  else getattr(d, "name", "")) not in _blocked]
                print(f"[NEXUS] {len(_blocked)} tool(s) withheld — "
                      f"this engine cannot serve them")

        _names = {(d.get("name") if isinstance(d, dict) else getattr(d, "name", ""))
                  for d in _all_decls}
        long_mem_block = ""
        try:
            long_mem_block = self._long_memory.get_startup_context()
        except Exception as e:
            print(f"[Memory] startup context unavailable: {e}")
        sys_prompt = _render_prompt(sys_prompt, {
            "assistant_name": self._asst_name,
            "platform": f"{_platform.system()} {_platform.release()}".strip(),
            "capabilities": _describe_tools(_all_decls),
            "limits": _describe_limits(
                has_vision="screen_process" in _names,
                has_mic=True,
                vision_watch_active=bool(self._vision_watch.enabled),
                long_memory_block=long_mem_block,
            ) + (
                "\n- Internet is currently unavailable. Network tools are "
                "temporarily withheld; local files, apps, reminders, calculations, "
                "and system tools remain available. Never claim that you browsed."
                if self._offline_mode else ""
            ),
        })

        # Catatan alur percakapan dari plugin yang AKTIF (PROMPT_NOTES opsional
        # per plugin, dibaca lewat PluginRegistry.prompt_notes()). Generik: core
        # tidak menyebut plugin mana pun; plugin menyumbang protokol alurnya
        # sendiri (mis. gerbang konfirmasi bahan/persetujuan render). Tanpa
        # plugin bernotes aktif, bagian ini tidak ada dan prompt umum AMI
        # persis seperti semula.
        try:
            _workflow_notes = self._plugin_registry.prompt_notes()
        except Exception as e:
            print(f"[NEXUS] plugin workflow notes unavailable: {e}")
            _workflow_notes = []
        if _workflow_notes:
            sys_prompt += (
                "\n\n[PLUGIN WORKFLOWS]\n"
                "These workflows belong to the named tools only. When a request "
                "matches one, follow its steps and confirmation gates exactly — "
                "never confirm on the user's behalf, and never skip a gate. "
                "Requests outside them use your ordinary judgement.\n\n"
                + "\n\n".join(_workflow_notes)
            )

        parts = [time_ctx, identity_ctx]
        if mem_str:
            parts.append(mem_str)
        parts.append(sys_prompt)

        _in_trans_cfg = {}

        _clean_decls = strip_meta(_all_decls)
        if not getattr(self, "_tool_behavior_ok", True):
            # API menolak penanda ini sebelumnya — kirim deklarasi polos saja.
            _clean_decls = [
                {k: v for k, v in d.items() if k not in ("behavior", "scheduling")}
                if isinstance(d, dict) else d
                for d in _clean_decls
            ]
        # gemini-4-live dengan thinking_level LOW/MEDIUM/HIGH mewajibkan semua tool NON_BLOCKING
        if ("gemini-4-live" in LIVE_MODEL and self._tuned_live
                and get_thinking_enabled() and getattr(self, "_tool_behavior_ok", True)):
            _nb_decls = []
            for d in _clean_decls:
                item = dict(d) if isinstance(d, dict) else d
                if isinstance(item, dict) and "behavior" not in item:
                    item["behavior"] = "NON_BLOCKING"
                _nb_decls.append(item)
            _clean_decls = _nb_decls

        cfg = dict(
            response_modalities=["AUDIO"],
            output_audio_transcription={},
            input_audio_transcription=_in_trans_cfg,
            system_instruction="\n".join(parts),
            tools=[{"function_declarations": _clean_decls}],
            session_resumption=types.SessionResumptionConfig(
                handle=self._resume_handle
            ),
            context_window_compression=types.ContextWindowCompressionConfig(
                sliding_window=types.SlidingWindow(),
            ),
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name=get_voice()
                    )
                )
            ),
        )
        if self._enhanced_live:
         if get_proactive_audio_enabled() or self._vision_watch.enabled:
             cfg["proactivity"] = types.ProactivityConfig(
                 proactive_audio=True,
             )

        if self._tuned_live:
            cfg.update(self._tuning_config())

        return types.LiveConnectConfig(**cfg)

    def _tuning_config(self) -> dict:
        out: dict = {}

        turn = get_turn_tuning()
        if turn.get("enabled", True):
            detect = types.AutomaticActivityDetection(
                silence_duration_ms=turn["silence_ms"],
                prefix_padding_ms=turn["prefix_ms"],
            )
            if turn["end_sensitivity"] == "high":
                detect.end_of_speech_sensitivity = types.EndSensitivity.END_SENSITIVITY_HIGH
            elif turn["end_sensitivity"] == "low":
                detect.end_of_speech_sensitivity = types.EndSensitivity.END_SENSITIVITY_LOW
            if turn["start_sensitivity"] == "high":
                detect.start_of_speech_sensitivity = types.StartSensitivity.START_SENSITIVITY_HIGH
            elif turn["start_sensitivity"] == "low":
                detect.start_of_speech_sensitivity = types.StartSensitivity.START_SENSITIVITY_LOW
            out["realtime_input_config"] = types.RealtimeInputConfig(
                automatic_activity_detection=detect)

        res = get_media_resolution()
        if res != "default":
            out["media_resolution"] = {
                "low":    types.MediaResolution.MEDIA_RESOLUTION_LOW,
                "medium": types.MediaResolution.MEDIA_RESOLUTION_MEDIUM,
                "high":   types.MediaResolution.MEDIA_RESOLUTION_HIGH,
            }[res]

        if get_thinking_enabled():
            if "gemini-4-live" in LIVE_MODEL:
                out["thinking_config"] = types.ThinkingConfig(thinking_level="LOW")
            else:
                out["thinking_config"] = types.ThinkingConfig(thinking_budget=-1)
        elif "gemini-4-live" in LIVE_MODEL:
            out["thinking_config"] = types.ThinkingConfig(thinking_level="MINIMAL")

        return out

    def _tool_bisa_di_latar(self, name: str) -> bool:
        """Apakah `name` bisa dijalankan agen tugas latar?

        Agen latar hanya punya daftar putih `core/tasks/tools.py` (web, notes,
        write_file, file_processor, memori, diagnostik sistem) — tidak ada plugin
        maupun tool aksi. Menyerahkan panggilan plugin ke sana membuat panggilan
        itu tidak pernah dieksekusi (mis. studio_motion_grafis dengan
        konfirmasi='ya' hilang tanpa MP4 hasil).
        """
        try:
            from core.tasks.tools import KNOWN
        except Exception:
            return False
        return name in KNOWN

    def _escalate_loop(self, name: str, args: dict | None = None) -> str:
        """Teruskan rantai Live yang melewati batas ke mesin tugas latar.

        Task membawa permintaan asli, checkpoint yang sudah selesai, dan tool
        berikutnya. Jadi agen latar melanjutkan pekerjaan, bukan mengulang
        seluruh rangkaian dari nol.
        """
        if self._tool_loop.escalated:
            return ("[BACKGROUND_TASK_STARTED] Tugas tersebut sudah dipindahkan ke "
                    "latar belakang. Hasilnya akan diumumkan sendiri.")
        try:
            from core.tasks import desktop as tasks_desktop
            engine = tasks_desktop.ensure(self.ui)
            original = self._last_user_text.strip() or f"Lanjutkan tugas memakai {name}"
            pending = json.dumps(args or {}, ensure_ascii=False, default=str)[:800]
            checkpoints = self._tool_loop.summary() or "belum ada langkah"
            task_text = (
                "Lanjutkan dan selesaikan tugas pengguna berikut di latar belakang. "
                "Verifikasi setiap langkah sebelum melanjutkan.\n"
                f"Permintaan asli: {original}\n"
                f"Checkpoint yang sudah selesai: {checkpoints}\n"
                f"Langkah Live berikutnya: {name} {pending}\n"
                "Jangan memberi jawaban singkat; hasil akhir dikumpulkan dan "
                "diumumkan ketika tugas selesai."
            )
            task = engine.start(task_text, agent="general", minutes=20,
                                deliver="voice", title="Lanjutan tugas Live")
        except Exception as e:
            print(f"[NEXUS] Background escalation failed: {e}")
            self.ui.write_log(f"ERR: Gagal memindahkan tugas ke latar belakang - {e}")
            return ("Rangkaian ini sudah melewati batas, tetapi gagal dipindahkan "
                    "ke mesin latar. Jangan lanjutkan rantai otomatis; jelaskan "
                    "kegagalan tersebut kepada pengguna.")
        self._tool_loop.escalated = True
        self.ui.write_log(
            f"SYS: Rangkaian tool Live dipindahkan ke tugas latar {task['id']}."
        )
        return (f"[BACKGROUND_TASK_STARTED] Tugas '{task['title']}' sedang "
                "diproses di latar belakang. Hasilnya akan diumumkan otomatis "
                "ketika selesai.")

    async def _execute_tool(self, fc) -> types.FunctionResponse:
        name = fc.name
        args = dict(fc.args or {})

        print(f"[NEXUS] 🔧 {name}  {args}")
        _t_tool = time.monotonic()
        self.ui.set_state("THINKING")

        # Mode offline: tool berjaringan ditandai tidak tersedia, tool lokal tetap.
        if self._offline_mode and name in NET_TOOLS:
            result = (
                f"Saat ini sedang offline — '{name}' tidak bisa dijalankan karena butuh internet. "
                "Yang tetap berjalan: berkas lokal, aplikasi, pengingat, kalkulasi, sistem. "
                "Jawab menggunakan data lokal saja; jangan mengaku sudah browsing."
            )
            self.ui.write_log(f"SYS: '{name}' — sedang offline.")
            if not self.ui.muted:
                self.ui.set_state("LISTENING")
            return types.FunctionResponse(id=fc.id, name=name,
                                          response={"result": result})

        _steps, _elapsed, _over = self._tool_loop.tick(name, args)
        if _over and not self._tool_bisa_di_latar(name):
            # Tool plugin/aksi tidak tersedia di agen latar: jangan dieskalasi,
            # reset hitungan mini-loop lalu jalankan panggilan ini langsung di
            # Live. Tanpa ini panggilannya hilang dan tidak pernah terjadi.
            self._tool_loop.start()
            self.ui.write_log(
                f"SYS: '{name}' dijalankan langsung di Live (tidak tersedia di tugas latar)."
            )
            _over = False
        if _over:
            if not self._tool_loop.escalated:
                _esc = self._escalate_loop(name, args)
            else:
                _esc = ("[BACKGROUND_TASK_STARTED] Rangkaian ini sudah "
                        "dipindahkan ke latar belakang; jangan jalankan "
                        "langkah tambahan di Live.")
            if _esc:
                if not self.ui.muted:
                    self.ui.set_state("LISTENING")
                return types.FunctionResponse(id=fc.id, name=name,
                                              response={"result": _esc})

        loop = asyncio.get_event_loop()
        result = "Done."

        try:
            if name == "save_memory":
                category = args.get("category", "notes")
                key      = args.get("key", "")
                value    = args.get("value", "")
                if key and value:
                    update_memory({category: {key: {"value": value}}})
                    print(f"[Memory] 💾 save_memory: {category}/{key} = {value}")
                    result = "ok"
                else:
                    result = "Save memory failed: key and value are required."

            elif name == "recall_memory":
                result = search_memory(args.get("query", ""), limit=8)
                if result:
                    result = "[JSON]\n" + result
                long_hits = ""
                try:
                    long_hits = await loop.run_in_executor(
                        None, self._long_memory.recall, args.get("query", ""))
                except Exception as e:
                    print(f"[Memory] long recall failed: {e}")
                if long_hits:
                    result = f"{long_hits}\n\n{result}"

            elif name == "remember_fact":
                result = await loop.run_in_executor(
                    None,
                    lambda: self._long_memory.remember(
                        str(args.get("content", "")),
                        str(args.get("category", "umum")),
                        int(args.get("importance", 4) or 4),
                    ),
                )

            elif name == "forget_memory":
                result = await loop.run_in_executor(
                    None, self._long_memory.forget, str(args.get("query", "")))

            elif name == "optimize_memory":
                r = await loop.run_in_executor(None, system_tools.optimize_memory)
                result = system_tools.format_optimize(r)
                self.ui.write_log(f"SYS: {result}")

            elif name == "tablet_mode":
                _want = bool(args.get("enabled", True))
                if self._tk.root is not None:
                    self._tk.after(0, self._optimizer.set_tablet_mode, _want)
                    result = "Mode tablet dinyalakan." if _want else "Mode tablet dimatikan."
                else:
                    result = await loop.run_in_executor(
                        None, self._optimizer.set_tablet_mode, _want)

            elif name == "undo":
                if str(args.get("action", "")).lower().strip() == "list":
                    items = undo_stack.history()
                    result = ("Things I can undo, most recent first:\n"
                              + "\n".join(f"{i+1}. {t}" for i, t in enumerate(items))
                              ) if items else "I have not changed anything I can undo yet."
                else:
                    result = await loop.run_in_executor(None, undo_stack.undo_last)

            elif name == "screen_process":
                import time as _t_mod
                _now = _t_mod.monotonic()
                _cooldown = 4.0
                if self._vision_busy or (_now - self._vision_last_time) < _cooldown:
                    _wait = max(0, _cooldown - (_now - self._vision_last_time))
                    print(f"[Vision] ⏳ Cooldown active ({_wait:.1f}s remaining) — ignoring duplicate call")
                    result = "Vision is still processing the previous request. I will not call this again."
                else:
                    self._vision_busy      = True
                    self._vision_last_time = _now
                    angle     = args.get("angle", "screen").lower()
                    user_text = args.get("text", "What do you see?")
                    region    = str(args.get("region", "") or "").strip().lower()
                    try:
                        zoom = float(args.get("zoom", 1.0) or 1.0)
                    except (TypeError, ValueError):
                        zoom = 1.0
                    zoom = max(1.0, min(4.0, zoom))
                    if angle == "camera":
                        self._vision_watch.suspend()
                        img_b, mime_t = await loop.run_in_executor(None, _capture_camera)
                        self.ui.start_camera_stream()
                        self._vision_cam_active = True
                        print(f"[Vision] 📷 Camera: {len(img_b):,} bytes")
                        _stall = "camera"
                    else:
                        if region not in ("full", "active_window", "crop"):
                            # "jendela ini" / "layar ini" -> only what is in front.
                            low = user_text.lower()
                            region = ("active_window"
                                      if any(k in low for k in (
                                          "jendela", "layar ini", "this window",
                                          "this screen", "di sini"))
                                      else "full")
                        img_b, mime_t = await loop.run_in_executor(
                            None, _capture_screen, region, zoom)
                        print(f"[Vision] 🖥️  Screen ({region}, x{zoom:g}): {len(img_b):,} bytes")
                        _stall = "screen"
                    self._pending_vision = (img_b, mime_t, user_text, angle)
                    result = (
                        f"[VISION_ACTIVE] {_stall.capitalize()} captured and attached to this "
                        f"same exchange. Do not acknowledge and do not answer yet — the image "
                        f"is arriving with this result. Reply once, from what you actually see "
                        f"in it."
                    )

            elif name == "close_camera":
                self.ui.stop_camera_stream()
                self._vision_watch.resume()
                result = "Camera closed."

            elif name == "vision_watch":
                want = args.get("enabled")
                if isinstance(want, str):
                    want = want.strip().lower() not in ("false", "0", "no", "off")
                want = bool(want)
                if want:
                    if not isinstance(self._vision_watch, _VisionWatchOff):
                        ok = await loop.run_in_executor(None, self._vision_watch.start, loop)
                        if not ok:
                            result = "The camera watcher could not start."
                        else:
                            self.ui.write_log("SYS: Pemantau kamera menyala.")
                            result = (
                                "Watching the camera now. The camera stream comes to you by "
                                "itself, so do not call screen_process again. Say it in one sentence."
                            )
                    else:
                        result = ("The camera watcher is unavailable — opencv-python is not "
                                  "installed in this environment.")
                else:
                    await loop.run_in_executor(None, self._vision_watch.stop)
                    self.ui.write_log("SYS: Pemantau kamera mati.")
                    result = "Camera watching stopped. Say it in one sentence."
                self.request_reconnect(keep_context=True, reason="pemantau kamera")


            elif name == "system_status":
                r = await loop.run_in_executor(None, system_tools.system_status)
                result = system_tools.format_status(r)

            elif name == "manage_monitor":
                action = args.get("action", "").lower().strip()
                topic  = args.get("topic", "").strip()
                if action == "add" and topic:
                    result = await asyncio.to_thread(add_monitor, topic)
                elif action == "remove" and topic:
                    result = await asyncio.to_thread(remove_monitor, topic)
                elif action == "list":
                    topics = await asyncio.to_thread(list_monitors)
                    result = ("Monitoring: " + ", ".join(topics)) if topics else "No topics are being monitored."
                else:
                    result = "Specify action (add/remove/list) and a topic."

            elif name == "shutdown_latoel":
                self.ui.write_log("SYS: Permintaan penutupan diterima.")
                async def _do_shutdown():
                    async def _goodbye():
                        if not self.session:
                            return
                        try:
                            if self._turn_done_event:
                                self._turn_done_event.clear()
                            await self.session.send_client_content(
                                turns={"role": "user", "parts": [{"text": "Say a brief natural goodbye to the user."}]},
                                turn_complete=True,
                            )
                            if self._turn_done_event:
                                await asyncio.wait_for(self._turn_done_event.wait(), timeout=8.0)
                            deadline = time.monotonic() + 6.0
                            while time.monotonic() < deadline:
                                with self._speaking_lock:
                                    if not self._is_speaking:
                                        break
                                await asyncio.sleep(0.2)
                            await asyncio.sleep(0.4)
                        except Exception:
                            await asyncio.sleep(1.5)
                    await asyncio.gather(_goodbye(), self._wrap_up())
                    self._stop_engines()
                    _exit_process(0)
                self._keep_task(asyncio.create_task(_do_shutdown()))

            elif self._action_registry.has(name):
                if name == "file_processor" and not args.get("file_path") and self.ui.current_file:
                    args["file_path"] = self.ui.current_file
                if (name == "dev_agent" and not args.get("folder")
                        and self.ui.current_file
                        and Path(self.ui.current_file).is_dir()
                        and str(args.get("mode") or "").lower() != "status"):
                    args["folder"] = self.ui.current_file
                    args["mode"] = "improve"
                _ctx = {"player": self.ui, "speak": self.speak,
                        "response": None, "session_memory": None}
                r = await loop.run_in_executor(None, lambda: self._action_registry.run(name, args, _ctx))
                result = r or "Done."
                if (name == "web_search" and r
                        and not r.startswith("No results")
                        and not r.startswith("Search failed")):
                    _mode  = args.get("mode", "search")
                    _query = args.get("query") or ", ".join(args.get("items", []))
                    _label = f"{_mode.upper()} — {_query[:38]}" if _query else _mode.upper()
                    self.ui.show_content(_label, outcome.unwrap(r))

            else:
                if self._plugin_registry.has(name):
                    r = await loop.run_in_executor(
                        None,
                        lambda: self._plugin_registry.run(name, args, player=self.ui, session_memory=None)
                    )
                    result = r or "Done."
                else:
                    result = (
                        f"Unknown tool: {name} — tidak ada tool dengan nama tersebut. "
                        "Pilih tool yang paling sesuai dari daftar, "
                        "atau jawab langsung tanpa tool."
                    )

        except Exception as e:
            reason = (str(e).strip() or type(e).__name__)[:200]
            result = (
                f"{name} gagal jalan: {reason}. "
                "Coba sepisan maneh; nek tetep gagal, ganti cara — pakai tool liya "
                "sing cedhak karo maksude, utawa jaluk user nambahi detail "
                "(path, jeneng, utawa angka sing pas)."
            )
            traceback.print_exc()
            self.speak_error(name, e)

        if not self.ui.muted:
            self.ui.set_state("LISTENING")

        result = str(result)
        if len(result) > RESULT_CAP:
            _dropped = len(result) - RESULT_CAP
            result = (result[:RESULT_CAP].rstrip()
                      + f"\n[... dipotong {_dropped} karakter — sempitna query "
                        f"utawa panen bagian sing perlu wae]")

        _ok = _step_ok(result)
        self._tool_loop.note(name, _ok, result)
        _reason = ""
        if not _ok:
            _reason = " ".join(str(result or "").split())[:140]
        self.ui.write_log(
            f"SYS: checkpoint {self._tool_loop.steps}/4 — {name}: "
            + ("berhasil" if _ok else f"gagal ({_reason})" if _reason else "gagal")
        )
        if not _ok:
            result += ("\n[CHECKPOINT GAGAL] Langkah ini belum berhasil. "
                       "Periksa hasil di atas dan gunakan langkah pemulihan "
                       "yang tersedia; jangan menyatakan tugas selesai.")
        else:
            result += (f"\n[CHECKPOINT OK {self._tool_loop.steps}/4] "
                       "Langkah ini terverifikasi berhasil.")

        print(f"[NEXUS] 📤 {name} ({(time.monotonic() - _t_tool) * 1000:.0f} ms) "
              f"→ {str(result)[:80]}")

        _sched = (self._action_registry.scheduling(name)
                  or self._plugin_registry.scheduling(name))
        _extra = {"scheduling": _sched} if _sched else {}
        return types.FunctionResponse(
            id=fc.id, name=name,
            response={"result": result},
            **_extra
        )

    async def _send_realtime(self):
        while True:
            msg = await self.out_queue.get()
            await self.session.send_realtime_input(
                audio=types.Blob(
                    data=msg["data"],
                    mime_type=msg.get("mime_type", "audio/pcm"),
                )
            )

    async def _listen_audio(self):
        print("[NEXUS] 🎤 Mic started")
        loop = asyncio.get_event_loop()

        def callback(indata, frames, time_info, status):
            if inputlock.held():
                return
            if self._wake_enabled and not self._awake:
                det = self._wake_detector
                if det is not None:
                    det.feed(indata)
                return
            with self._speaking_lock:
                jarvis_speaking = self._is_speaking

            if jarvis_speaking:
                # Disamakan dengan Master Asli Jarvis: tidak menjalankan
                # VAD / barge-in lokal di dalam callback mikrofon saat speaker
                # aktif agar gema ruangan/speaker tidak memutus suara AMI.
                return

            if self._tail_active():
                try:
                    if not self._echo.is_user_speech(
                            indata, SEND_SAMPLE_RATE, _pcm_level(indata)):
                        return
                    self._tail_until = 0.0
                except Exception:
                    return
            elif self._echo._hist:
                self._echo.reset()

            if self._ptt_enabled and not self._ptt_held:
                return
            
            if not self.ui.muted and not self._phone_active:
                data = indata.tobytes()
                loop.call_soon_threadsafe(
                    self.out_queue.put_nowait,
                    {"data": data, "mime_type": "audio/pcm"}
                )
                try:
                    self.ui.set_audio_level(_pcm_level(indata))
                except Exception:
                    pass

        try:
            def _open_mic(dev):
                return sd.InputStream(
                    samplerate=SEND_SAMPLE_RATE,
                    channels=CHANNELS,
                    dtype="int16",
                    blocksize=CHUNK_SIZE,
                    device=dev,
                    callback=callback,
                )

            _mic_name = get_input_device()
            _mic_dev  = audio_devices.resolve(_mic_name, "input")
            if _mic_dev is not None:
                print(f"[NEXUS] 🎤 Input device: {_mic_name}")
            try:
                _mic_stream = _open_mic(_mic_dev)
            except Exception as _e:
                if _mic_dev is None:
                    raise
                print(f"[NEXUS] ⚠️  Mic '{_mic_name}' failed: {_e} — using default")
                self.ui.write_log(
                    f"SYS: Mikrofon '{_mic_name}' tidak tersedia — memakai bawaan sistem."
                )
                _mic_stream = _open_mic(None)

            with _mic_stream:
                print("[NEXUS] 🎤 Mic stream open")
                while True:
                    await asyncio.sleep(0.1)
        except Exception as e:
            print(f"[NEXUS] ❌ Mic: {e}")
            raise

    async def _flush_pending_vision(self) -> bool:
        if not (self._pending_vision and self.session):
            return False

        import base64 as _b64
        img_b, mime_t, question, angle = self._pending_vision
        self._pending_vision = None
        b64 = _b64.b64encode(img_b).decode("ascii")
        print(f"[Vision] 📤 {len(img_b):,} bytes (angle={angle}) → main session")

        src = ("[IMAGE SOURCE: WEBCAM]" if angle == "camera"
               else "[IMAGE SOURCE: SCREEN CAPTURE]")
        await self.session.send_client_content(
            turns={"role": "user", "parts": [
                {"inline_data": {"mime_type": mime_t, "data": b64}},
                {"text": f"{src}\n\n{question}"},
            ]},
            turn_complete=True,
        )

        if self._vision_cam_active:
            self._vision_cam_active    = False
            self._vision_close_pending = True
        else:
            self._vision_busy = False
        return True

    async def _receive_audio(self):
        print("[NEXUS] 👂 Recv started")
        out_buf, in_buf = [], []
        _last_recv_ts = 0.0

        try:
            while True:
                async for response in self.session.receive():
                    self._clear_stall()
                    self._live_failures = 0
                    self._stalls = 0

                    _sru = getattr(response, "session_resumption_update", None)
                    if _sru is not None:
                        if getattr(_sru, "resumable", False) and getattr(_sru, "new_handle", None):
                            if self._resume_handle is None:
                                print("[NEXUS] 🔗 Session resumption armed")
                            self._resume_handle = _sru.new_handle

                    if response.data:
                        if self._interrupted:
                            pass
                        else:
                            if self._turn_done_event and self._turn_done_event.is_set():
                                self._turn_done_event.clear()
                            _audio_data = response.data
                            _recv_now = time.monotonic()
                            if _last_recv_ts > 0.0:
                                _recv_gap = (_recv_now - _last_recv_ts) * 1000.0
                                if _recv_gap > 200.0:
                                    print(f"[NEXUS] [RECV GAP] {_recv_gap:.0f} ms (bytes={len(_audio_data)}, q={self.audio_in_queue.qsize()})")
                            _last_recv_ts = _recv_now
                            _SLICE = 2400
                            for _i in range(0, len(_audio_data), _SLICE):
                                try:
                                    self.audio_in_queue.put_nowait(_audio_data[_i : _i + _SLICE])
                                except asyncio.QueueFull:
                                    self.ui.write_log("SYS: [Audio] Antrean input penuh, chunk audio dilewati.")
                                    break

                    if response.server_content:
                        sc = response.server_content

                        if getattr(sc, "interrupted", False):
                            # Gemini Live mendeteksi pengguna memotong: buang
                            # antrean audio lokal dan hentikan suara seketika.
                            drained = self._drain_playback()
                            print("[NEXUS] ✋ Server interrupted — "
                                  f"{drained} audio chunks discarded")
                            self.set_speaking(False)
                            self._visemes.reset()
                            self._play_cursor = 0.0
                            self._interrupted = True
                            _last_recv_ts = 0.0
                            if self._turn_done_event:
                                self._turn_done_event.clear()

                        if sc.output_transcription and sc.output_transcription.text:
                            txt = _clean_transcript(sc.output_transcription.text)
                            if txt and not _is_repeat_chunk(txt, out_buf):
                                out_buf.append(txt)
                                self._visemes.feed_text(txt)

                        if sc.input_transcription and sc.input_transcription.text:
                            txt = _clean_user_transcript(sc.input_transcription.text)
                            if txt:
                                in_buf.append(txt)
                                self._last_user_speech = time.monotonic()

                        if sc.turn_complete:
                            _last_recv_ts = 0.0
                            if self._turn_done_event:
                                self._turn_done_event.set()

                            if self._interrupted:
                                self._interrupted = False
                                in_buf  = []
                                out_buf = []
                                self._visemes.reset()
                                continue

                            full_in = " ".join(in_buf).strip()
                            if full_in:
                                self._last_out_logged = ""
                                self._tool_loop.start()
                                self._last_user_text = full_in
                                self.ui.write_log(f"Anda: {full_in}")
                                self._session_log.append(f"User: {full_in}")
                                self._long_memory.record_turn("user", full_in)
                                if self._dashboard:
                                    asyncio.create_task(self._dashboard.broadcast({
                                        "type": "log", "speaker": "user",
                                        "text": full_in,
                                        "ts": datetime.now().isoformat(),
                                    }))
                            in_buf = []

                            full_out = " ".join(out_buf).strip()
                            if full_out and len(full_out) >= _REPEAT_MIN and self._last_out_logged:
                                if full_out in self._last_out_logged:
                                    full_out = ""
                            if full_out:
                                self._last_out_logged = full_out
                                self.ui.write_log(f"{self._asst_name}: {full_out}")
                                self._session_log.append(f"{self._asst_name}: {full_out}")
                                self._long_memory.record_turn("assistant", full_out)
                                if self._dashboard:
                                    asyncio.create_task(self._dashboard.broadcast({
                                        "type": "log", "speaker": "jarvis",
                                        "text": full_out,
                                        "ts": datetime.now().isoformat(),
                                    }))
                            out_buf = []

                            # Sentence-level streaming boundary: pecah respons
                            # per kalimat (. ! ?) sebagai satuan penyampaian
                            # terpisah. Jumlah kalimat tersimpan untuk diagnostik
                            # dan siap dihubungkan ke TTS streaming per kalimat
                            # (SentenceTTSPlayer) tanpa menunggu respons selesai.
                            if full_out:
                                self._last_sentence_count = len(
                                    split_sentences(full_out))

                            if self._vision_close_pending:
                                self._vision_close_pending = False
                                self._vision_busy = False
                                async def _cam_close():
                                    await asyncio.sleep(2.0)
                                    self.ui.stop_camera_stream()
                                    self._vision_watch.resume()
                                self._keep_task(asyncio.create_task(_cam_close()))

                    if response.tool_call:
                        fn_responses = []
                        for fc in response.tool_call.function_calls:
                            print(f"[NEXUS] 📞 {fc.name}")
                            fr = await self._execute_tool(fc)
                            fn_responses.append(fr)
                        await self.session.send_tool_response(
                            function_responses=fn_responses
                        )
                        await self._flush_pending_vision()
        except Exception as e:
            print(f"[NEXUS] ❌ Recv: {e}")
            traceback.print_exc()
            raise

    async def _play_audio(self):
        print("[NEXUS] 🔊 Play started")

        _spk_name = get_output_device()
        _spk_dev  = audio_devices.resolve(_spk_name, "output")
        if _spk_dev is not None:
            print(f"[NEXUS] 🔊 Output device: {_spk_name}")

        def _open_spk(dev):
            st = sd.RawOutputStream(
                samplerate=RECEIVE_SAMPLE_RATE,
                channels=CHANNELS,
                dtype="int16",
                blocksize=CHUNK_SIZE,
                device=dev,
            )
            st.start()
            return st

        try:
            stream = _open_spk(_spk_dev)
        except Exception as _e:
            if _spk_dev is None:
                raise
            print(f"[NEXUS] ⚠️  Output device '{_spk_name}' failed: {_e} — using default")
            self.ui.write_log(f"SYS: Speaker '{_spk_name}' tidak tersedia — memakai bawaan sistem.")
            stream = _open_spk(None)

        try:
            lat = float(getattr(stream, "latency", 0.0) or 0.0)
            if 0.0 < lat < 1.0:
                self._out_latency = lat
            print(f"[NEXUS] 🔊 Output latency {self._out_latency*1000:.0f} ms "
                  f"→ echo tail {(self._out_latency + _TAIL_MARGIN)*1000:.0f} ms")
        except Exception:
            pass

        self._play_stream = stream
        _underrun_ts = 0.0

        try:
            while True:
                try:
                    chunk = await asyncio.wait_for(
                        self.audio_in_queue.get(),
                        timeout=0.1
                    )
                except asyncio.TimeoutError:
                    if (
                        self._turn_done_event
                        and self._turn_done_event.is_set()
                        and self.audio_in_queue.empty()
                    ):
                        self.set_speaking(False)
                        self._turn_done_event.clear()
                        _underrun_ts = 0.0
                    elif self._is_speaking and _underrun_ts == 0.0:
                        _underrun_ts = time.monotonic() - 0.1
                    continue

                if _underrun_ts > 0.0:
                    _ur_ms = (time.monotonic() - _underrun_ts) * 1000.0
                    if _ur_ms > 200.0:
                        print(f"[NEXUS] [PLAY UNDERRUN] {_ur_ms:.0f} ms (chunk={len(chunk)}, q={self.audio_in_queue.qsize()})")
                    _underrun_ts = 0.0

                # Bila interrupt()/sinyal server memanggil stream.abort(),
                # hidupkan lagi stream sebelum menulis chunk berikutnya.
                if self._play_aborted:
                    self._play_aborted = False
                    try:
                        stream.start()
                    except Exception:
                        pass

                epoch = self._play_epoch
                with self._speaking_lock:
                    was_speaking = self._is_speaking
                self.set_speaking(True)

                batch = bytearray(chunk)
                if not was_speaking:
                    # Prebuffer awal (~300 ms @ 24kHz int16, tunggu maks 250 ms)
                    # agar jitter jaringan Gemini Live tidak memotong suku kata.
                    deadline = time.monotonic() + 0.25
                    while len(batch) < 14400 and time.monotonic() < deadline:
                        if epoch != self._play_epoch:
                            break
                        if self._turn_done_event and self._turn_done_event.is_set() and self.audio_in_queue.empty():
                            break
                        rem = max(0.01, deadline - time.monotonic())
                        try:
                            more = await asyncio.wait_for(
                                self.audio_in_queue.get(), timeout=min(0.05, rem)
                            )
                            batch.extend(more)
                        except asyncio.TimeoutError:
                            continue

                while len(batch) < 19200:
                    try:
                        batch.extend(self.audio_in_queue.get_nowait())
                    except asyncio.QueueEmpty:
                        break

                if epoch != self._play_epoch:
                    # dibatalkan saat batching — buang batch ini
                    continue

                try:
                    pcm = np.frombuffer(bytes(batch), dtype=np.int16)
                    hop = _VIS_HOP / RECEIVE_SAMPLE_RATE
                    frames = _pcm_visemes(pcm, sr=RECEIVE_SAMPLE_RATE)
                    now = time.time()
                    horizon = self._out_latency + _CURSOR_SLACK
                    if not (now <= self._play_cursor <= now + horizon):
                        self._play_cursor = now + _FIRST_SOUND
                    at = self._play_cursor
                    self._play_cursor += pcm.size / RECEIVE_SAMPLE_RATE
                    if frames:
                        frames = self._visemes.frames(frames, hop)
                        self.ui.push_visemes(frames, hop, at)
                        self._out_level = max(f[0] for f in frames)
                        self._echo.note_output(pcm, RECEIVE_SAMPLE_RATE,
                                               self._out_level)
                    else:
                        lvl = _pcm_level(pcm)
                        self.ui.set_audio_level(lvl)
                        self._out_level = lvl
                        self._echo.note_output(pcm, RECEIVE_SAMPLE_RATE, lvl)
                except Exception:
                    pass

                if epoch != self._play_epoch:
                    continue

                try:
                    await asyncio.to_thread(stream.write, bytes(batch))
                except asyncio.CancelledError:
                    break
                except Exception:
                    if self._play_aborted:
                        continue          # abort dari interrupt() — lanjut
                    break
        except Exception as e:
            print(f"[NEXUS] ❌ Play: {e}")
            raise
        finally:
            self.set_speaking(False)
            self._play_stream = None
            stream.stop()
            stream.close()

    # ── Morning briefing ─────────────────────────────────────────────────────

    async def _send_startup_briefing(self, options: dict | None = None) -> None:
        memory   = load_memory()
        identity = memory.get("identity", {})

        def _val(k: str) -> str:
            e = identity.get(k, {})
            return (e.get("value", "") if isinstance(e, dict) else str(e)).strip()

        lang = _val("language")
        name = _val("name")
        time_str = datetime.now().strftime("%H:%M")

        options   = options or {}
        want_news = options.get("news", True) is not False
        topic     = str(options.get("news_topic") or "").strip()
        if not topic or topic.lower() == "top world news today":
            topic = "berita terkini Indonesia hari ini"
        extra     = str(options.get("extra") or "").strip()

        loop = asyncio.get_event_loop()
        news_future = (loop.run_in_executor(None, _fetch_news_sync, topic)
                       if want_news else None)

        await asyncio.sleep(0.3)
        if not self.session:
            return

        lang_clause = (f" Speak this greeting in {lang}, then follow the "
                       f"user's own language from their first reply onward."
                       if lang else "")
        name_clause = f" Address the user as {name}." if name else ""

        last = await asyncio.to_thread(pop_last_session)
        session_clause = ""
        if last:
            try:
                _delta = (datetime.now() - datetime.strptime(last["date"], "%Y-%m-%d")).days
                _when  = "earlier today" if _delta == 0 else ("yesterday" if _delta == 1 else f"{_delta} days ago")
            except Exception:
                _when = "last time"
            session_clause = (
                f" Also briefly and naturally mention that {_when}: {last['summary']}"
            )

        p1 = (
            f"Greet the user warmly, mention it is {time_str}"
            f"{', and say you are fetching the news now' if want_news else ''}.{session_clause} "
            f"Keep it to 2 short sentences max. Do not call any tools.{lang_clause}{name_clause}"
        )

        if self._turn_done_event:
            self._turn_done_event.clear()

        await self.session.send_client_content(
            turns={"role": "user", "parts": [{"text": p1}]},
            turn_complete=True,
        )
        print("[NEXUS] Briefing phase 1 (greeting) sent.")
        if not want_news and not extra:
            return

        async def _deliver_news():
            try:
                lang_str = (f" Speak in {lang} unless the user has since "
                            f"spoken another language, in which case use theirs."
                            if lang else "")

                news_done   = asyncio.wrap_future(news_future) if news_future else None
                turn_waited = False
                if self._turn_done_event:
                    try:
                        await asyncio.wait_for(self._turn_done_event.wait(), timeout=6.0)
                        turn_waited = True
                    except asyncio.TimeoutError:
                        pass

                if turn_waited:
                    await asyncio.sleep(0.8)
                else:
                    await asyncio.sleep(1.0)

                news_text = ""
                if news_done is not None:
                    try:
                        news_text = await asyncio.wait_for(news_done, timeout=8.0)
                    except Exception as e:
                        self.ui.write_log(f"SYS: Pengambilan berita gagal/kehabisan waktu: {e!r}")
                        news_text = ""

                if not self.session:
                    return

                extra_clause = (f"\n\nThen also do this, which the user asked to be part of "
                                f"their briefing: {extra} — you may use tools for it."
                                if extra else "")
                no_tools = "" if extra else " Do not call any tools."

                failed = (not news_text) or news_text.startswith(
                    ("No news found", "Search failed", "Please provide")
                )
                if not want_news:
                    p2 = (f"[BRIEFING] The user asked for this to be part of their briefing: "
                          f"{extra} — do it now, using tools if it needs them.{lang_str}")
                elif not failed:
                    default_topic = topic.lower() in ("top world news today", "berita terkini indonesia hari ini")
                    self.ui.show_content("BERITA — berita terkini Indonesia hari ini" if default_topic else "BERITA",
                                         news_text)

                    p2 = (
                        f"[BRIEFING] Here are today's news headlines ({topic}):\n{news_text}\n\n"
                        "Pick ONE headline, summarise it in one sentence, then say the full list "
                        f"is displayed on screen.{no_tools}{extra_clause}{lang_str}"
                    )
                else:
                    self.ui.write_log(
                        f"SYS: Berita tidak tersedia — backend mengembalikan: {news_text[:120]!r}"
                    )
                    p2 = (
                        "News headlines could not be fetched right now. "
                        f"Let the user know briefly.{extra_clause}{lang_str}"
                    )

                await self.session.send_client_content(
                    turns={"role": "user", "parts": [{"text": p2}]},
                    turn_complete=True,
                )
                print("[NEXUS] Briefing phase 2 (news) sent.")
            except Exception as e:
                print(f"[Briefing] Phase 2 error: {e}")
                print(f"[NEXUS] Briefing phase 2 failed: {e}")
                self.ui.write_log("SYS: Tidak dapat mengambil berita untuk ringkasan.")

        self._keep_task(asyncio.create_task(_deliver_news()))

    # ── Session memory ───────────────────────────────────────────────────────

    async def _save_session_summary(self) -> None:
        log = self._session_log
        if len(log) < 3:
            return
        self._session_log = []

        memory = load_memory()
        lang_entry = memory.get("identity", {}).get("language", {})
        lang = (lang_entry.get("value", "") if isinstance(lang_entry, dict) else str(lang_entry)).strip()
        lang = lang or "English"

        convo = "\n".join(log[-40:])
        prompt = (
            f"Summarize this conversation in 1-2 sentences in {lang}. "
            "Focus on what the user accomplished or discussed. "
            "Output ONLY the summary text, nothing else:\n\n" + convo
        )
        try:
            from core import gemini
            summary = await asyncio.to_thread(
                gemini.text, prompt, gemini.SMART, None, 30_000,
            )
            if summary:
                save_session_summary(summary, lang)
        except Exception as e:
            print(f"[Memory] ⚠️ Session summary failed: {e}")

    # ── System monitor ───────────────────────────────────────────────────────

    async def _run_system_monitor(self) -> None:
        while True:
            await asyncio.sleep(10)
            alert = await asyncio.to_thread(self._sys_monitor.check)
            if not alert or not self.session or not self._awake:
                continue
            with self._speaking_lock:
                speaking = self._is_speaking
            if speaking or (time.monotonic() - self._last_user_speech) < 10:
                continue
            try:
                await self.session.send_client_content(
                    turns={"role": "user", "parts": [{"text": alert}]},
                    turn_complete=True,
                )
            except Exception as e:
                print(f"[Monitor] ⚠️ Could not send alert: {e}")

    # ── Background monitor ───────────────────────────────────────────────────

    async def _run_background_monitor(self) -> None:
        await asyncio.sleep(300)
        while True:
            if self.session and self._awake:
                with self._speaking_lock:
                    speaking = self._is_speaking
                recent_speech = (time.monotonic() - self._last_user_speech) < 30
                if not speaking and not recent_speech:
                    try:
                        alerts = await asyncio.to_thread(monitor_check_all)
                        memory = load_memory()
                        lang_e = memory.get("identity", {}).get("language", {})
                        lang   = (lang_e.get("value", "") if isinstance(lang_e, dict) else str(lang_e)).strip() or "English"
                        for alert in alerts:
                            msg = (
                                f"{alert}\n\n"
                                f"Inform the user about this development naturally in {lang}. "
                                "One brief sentence only."
                            )
                            await self.session.send_client_content(
                                turns={"role": "user", "parts": [{"text": msg}]},
                                turn_complete=True,
                            )
                            print("[NEXUS] Monitor alert sent.")
                            await asyncio.sleep(6)
                    except Exception as e:
                        print(f"[Monitor] ⚠️ Background check error: {e}")
            await asyncio.sleep(1800)

    # ── Proactive mode ───────────────────────────────────────────────────────

    async def _run_proactive_mode(self) -> None:
        while True:
            await asyncio.sleep(60)

            if not self.session or not self._awake:
                continue

            with self._speaking_lock:
                speaking = self._is_speaking
            if speaking:
                continue

            if not self._proactive.should_trigger(self._last_user_speech):
                continue

            self._proactive.mark_triggered()

            try:
                memory       = await asyncio.to_thread(load_memory)
                monitors     = await asyncio.to_thread(list_monitors)
                recent_turns = self._session_log[-8:] if self._session_log else []
                prompt = self._proactive.build_prompt(
                    memory       = memory,
                    monitors     = monitors or None,
                    recent_turns = recent_turns or None,
                )
                await self.session.send_client_content(
                    turns={"role": "user", "parts": [{"text": prompt}]},
                    turn_complete=True,
                )
                print("[NEXUS] Proactive check-in.")
            except Exception as e:
                print(f"[Proactive] ⚠️ {e}")

    # ── Phone audio relay ────────────────────────────────────────────────────

    async def _relay_phone_audio(self) -> None:
        q = self._dashboard._phone_audio_queue
        while True:
            try:
                chunk = await asyncio.wait_for(q.get(), timeout=1.0)
            except asyncio.TimeoutError:
                self._phone_active = False
                continue
            self._phone_active = True
            with self._speaking_lock:
                speaking = self._is_speaking
            if not speaking and not self.ui.muted:
                try:
                    self.out_queue.put_nowait(chunk)
                except asyncio.QueueFull:
                    # Antrean audio penuh — jangan bisu. Buang satu chunk terlama
                    # lalu masukkan yang baru, dan catat ke log supaya kelihatan
                    # di panel aktivitas bukan tenggelam diam-diam.
                    try:
                        self.out_queue.get_nowait()
                    except asyncio.QueueEmpty:
                        pass
                    try:
                        self.out_queue.put_nowait(chunk)
                    except asyncio.QueueFull:
                        self.ui.write_log("SYS: [Audio] Antrean output penuh, chunk dilewati.")

    def _on_phone_connected(self) -> None:
        self.ui.write_log("SYS: Ponsel terhubung lewat Dasbor Remote.")
        self.ui.notify_phone_connected()

    # ── dashboard command relay ──────────────────────────────────────────────

    async def _process_dashboard_commands(self) -> None:
        while True:
            try:
                text = await asyncio.wait_for(
                    self._dashboard._command_queue.get(), timeout=0.5
                )
                if not text:
                    continue
                if inputlock.held():
                    print("[Dashboard] Command refused: this computer is locked")
                    continue
                for _ in range(80):
                    if self.session:
                        break
                    await asyncio.sleep(0.1)
                if self.session:
                    if self._wake_enabled and not self._awake:
                        self.wake(reason="perintah jarak jauh")
                    await self.session.send_client_content(
                        turns={"role": "user", "parts": [{"text": text}]},
                        turn_complete=True,
                    )
                    self.ui.write_log(f"[Web]: {text}")
                else:
                    print(f"[Dashboard] Dropped command (no session): {text}")
            except asyncio.TimeoutError:
                pass
            except Exception as e:
                print(f"[Dashboard] Command error: {e}")
                await asyncio.sleep(0.5)

    # ── main loop ────────────────────────────────────────────────────────────

    def _engine_mode(self) -> str:
        try:
            from memory.config_manager import get_provider_mode
            return get_provider_mode()
        except Exception:
            return "gemini"

    def _resolve_local_llm(self):
        """Bangun LLM yang benar-benar berada di jaringan lokal."""
        from memory.config_manager import get_pipeline, get_provider_config, get_providers
        from providers import registry
        from providers.llm_openai import _is_own_hardware

        candidates = []
        pipe_id = str(get_pipeline().get("llm") or "").strip()
        creds = get_providers().get("creds") or {}

        def add(pid: str, cfg: dict):
            pid = str(pid or "").strip()
            if not pid or any(old[0] == pid for old in candidates):
                return
            decl = registry.get_declaration(pid)
            if not decl or decl.get("kind") != "llm":
                return
            merged = dict(registry.defaults(pid))
            merged.update(cfg or {})
            entry = registry.catalog_entry(pid)
            local = entry.get("local") is True or _is_own_hardware(
                str(merged.get("base_url") or ""))
            if local:
                candidates.append((pid, merged))

        if pipe_id:
            add(pipe_id, get_provider_config(pipe_id))
        for pid, cfg in creds.items():
            add(pid, cfg)
        try:
            from core import llm_client
            url, model = llm_client.get_llm_settings()
            if _is_own_hardware(url):
                pid = ("openai_compat@ollama"
                       if llm_client.get_llm_provider() == "ollama"
                       else "openai_compat@custom")
                candidates.append((pid, {"base_url": url, "model": model}))
        except Exception:
            pass

        for pid, cfg in candidates:
            try:
                llm = registry.build(pid, cfg)
                try:
                    models = llm.models(timeout=3)
                except Exception:
                    models = []
                if models:
                    wanted = str(cfg.get("model") or "").strip()
                    selected = next((m for m in models if m == wanted), None)
                    selected = selected or next(
                        (m for m in models if wanted and m.startswith(wanted + ":")), None)
                    llm.model = selected or models[0]
                elif not llm.model:
                    continue
                return llm
            except Exception as e:
                print(f"[NEXUS] Local LLM {pid} unavailable: {e}")
        raise RuntimeError("no reachable local language model is configured")

    def _resolve_offline_parts(self):
        """Pilih STT lokal, LLM lokal, dan TTS lokal untuk mode cadangan."""
        from providers import registry

        llm = self._resolve_local_llm()
        stt = _LocalWhisperSTT()
        tts = None
        try:
            tts = registry.build("system_tts@system", {"log": self.ui.write_log})
        except Exception as e:
            print(f"[NEXUS] System TTS unavailable: {e}")
        if tts is None:
            try:
                from memory.config_manager import get_provider_config
                cfg = dict(get_provider_config("piper@piper"))
                cfg["log"] = self.ui.write_log
                tts = registry.build("piper@piper", cfg)
            except Exception as e:
                print(f"[NEXUS] Piper TTS unavailable: {e}")
        if tts is None:
            raise RuntimeError("no local speech output is available")
        self._offline_parts = {"llm": llm, "stt": stt, "tts": tts}
        caps = dict(getattr(llm, "caps", {}) or {})
        caps["audio_out"] = True
        return caps

    def _resolve_engine_caps(self):
        if self._offline_mode or self._force_local:
            try:
                return self._resolve_offline_parts()
            except Exception as e:
                self.ui.write_log(f"ERR: Cadangan lokal tidak tersedia - {e}")
                return None
        if self._engine_mode() != "pipeline":
            return None
        try:
            from memory.config_manager import get_pipeline, get_provider_config
            from providers import registry

            pipe = get_pipeline()
            llm_id = str(pipe.get("llm") or "").strip()
            if not llm_id:
                raise RuntimeError("no language model is chosen")
            missing = registry.missing_fields(llm_id, get_provider_config(llm_id))
            if missing:
                raise RuntimeError(f"{llm_id} needs: {', '.join(missing)}")
            llm = registry.build(llm_id, get_provider_config(llm_id))

            from memory.config_manager import save_provider_config
            ensure = getattr(llm, "ensure_vision_known", None)
            if ensure is not None:
                try:
                    seen = ensure(lambda v, _id=llm_id: save_provider_config(_id, v))
                    self.ui.write_log(
                        f"SYS: {llm_id} "
                        + ("bisa melihat gambar." if seen else "hanya teks."))
                except Exception as e:
                    print(f"[NEXUS] vision check skipped: {e}")

            caps = dict(getattr(llm, "caps", {}) or {})
            caps["audio_out"] = bool(str(pipe.get("tts") or "").strip())
            return caps
        except Exception as e:
            note = (f"SYS: mesin lokal tidak tersedia ({e}) — memakai Gemini Live."
                    if _gemini_usable() else f"SYS: mesin lokal tidak tersedia ({e}).")
            if note != getattr(self, "_engine_fail_said", ""):
                self._engine_fail_said = note
                self.ui.write_log(note)
            print(f"[NEXUS] Pipeline engine unavailable: {e}")
            return None

    @asynccontextmanager
    async def _open_session(self, live_model: str, config):
        if self._engine_caps is None:
            client = genai.Client(
                api_key=_get_api_key(),
                http_options={"api_version":
                              "v1alpha" if self._enhanced_live else "v1beta"},
            )
            async with client.aio.live.connect(model=live_model,
                                               config=config) as session:
                yield session
            return

        from providers.engine_pipeline import PipelineEngine

        if self._offline_parts:
            llm = self._offline_parts["llm"]
            stt = self._offline_parts["stt"]
            tts = self._offline_parts["tts"]
        else:
            from memory.config_manager import get_pipeline, get_provider_config
            from providers import registry
            pipe = get_pipeline()

            def part(slot):
                pid = str(pipe.get(slot) or "").strip()
                if not pid:
                    return None
                cfg = dict(get_provider_config(pid))
                cfg["log"] = self.ui.write_log
                return registry.build(pid, cfg)

            llm, stt, tts = part("llm"), part("stt"), part("tts")

        engine = PipelineEngine(llm, stt, tts,
                                config=config, log=self.ui.write_log)
        engine.auto_turn = not self._ptt_enabled
        self._engine = engine
        try:
            yield engine
        finally:
            self._engine = None
            await engine.close()

    async def run(self):
        self._loop = asyncio.get_event_loop()
        self._reconnect_event = asyncio.Event()

        confirm_gate.bind(
            show = self.ui.show_confirm,
            hide = self.ui.hide_confirm,
            log  = self.ui.write_log,
        )
        set_trim_notifier(self.ui.write_log)

        audio_devices.configure(SEND_SAMPLE_RATE, RECEIVE_SAMPLE_RATE)
        audio_devices.prefetch()
        try:
            self._tk.after(0, self._optimizer.start)
        except Exception as e:
            print(f"[Optimizer] start failed: {e}")

        # DashboardServer dinonaktifkan sementara untuk meringankan beban latar belakang
        # (aktifkan kembali jika membutuhkan kontrol AMI lewat HP).
        self._dashboard = None

        # WhatsApp Bridge autostart (ATUR → WHATSAPP BRIDGE → MULAI SAAT
        # APLIKASI NYALA). Spawn on a thread so a slow disk never delays the
        # first connection; status arrives through the log subscription.
        try:
            from core import bridge_manager
            mgr = bridge_manager.manager()
            if mgr.autostart_enabled():
                threading.Thread(target=mgr.start, daemon=True,
                                 name="wa-bridge-autostart").start()
        except Exception as e:
            print(f"[WA-Bridge] autostart skipped: {e}")

        while True:
            try:
                self._ensure_executor()
                print("[NEXUS] Connecting...")
                self.ui.set_state("THINKING")
                global LIVE_MODEL
                LIVE_MODEL = _gemini.live_model()
                live_model = LIVE_MODEL
                print(f"[NEXUS] Live model: {live_model}")

                _resumed_with = self._resume_handle is not None

                self._engine_caps = self._resolve_engine_caps()
                if self._engine_caps is None and (
                        self._offline_mode or self._force_local):
                    if not getattr(self, "_no_engine_said", False):
                        self._no_engine_said = True
                        self.ui.write_log(
                            "SYS: Live tidak tersedia dan cadangan lokal belum siap — "
                            "buka ⚙ → MESIN & PENYEDIA AI, pilih model lokal, lalu "
                            "pastikan server lokal berjalan. Tool lokal tetap bisa dipakai "
                            "lewat perintah teks.")
                    self.ui.set_state("SLEEPING")
                    await asyncio.sleep(5)
                    continue
                if self._engine_caps is None and not _gemini_usable():
                    if not getattr(self, "_no_engine_said", False):
                        self._no_engine_said = True
                        self.ui.write_log(
                            "SYS: Belum ada kunci Gemini maupun mesin lokal — buka ⚙ → "
                            "MESIN & PENYEDIA AI dan pilih RAKITAN SENDIRI, atau tambahkan kunci Gemini.")
                    self.ui.set_state("SLEEPING")
                    await asyncio.sleep(5)
                    continue
                self._no_engine_said = False
                config = self._build_config()

                async with (
                    self._open_session(live_model, config) as session,
                    asyncio.TaskGroup() as tg,
                ):
                    _orig_send = session.send_client_content

                    async def _send_and_arm(*a, **kw):
                        # A client-content turn is a new user task. Tool
                        # responses use send_tool_response(), so they do not
                        # reset the four-step mini-loop.
                        self._tool_loop.start()
                        result = await _orig_send(*a, **kw)
                        self._arm_stall()
                        return result

                    session.send_client_content = _send_and_arm

                    self.session          = session
                    self.audio_in_queue   = asyncio.Queue(maxsize=400)
                    self.out_queue        = asyncio.Queue(maxsize=200)
                    self._turn_done_event = asyncio.Event()
                    self._rx_deadline     = None

                    self._pending_vision       = None
                    self._vision_cam_active    = False
                    self._vision_close_pending = False
                    self._vision_busy          = False
                    self._vision_last_time     = 0.0
                    self._interrupted          = False
                    self._barge_in.configure(get_barge_in())
                    self._barge_in.reset()
                    self._play_epoch          += 1
                    self._play_aborted         = False

                    print("[NEXUS] Connected.")
                    if _resumed_with:
                        self.ui.write_log("SYS: Tersambung kembali — percakapan dipulihkan.")

                    first_connect = not getattr(self, "_connected_once", False)
                    self._connected_once = True
                    wake_ok = False
                    if self._wake_enabled:
                        wake_ok = await asyncio.to_thread(self._ensure_wake_detector)
                        if not wake_ok:
                            self.ui.write_log(
                                "SYS: Kata panggilan gagal dimulai — mendengar seperti biasa. "
                                "Matikan lalu nyalakan KATA PANGGILAN di KONTROL untuk mengaturnya lagi.")
                    if self._wake_enabled and wake_ok and (first_connect or not self._awake):
                        self._awake = False
                        self.ui.set_state("SLEEPING")
                        self.ui.write_log("SYS: Sistem terhubung (mode tidur). Ucapkan kata panggilan untuk mengaktifkan.")
                    else:
                        self._awake = True
                        self.ui.set_state("LISTENING")
                        self.ui.write_log("SYS: Sistem terhubung (daring).")

                    if not self._platform_notes_shown:
                        self._platform_notes_shown = True
                        try:
                            from core import platform_support
                            for _line in platform_support.describe_for_user(
                                    platform_support.detect()):
                                self.ui.write_log(_line)
                        except Exception as _e:
                            print(f"[Platform] capability notes unavailable: {_e}")

                    if self._dashboard:
                        await self._dashboard.broadcast({"type": "status", "state": "active"})

                    self._reconnect_event.clear()
                    tg.create_task(self._watch_reconnect())
                    tg.create_task(self._watch_stall())
                    tg.create_task(self._send_realtime())
                    tg.create_task(self._listen_audio())
                    tg.create_task(self._receive_audio())
                    tg.create_task(self._play_audio())
                    tg.create_task(self._run_system_monitor())
                    if self._routines is None:
                        tg.create_task(self._run_background_monitor())
                        tg.create_task(self._run_proactive_mode())
                    tg.create_task(self._run_sleep_watch())
                    # _vision_watch.stream_loop dinonaktifkan sementara untuk meringankan beban latar belakang
                    # self._vision_watch._loop = asyncio.get_running_loop()
                    # tg.create_task(self._vision_watch.stream_loop(lambda: self.session))
                    if self._dashboard:
                        tg.create_task(self._relay_phone_audio())

                    if self._engine is not None:
                        tg.create_task(self._engine.warmup())

                    if self._routines is not None:
                        self._routines.session_started(self._awake)
                    elif not self._briefing_sent and get_brief_enabled() and self._awake:
                        self._briefing_sent = True
                        tg.create_task(self._send_startup_briefing())

            except KeyboardInterrupt:
                raise
            except SystemExit:
                raise
            except BaseException as e:
                if _is_reconnect_signal(e):
                    print("[NEXUS] Voluntary reconnect requested.")
                    if not _keep_context_of(e):
                        self._resume_handle = None
                    self._conn_backoff = 0
                    continue

                if _resumed_with and (
                    "resum" in str(e).lower()
                    or "handle" in str(e).lower()
                    or "INVALID_ARGUMENT" in str(e)
                    or "NOT_FOUND" in str(e)
                ):
                    print("[NEXUS] 🔗 Resumption handle rejected — starting a fresh session")
                    self.ui.write_log("SYS: Percakapan tidak dapat dipulihkan — memulai sesi baru.")
                    self._resume_handle = None
                    self._conn_backoff = 0
                    continue

                err_str = str(e)
                print(f"[NEXUS] Error ({type(e).__name__}): {e}")
                traceback.print_exc()

                if _gemini.note_live_failure(live_model, err_str):
                    self._live_failures += 1
                    if self._live_failures >= 2:
                        self._force_local = True
                        self.ui.write_log(
                            "SYS: Model Live terus gagal — beralih ke LLM lokal."
                        )
                        continue
                    nxt = _gemini.live_model()
                    self.ui.write_log(
                        f"SYS: Beralih ke {nxt.split('/')[-1]} — model sebelumnya "
                        f"kehabisan kuota."
                        if nxt != live_model else
                        "SYS: Semua model live kena batas laju — mencoba lagi.")
                    self._conn_backoff = 0 if nxt != live_model else 15
                    if nxt == live_model:
                        await asyncio.sleep(self._conn_backoff)
                    continue

                if getattr(self, "_tool_behavior_ok", True) and (
                    "behavior" in err_str.lower()
                    or "scheduling" in err_str.lower()
                ):
                    self._tool_behavior_ok = False
                    self.ui.write_log(
                        "SYS: Versi API ini tidak mengenal penanda tool — "
                        "tersambung lagi tanpa itu."
                    )
                    print("[NEXUS] Tool behavior rejected — reconnecting without it.")
                    continue

                if getattr(self, "_in_lang_ok", True) and (
                    "language_code" in err_str.lower()
                    or "transcription" in err_str.lower()
                ):
                    self._in_lang_ok = False
                    print(f"[NEXUS] ⚠️  input_audio_transcription(id-ID) rejected by server: {err_str[:180]}")
                    continue

                if self._tuned_live and (
                    "INVALID_ARGUMENT" in err_str
                    or "Unknown name" in err_str
                    or "unexpected keyword" in err_str
                    or "realtime_input" in err_str.lower()
                    or "media_resolution" in err_str.lower()
                    or "thinking" in err_str.lower()
                ):
                    self._tuned_live = False
                    print("[NEXUS] Live tuning rejected — reconnecting without it.")
                    continue

                if self._enhanced_live and (
                    "INVALID_ARGUMENT" in err_str
                    or "proactiv" in err_str.lower()
                    or "Unknown name" in err_str
                    or "unexpected keyword" in err_str
                ):
                    self._enhanced_live = False
                    self.ui.write_log(
                        "SYS: Audio proaktif tidak tersedia — menyambung ulang tanpanya."
                    )
                    continue

                if "API key not valid" in err_str or "1007" in err_str:
                    self.ui.write_log("ERR: Kunci API tidak valid — silakan masukkan ulang kunci Anda.")
                    self.ui.set_state("SLEEPING")
                    self.ui.prompt_reconfig()
                    while not self.ui._win._ready:
                        await asyncio.sleep(1)
                    print("[NEXUS] New API key saved — reconnecting...")
                    self._conn_backoff = 3
                    continue

                is_net_err = any(k in err_str for k in (
                    "TimeoutError", "timed out", "getaddrinfo", "CancelledError",
                    "ConnectionRefusedError", "OSError", "Cannot connect",
                ))
                if is_net_err:
                    self._live_failures += 1
                    if self._live_failures >= 2:
                        self._force_local = True
                        self._offline_mode = True
                        self._conn_backoff = 0
                        self.ui.write_log(
                            "SYS: Koneksi internet gagal berulang — masuk mode "
                            "offline dan memakai mesin lokal."
                        )
                        continue
                    _conn_backoff = min(getattr(self, "_conn_backoff", 3) * 2, 60)
                    self._conn_backoff = _conn_backoff
                    self.ui.write_log(
                        f"NET: Koneksi gagal — mencoba lagi dalam {_conn_backoff} dtk. "
                        "(mungkin perlu VPN)"
                    )
                else:
                    self._conn_backoff = 3
            finally:
                self.session = None
                if len(self._session_log) >= 3:
                    self._keep_task(asyncio.create_task(self._save_session_summary()))

            self.set_speaking(False)
            self.ui.set_state("SLEEPING")

            if self._dashboard:
                await self._dashboard.broadcast({"type": "status", "state": "sleeping"})

            delay = getattr(self, "_conn_backoff", 3)
            print(f"[NEXUS] Reconnecting in {delay}s...")
            await asyncio.sleep(delay)

def _exit_process(code: int = 0) -> None:
    import atexit
    import os as _os
    try:
        atexit._run_exitfuncs()
    except Exception:
        pass
    try:
        sys.stdout.flush()
        sys.stderr.flush()
    except Exception:
        pass
    _os._exit(code)


def main():
    # ── Single instance ──────────────────────────────────────────────────────
    # Clicking the L.A.T.O.E.L desktop icon while AMI already runs in the
    # system tray must not create a second process/window/session. Probe the
    # running instance first (blocking QLocalSocket, no QApplication yet):
    # if it answers, it has received SHOW and will restore its window — this
    # process exits cleanly before any window, audio stream or Gemini
    # connection is created. A stale socket left by a crash does not answer,
    # so startup proceeds and InstanceGuard (created inside JarvisUI, before
    # MainWindow) clears it and takes over the name.
    try:
        from core.logging_setup import setup_logging
        setup_logging()
    except Exception:
        pass
    try:
        from memory.config_manager import protect_stored_secrets
        protect_stored_secrets()
    except Exception:
        pass

    from core.single_instance import notify_running_instance
    if notify_running_instance():
        print("[NEXUS] AMI sudah berjalan — permintaan SHOW dikirim ke instans "
              "aktif; proses baru keluar.")
        sys.exit(0)

    # The spatial three-column HUD (left 27%: SYSTEM / ACTIVE WINDOWS /
    # TUGAS & RUTINITAS · centre 46%: the ARC CORE / REACTOR / FACE / LOGO
    # canvas in its glass frame with the waveform, state line and the
    # NEURAL / VOICE / MEMORY / NETWORK subsystem strip · right 27%:
    # the chat stream and the taller multi-line message box · bottom dock)
    # is laid out by gui/window.py behind JarvisUI — the side columns are
    # mirror-equal so the centre sits on the window's midline; main.py only
    # starts the session.
    ui = JarvisUI("face.png")
    holder: dict = {}

    def runner():
        ui.wait_for_api_key()
        jarvis = JarvisLive(ui)
        holder["jarvis"] = jarvis
        try:
            asyncio.run(jarvis.run())
        except KeyboardInterrupt:
            print("\n🔴 Mematikan...")

    threading.Thread(target=runner, daemon=True).start()
    ui.root.mainloop()

    # Full quit (tray "Keluar Sepenuhnya" or the OS session ending) — not a
    # hide-to-tray.
    # Free the single-instance name first so an immediate relaunch is never
    # mistaken for a duplicate; aboutToQuit/atexit also cover the other exit
    # paths (shutdown_latoel runs atexit inside _exit_process).
    try:
        ui.instance_guard.release()
    except Exception as e:
        print(f"[SingleInstance] release: {e!r}")

    jarvis = holder.get("jarvis")
    if jarvis is not None:
        try:
            # finish() → _stop_engines() stops the whatsapp-bridge child we
            # own (taskkill /T on Windows), the optimizer, vision watcher,
            # routines and the task engine before the process leaves.
            jarvis.finish()
        except Exception as e:
            print(f"[NEXUS] finish: {e!r}")
    _exit_process(0)

if __name__ == "__main__":
    main()