import json
import os
import platform
import re
import shutil
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

_CNW: dict = (
    {"creationflags": subprocess.CREATE_NO_WINDOW}
    if platform.system() == "Windows" else {}
)

def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


def _get_os() -> str:
    _sys = platform.system()
    if _sys == "Darwin":
        return "mac"
    if _sys == "Linux":
        return "linux"
    return "windows"


def _scripts_dir() -> Path:
    d = Path.home() / ".latoelnexus" / "reminders"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _sanitise(text: str, max_len: int = 200) -> str:
    return (
        text.replace("\\", "")
            .replace('"', "")
            .replace("'", "")
            .replace("\n", " ")
            .replace("\r", "")
            .strip()
    )[:max_len]


# ── Penafsir frasa waktu alami (Indonesia/Jawa) ──────────────────────────────
# Model sering mengirim "besok pagi" apa adanya, dan dulu itu langsung ditolak
# dengan pertanyaan balik padahal maksudnya jelas. Parser ini menafsirkan frasa
# yang paling sering dipakai lebih dulu; kalau benar-benar tidak terbaca, baru
# pengguna ditanya.
_DAY_OFFSETS = {"besok": 1, "sesuk": 1, "suk": 1, "esuk": 1, "lusa": 2}
_SLOT_TIMES = {
    "pagi": "07:00", "esuk": "07:00", "subuh": "04:30",
    "siang": "12:00", "awan": "12:00",
    "sore": "16:00", "petang": "16:00",
    "malam": "19:30", "bengi": "19:30", "night": "19:30",
}
_DURATION_RE = re.compile(r"(\d+)\s*(menit|jam)\s*(lagi|maneh|dari sekarang)?")
_CLOCK_RE = re.compile(r"(?:jam|pukul)?\s*(\d{1,2})[:.](\d{2})|(?:jam|pukul)\s*(\d{1,2})\b")


def _parse_natural_when(text: str) -> datetime | None:
    """'besok pagi' -> besok 07:00, '2 jam lagi' -> sekarang + 2 jam.

    Mengembalikan None kalau tidak ada satu pun petunjuk yang bisa dibaca,
    supaya pemanggil bertanya balik alih-alih menebak tanggal yang salah.
    """
    low = " " + " ".join(str(text or "").lower().split()) + " "
    now = datetime.now()

    m = _DURATION_RE.search(low)
    if m:
        value = int(m.group(1))
        delta = timedelta(minutes=value) if m.group(2) == "menit" else timedelta(hours=value)
        if delta.total_seconds() > 0:
            return (now + delta).replace(second=0, microsecond=0)

    days = next((n for w, n in _DAY_OFFSETS.items() if f" {w} " in low), None)
    slot = next((t for w, t in _SLOT_TIMES.items() if f" {w} " in low), None)

    hour = minute = None
    clock = _CLOCK_RE.search(low)
    if clock:
        try:
            hour = int(clock.group(1) if clock.group(1) is not None else clock.group(3))
            minute = int(clock.group(2) or 0)
        except (TypeError, ValueError):
            hour = minute = None
        if hour is not None and (hour > 23 or minute > 59):
            hour = minute = None
        if hour is not None and hour < 12 and any(
                w in low for w in (" malam ", " sore ", " bengi ", " petang ")):
            hour += 12

    if hour is None and slot:
        hour, minute = int(slot[:2]), int(slot[3:])
    if hour is None and days is None:
        return None
    if hour is None:
        hour, minute = 8, 0

    target = (now + timedelta(days=days or 0)).replace(
        hour=hour, minute=minute, second=0, microsecond=0)
    if target <= now:
        target += timedelta(days=1)
    return target

def _write_notify_script(task_name: str, message: str, os_name: str) -> Path:
    script_path = _scripts_dir() / f"{task_name}.py"
    msg_literal = json.dumps(message)  

    if os_name == "windows":
        notify_block = f"""
message = {msg_literal}
notified = False

try:
    from plyer import notification
    notification.notify(title="J.A.R.V.I.S Reminder", message=message, timeout=15)
    notified = True
except Exception:
    pass

if not notified:
    try:
        from win10toast import ToastNotifier
        ToastNotifier().show_toast("J.A.R.V.I.S Reminder", message, duration=15, threaded=False)
        notified = True
    except Exception:
        pass

if not notified:
    try:
        import subprocess
        subprocess.run(["msg", "*", "/TIME:30", message], check=False)
    except Exception:
        pass

try:
    import winsound
    for freq in [800, 1000, 1200]:
        winsound.Beep(freq, 180)
        import time; time.sleep(0.08)
except Exception:
    pass
"""

    elif os_name == "mac":
        notify_block = f"""
message = {msg_literal}
notified = False

try:
    from plyer import notification
    notification.notify(title="J.A.R.V.I.S Reminder", message=message, timeout=15)
    notified = True
except Exception:
    pass

if not notified:
    try:
        import subprocess
        script = 'display notification "{{}}" with title "J.A.R.V.I.S Reminder"'.format(
            message.replace('"', '')
        )
        subprocess.run(["osascript", "-e", script], check=False)
    except Exception:
        pass
"""

    else:  # linux
        notify_block = f"""
message = {msg_literal}
notified = False

try:
    from plyer import notification
    notification.notify(title="J.A.R.V.I.S Reminder", message=message, timeout=15)
    notified = True
except Exception:
    pass

if not notified:
    try:
        import subprocess
        subprocess.run(
            ["notify-send", "--urgency=normal", "--expire-time=15000",
             "J.A.R.V.I.S Reminder", message],
            check=False
        )
    except Exception:
        pass
"""

    script_body = f"""# Auto-generated by J.A.R.V.I.S reminder — do not edit
import sys, os, pathlib
{notify_block}
# Self-delete after firing
try:
    pathlib.Path(__file__).unlink(missing_ok=True)
except Exception:
    pass
"""
    script_path.write_text(script_body, encoding="utf-8")
    script_path.chmod(0o600)   # owner read/write only
    return script_path

def _schedule_windows(target_dt: datetime, task_name: str,
                      script_path: Path, message: str) -> str:
    python_exe = Path(sys.executable)
    pythonw = python_exe.parent / "pythonw.exe"
    if pythonw.exists():
        python_exe = pythonw

    xml_path = _scripts_dir() / f"{task_name}.xml"
    xml_content = (
        '<?xml version="1.0" encoding="UTF-16"?>\n'
        '<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">\n'
        '  <RegistrationInfo><Description>J.A.R.V.I.S Reminder</Description></RegistrationInfo>\n'
        '  <Triggers><TimeTrigger>\n'
        f'    <StartBoundary>{target_dt.strftime("%Y-%m-%dT%H:%M:%S")}</StartBoundary>\n'
        '    <Enabled>true</Enabled>\n'
        '  </TimeTrigger></Triggers>\n'
        '  <Actions><Exec>\n'
        f'    <Command>{python_exe}</Command>\n'
        f'    <Arguments>"{script_path}"</Arguments>\n'
        '  </Exec></Actions>\n'
        '  <Settings>\n'
        '    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>\n'
        '    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>\n'
        '    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>\n'
        '    <StartWhenAvailable>true</StartWhenAvailable>\n'
        '    <ExecutionTimeLimit>PT5M</ExecutionTimeLimit>\n'
        '    <Enabled>true</Enabled>\n'
        '  </Settings>\n'
        '  <Principals><Principal>\n'
        '    <LogonType>InteractiveToken</LogonType>\n'
        '    <RunLevel>LeastPrivilege</RunLevel>\n'
        '  </Principal></Principals>\n'
        '</Task>'
    )

    xml_path.write_text(xml_content, encoding="utf-16")

    result = subprocess.run(
        ["schtasks", "/Create", "/TN", task_name, "/XML", str(xml_path), "/F"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", **_CNW,
    )

    try:
        xml_path.unlink(missing_ok=True)
    except Exception:
        pass

    if result.returncode != 0:
        script_path.unlink(missing_ok=True)
        err = (result.stderr or result.stdout).strip()
        print(f"[Reminder] ❌ schtasks: {err}")
        return ""

    # Klaim "sudah dijadwalkan" harus dibuktikan: tanya ulang ke Task
    # Scheduler. Tanpa ini, sebuah /Create yang balas 0 tapi tidak terdaftar
    # (izin, XML ditolak) tetap dilaporkan sukses.
    check = subprocess.run(
        ["schtasks", "/Query", "/TN", task_name],
        capture_output=True, text=True, encoding="utf-8", errors="replace", **_CNW,
    )
    if check.returncode != 0:
        detail = (check.stderr or check.stdout).strip()
        print(f"[Reminder] ❌ not registered after create: {detail}")
        subprocess.run(["schtasks", "/Delete", "/TN", task_name, "/F"],
                       capture_output=True, text=True, **_CNW)
        script_path.unlink(missing_ok=True)
        return ""
    print(f"[Reminder] ✅ verified in Task Scheduler: {task_name}")

    return task_name


def _schedule_mac(target_dt: datetime, task_name: str,
                  script_path: Path) -> str:
    agents_dir = Path.home() / "Library" / "LaunchAgents"
    agents_dir.mkdir(parents=True, exist_ok=True)

    label     = f"com.latoelnexus.reminder.{task_name}"
    plist_path = agents_dir / f"{label}.plist"

    plist_content = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>             <string>{label}</string>
  <key>ProgramArguments</key>
  <array>
    <string>{sys.executable}</string>
    <string>{script_path}</string>
  </array>
  <key>StartCalendarInterval</key>
  <dict>
    <key>Year</key>   <integer>{target_dt.year}</integer>
    <key>Month</key>  <integer>{target_dt.month}</integer>
    <key>Day</key>    <integer>{target_dt.day}</integer>
    <key>Hour</key>   <integer>{target_dt.hour}</integer>
    <key>Minute</key> <integer>{target_dt.minute}</integer>
  </dict>
  <key>RunAtLoad</key>         <false/>
  <key>StandardOutPath</key>   <string>/dev/null</string>
  <key>StandardErrorPath</key> <string>/dev/null</string>
</dict>
</plist>
"""
    plist_path.write_text(plist_content, encoding="utf-8")
    plist_path.chmod(0o644)

    result = subprocess.run(
        ["launchctl", "load", str(plist_path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )

    if result.returncode != 0:
        plist_path.unlink(missing_ok=True)
        script_path.unlink(missing_ok=True)
        print(f"[Reminder] ❌ launchctl: {result.stderr.strip()}")
        return ""

    return label


def _schedule_linux(target_dt: datetime, task_name: str,
                    script_path: Path) -> str:

    if shutil.which("systemd-run"):
        on_calendar = target_dt.strftime("%Y-%m-%d %H:%M:00")
        result = subprocess.run(
            [
                "systemd-run",
                "--user",
                f"--on-calendar={on_calendar}",
                f"--unit={task_name}",
                "--",
                sys.executable, str(script_path),
            ],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        if result.returncode == 0:
            return task_name
        print(f"[Reminder] ⚠️ systemd-run failed: {result.stderr.strip()}, trying 'at'")

    if shutil.which("at"):
        at_time = target_dt.strftime("%H:%M %Y-%m-%d")
        cmd_str = f"{sys.executable} {script_path}\n"
        result  = subprocess.run(
            ["at", at_time],
            input=cmd_str, capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        if result.returncode == 0:
            return task_name
        print(f"[Reminder] ❌ at: {result.stderr.strip()}")
        return ""

    print("[Reminder] ❌ Neither systemd-run nor at found on this Linux system.")
    return ""

def reminder(
    parameters: dict,
    response=None,
    player=None,
    session_memory=None,
) -> str:

    date_str = str(parameters.get("date", "") or "").strip()
    time_str = str(parameters.get("time", "") or "").strip()
    when_str = str(parameters.get("when", "") or "").strip()
    message  = str(parameters.get("message", "") or "Reminder").strip()

    # ── Validasi parameter ────────────────────────────────────────────────
    # Message harus non-kosong dan terbatas panjang agar tidak membanjiri
    # skrip notifikasi / Task Scheduler XML.
    if not message:
        return "Pesan reminder tidak boleh kosong."
    if len(message) > 500:
        return "Pesan reminder terlalu panjang (maksimal 500 karakter)."

    # date/time harus dalam format yang valid bila keduanya diisi.
    if date_str or time_str:
        if not date_str:
            return "Date diperlukan bila time diberikan (format YYYY-MM-DD)."
        if not time_str:
            return "Time diperlukan bila date diberikan (format HH:MM)."
        try:
            datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
        except ValueError:
            return "Format date/time tidak valid. Gunakan YYYY-MM-DD dan HH:MM (24 jam)."

    # ISO dulu; kalau model cuma mengirim "besok pagi", itu ditafsirkan di sini
    # alih-alih langsung bertanya balik.
    raw_when = " ".join(p for p in (date_str, time_str, when_str) if p).strip()
    target_dt = None
    if date_str and time_str:
        try:
            target_dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
        except ValueError:
            target_dt = None
    if target_dt is None:
        target_dt = _parse_natural_when(raw_when)
    if target_dt is None:
        return ("I need a date and a time to set a reminder — 'besok pagi', "
                "'nanti malam', or '2 jam lagi' is enough.")

    if target_dt <= datetime.now():
        return "That time has already passed — I can't set a reminder in the past."

    os_name    = _get_os()
    safe_msg   = _sanitise(message)
    if not safe_msg:
        return "Pesan reminder tidak boleh hanya berisi karakter yang dihilangkan."
    task_name  = f"LatoelNexusReminder_{target_dt.strftime('%Y%m%d_%H%M%S')}"

    # The phone copy is made first and independently: if this machine's
    # scheduler fails, the reminder still reaches the phone, and the other way
    # round. Nothing happens here unless the cloud agent is paired.
    phone = _mirror_to_cloud(message, target_dt)
    # The assistant also says it aloud at that moment when it is running — a
    # routine (core/routines), independent of the system notification below.
    phone += _add_spoken_routine(message, target_dt)

    try:
        script_path = _write_notify_script(task_name, safe_msg, os_name)
    except Exception as e:
        return f"Could not prepare the reminder script: {e}{phone}"

    try:
        if os_name == "windows":
            job_id = _schedule_windows(target_dt, task_name, script_path, safe_msg)
        elif os_name == "mac":
            job_id = _schedule_mac(target_dt, task_name, script_path)
        else:
            job_id = _schedule_linux(target_dt, task_name, script_path)
    except Exception as e:
        script_path.unlink(missing_ok=True)
        print(f"[Reminder] ❌ Scheduling exception: {e}")
        return f"Something went wrong while scheduling the reminder.{phone}"

    if not job_id:
        return f"I couldn't register the reminder with the system scheduler.{phone}"

    if player:
        player.write_log(f"[Reminder] ✅ {target_dt:%Y-%m-%d %H:%M} — {safe_msg[:40]}")

    friendly_time = target_dt.strftime("%B %d at %I:%M %p")
    return f"Reminder set for {friendly_time}.{phone}"


def _add_spoken_routine(message: str, target_dt: datetime) -> str:
    try:
        from core.routines import desktop
        eng = desktop.engine()
        if eng is None:
            return ""
        eng.add(name=message[:60] or "Reminder", kind="say", text=message,
                trigger={"type": "time", "rule": {"type": "once", "at_ts": target_dt.timestamp()}},
                source="reminder")
        return " It will also be said aloud at that time while the assistant is running."
    except Exception as e:
        print(f"[Reminder] spoken copy not set: {e}")
        return ""


def _mirror_to_cloud(message: str, target_dt: datetime) -> str:
    """Also schedule the reminder on the cloud body, so it reaches the phone
    over Telegram even if this computer is off at that time.

    Deterministic on purpose: which of two reminder tools a model happens to
    pick must not decide whether the phone hears about it. Returns a sentence
    to append to the result, or "" when no cloud is paired — in which case this
    costs one config read and changes nothing."""
    try:
        from memory.config_manager import get_plugin_config, get_plugin_enabled
        if not (str(get_plugin_config("cloud_agent").get("pair_code") or "").strip()
                and get_plugin_enabled("cloud_agent")):
            return ""
        agent = sys.modules.get("plugins.cloud_agent")
        if agent is None or not hasattr(agent, "mirror_reminder"):
            return ""
        ok, detail = agent.mirror_reminder(message, target_dt.strftime("%Y-%m-%d %H:%M"))
    except Exception as e:
        ok, detail = False, str(e)
    if ok:
        return " It will also be sent to the user's phone over Telegram at that time."
    return f" The phone copy could not be set ({detail}) — only this computer will remind them."


# ── Tool declaration (auto-discovered by core/action_loader.py) ──────────────
TOOL = {
    "name": "reminder",
    "description": (
        "Sets a timed reminder using Windows Task Scheduler. Give 'when' with the "
        "user's own words when they say a phrase ('besok pagi', 'nanti malam', "
        "'2 jam lagi'); give 'date' (YYYY-MM-DD) and 'time' (HH:MM) when an exact "
        "moment is known. The reminder is verified against the scheduler before "
        "it is reported as set."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "when": {
                "type": "STRING",
                "description": "Natural phrase: 'besok pagi', 'besok sore', 'nanti malam', '2 jam lagi'"
            },
            "date": {
                "type": "STRING",
                "description": "Date in YYYY-MM-DD format (optional if 'when' is given)"
            },
            "time": {
                "type": "STRING",
                "description": "Time in HH:MM format (24h, optional if 'when' is given)"
            },
            "message": {
                "type": "STRING",
                "description": "Reminder message text"
            }
        },
        "required": [
            "message"
        ]
    },
    "handler": reminder,
}
