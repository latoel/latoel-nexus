from __future__ import annotations

import json
import os
import sqlite3
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any
from memory.config_manager import get_plugin_config

DEFAULT_BRIDGE_URL = "http://localhost:8080/api"
DEFAULT_DB_PATH = ""

PLUGIN = {
    "name": "whatsapp",
    "description": (
        "Interact with the user's personal WhatsApp account via the local whatsapp-bridge. "
        "Supported actions:\n"
        "- 'list_chats': list recent chats with last message preview and JID.\n"
        "- 'search_contacts': find contacts or groups by name or phone number.\n"
        "- 'list_messages': read recent messages from a specific chat_jid or search by keyword.\n"
        "- 'get_last_interaction': get the latest message exchanged with a contact or JID.\n"
        "- 'send_message': send a text message to a phone number (e.g. '628123456789') or JID. "
        "ALWAYS ask the user for confirmation before sending unless they explicitly instructed to send immediately.\n"
        "- 'send_file': send an image, document, audio, or video file from local disk to a recipient.\n"
        "- 'download_media': download an attachment from a specific message_id and chat_jid.\n"
        "- 'bridge_status': report whether the local whatsapp-bridge background process is running "
        "(status PERLU SCAN QR means the session broke and needs a new QR scan).\n"
        "- 'bridge_start' / 'bridge_stop' / 'bridge_restart': control the whatsapp-bridge background process.\n"
        "- 'bridge_show_qr' / 'bridge_hide_qr': show the QR scan window on screen (when the session "
        "needs a re-scan), or hide it back to the background after scanning."
    ),
    "behavior": "NON_BLOCKING",
    "scheduling": "WHEN_IDLE",
    "tier": "core",
    "brief": "Read, search, and send personal WhatsApp messages, contacts, and files.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action": {
                "type": "STRING",
                "description": (
                    "Action to perform: list_chats | search_contacts | list_messages | "
                    "get_last_interaction | send_message | send_file | download_media | "
                    "bridge_status | bridge_start | bridge_stop | bridge_restart | "
                    "bridge_show_qr | bridge_hide_qr"
                ),
            },
            "query": {
                "type": "STRING",
                "description": "Contact name, phone number, or message keyword to search for.",
            },
            "recipient": {
                "type": "STRING",
                "description": (
                    "Target phone number with country code (e.g. '628123456789', without '+') "
                    "or full WhatsApp JID ('...@s.whatsapp.net' / '...@g.us')."
                ),
            },
            "chat_jid": {
                "type": "STRING",
                "description": "Chat JID (e.g. '628123456789@s.whatsapp.net' or group JID).",
            },
            "message": {
                "type": "STRING",
                "description": "Text content to send when action='send_message'.",
            },
            "file_path": {
                "type": "STRING",
                "description": "Absolute local file path to send when action='send_file'.",
            },
            "message_id": {
                "type": "STRING",
                "description": "Message ID required when action='download_media'.",
            },
            "limit": {
                "type": "INTEGER",
                "description": "Maximum number of rows to return (default 15, max 50).",
            },
        },
        "required": ["action"],
    },
}

PLUGIN_SETTINGS = {
    "namespace": "whatsapp",
    "title": "WhatsApp Bridge Local",
    "fields": [
        {
            "key": "bridge_url",
            "label": "WhatsApp Bridge API URL",
            "type": "text",
            "default": DEFAULT_BRIDGE_URL,
        },
        {
            "key": "db_path",
            "label": "Lokasi File SQLite messages.db",
            "type": "text",
            "default": DEFAULT_DB_PATH,
        },
        {
            "key": "bridge_dir",
            "label": "Folder whatsapp-bridge (kosongkan = cari otomatis)",
            "type": "folder",
            "default": "",
        },
        {
            "key": "bridge_autostart",
            "label": "Jalankan bridge di latar belakang saat aplikasi mulai",
            "type": "toggle",
            "default": False,
        },
        {
            "key": "bridge_auto_restart",
            "label": "Auto-restart bridge saat crash (ditahan otomatis saat PERLU SCAN QR)",
            "type": "toggle",
            "default": True,
        },
        {
            "key": "bridge_log_filter",
            "label": "Saring log bising (status@broadcast, Using existing chat name)",
            "type": "toggle",
            "default": True,
        },
        {
            "key": "bridge_log_patterns",
            "label": "Pola log tambahan yang disaring (pisahkan dengan koma)",
            "type": "text",
            "default": "",
        },
    ],
}


def _resolve_bridge_url() -> str:
    cfg = get_plugin_config("whatsapp")
    url = str(cfg.get("bridge_url") or os.environ.get("WHATSAPP_BRIDGE_URL") or DEFAULT_BRIDGE_URL).strip()
    return url.rstrip("/")


def _resolve_db_path() -> Path | None:
    cfg = get_plugin_config("whatsapp")
    explicit = str(cfg.get("db_path") or os.environ.get("WHATSAPP_DB_PATH") or DEFAULT_DB_PATH).strip()
    if explicit:
        p = Path(explicit).expanduser()
        if p.is_dir():
            p = p / "messages.db"
        if p.exists():
            return p

    try:
        from core.paths import app_dir
        base_dir = app_dir()
    except Exception:
        base_dir = Path(__file__).resolve().parent.parent
    home = Path.home()
    candidates = [
        base_dir / "whatsapp-bridge" / "store" / "messages.db",
        base_dir.parent / "whatsapp-mcp" / "whatsapp-bridge" / "store" / "messages.db",
        home / "whatsapp-mcp" / "whatsapp-bridge" / "store" / "messages.db",
    ]
    for c in candidates:
        if c.exists():
            return c
    return None


def _connect_db() -> sqlite3.Connection:
    db_path = _resolve_db_path()
    if db_path is None:
        raise FileNotFoundError(
            "Database messages.db tidak ditemukan. Pastikan whatsapp-bridge sudah dijalankan "
            "atau periksa path messages.db pada menu Settings -> Plugins -> whatsapp."
        )
    uri = f"file:{db_path.as_posix()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=5.0)
    conn.row_factory = sqlite3.Row
    return conn


def _post_bridge(endpoint: str, payload: dict[str, Any]) -> dict[str, Any]:
    url = f"{_resolve_bridge_url()}/{endpoint.lstrip('/')}"
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15.0) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return json.loads(raw) if raw.strip() else {"success": True}
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Bridge HTTP {e.code}: {err_body or e.reason}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(
            f"Gagal terhubung ke whatsapp-bridge di {url} ({e.reason}). "
            "Pastikan aplikasi Go whatsapp-bridge sedang berjalan."
        ) from e


def _normalize_recipient(recipient: str) -> str:
    r = recipient.strip()
    if not r:
        return ""
    if "@" in r:
        return r
    digits = "".join(ch for ch in r if ch.isdigit())
    if digits.startswith("0"):
        digits = "62" + digits[1:]
    return digits


def _fmt_ts(ts_val: Any) -> str:
    if not ts_val:
        return "-"
    if isinstance(ts_val, (int, float)):
        try:
            sec = ts_val / 1000.0 if ts_val > 1e11 else float(ts_val)
            return datetime.fromtimestamp(sec).strftime("%Y-%m-%d %H:%M")
        except Exception:
            return str(ts_val)
    return str(ts_val)[:16].replace("T", " ")


def _list_chats(limit: int = 15) -> str:
    with _connect_db() as conn:
        rows = conn.execute(
            """
            SELECT
                c.jid,
                COALESCE(NULLIF(c.name, ''), c.jid) AS display_name,
                c.last_message_time,
                m.content AS last_content,
                m.media_type AS last_media,
                m.is_from_me
            FROM chats c
            LEFT JOIN messages m
                ON m.chat_jid = c.jid
                AND m.timestamp = c.last_message_time
            ORDER BY c.last_message_time DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    if not rows:
        return "Belum ada riwayat percakapan di database WhatsApp."

    lines = [f"Daftar {len(rows)} chat WhatsApp terbaru:"]
    for r in rows:
        who = "Anda" if r["is_from_me"] else r["display_name"]
        preview = (r["last_content"] or "").strip()
        if not preview and r["last_media"]:
            preview = f"[{r['last_media']}]"
        preview = (preview[:75] + "...") if len(preview) > 75 else (preview or "(kosong)")
        lines.append(
            f"- {r['display_name']} ({r['jid']}) | {_fmt_ts(r['last_message_time'])} | {who}: {preview}"
        )
    return "\n".join(lines)


def _search_contacts(query: str, limit: int = 15) -> str:
    if not query:
        return "Masukkan nama atau nomor telepon pada parameter 'query'."
    like = f"%{query}%"
    with _connect_db() as conn:
        rows = conn.execute(
            """
            SELECT jid, COALESCE(NULLIF(name, ''), jid) AS display_name, last_message_time
            FROM chats
            WHERE name LIKE ? OR jid LIKE ?
            ORDER BY last_message_time DESC
            LIMIT ?
            """,
            (like, like, limit),
        ).fetchall()

    if not rows:
        return f"Kontak atau grup dengan kata kunci '{query}' tidak ditemukan di riwayat chat."

    lines = [f"Hasil pencarian kontak untuk '{query}':"]
    for r in rows:
        kind = "Grup" if str(r["jid"]).endswith("@g.us") else "Kontak"
        lines.append(f"- [{kind}] {r['display_name']} -> JID: {r['jid']}")
    return "\n".join(lines)


def _list_messages(chat_jid: str = "", query: str = "", limit: int = 20) -> str:
    with _connect_db() as conn:
        clauses = []
        params: list[Any] = []
        if chat_jid:
            clauses.append("m.chat_jid = ?")
            params.append(chat_jid.strip())
        if query:
            clauses.append("m.content LIKE ?")
            params.append(f"%{query.strip()}%")

        where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        params.append(limit)

        rows = conn.execute(
            f"""
            SELECT
                m.id,
                m.chat_jid,
                COALESCE(NULLIF(c.name, ''), m.chat_jid) AS chat_name,
                m.sender,
                m.content,
                m.timestamp,
                m.is_from_me,
                m.media_type
            FROM messages m
            LEFT JOIN chats c ON c.jid = m.chat_jid
            {where_sql}
            ORDER BY m.timestamp DESC
            LIMIT ?
            """,
            tuple(params),
        ).fetchall()

    if not rows:
        return "Tidak ada pesan yang cocok ditemukan."

    rows = list(reversed(rows))
    lines = [f"Menampilkan {len(rows)} pesan:"]
    for r in rows:
        sender_label = "Anda" if r["is_from_me"] else (r["sender"] or r["chat_name"])
        body = (r["content"] or "").strip()
        if r["media_type"]:
            media_tag = f"[Media: {r['media_type']} | msg_id={r['id']} | chat={r['chat_jid']}]"
            body = f"{media_tag} {body}".strip()
        lines.append(f"[{_fmt_ts(r['timestamp'])}] ({r['chat_name']}) {sender_label}: {body}")
    return "\n".join(lines)


def _get_last_interaction(query_or_jid: str) -> str:
    target = query_or_jid.strip()
    if not target:
        return "Sebutkan nama kontak atau JID pada 'query' atau 'chat_jid'."
    with _connect_db() as conn:
        chat = conn.execute(
            """
            SELECT jid, COALESCE(NULLIF(name, ''), jid) AS display_name
            FROM chats
            WHERE jid = ? OR name LIKE ? OR jid LIKE ?
            ORDER BY last_message_time DESC
            LIMIT 1
            """,
            (target, f"%{target}%", f"%{target}%"),
        ).fetchone()
        if not chat:
            return f"Kontak '{target}' tidak ditemukan."
        return _list_messages(chat_jid=chat["jid"], limit=5)


def _send_message(recipient: str, message: str) -> str:
    target = _normalize_recipient(recipient)
    if not target:
        return "Gagal: parameter 'recipient' (nomor tujuan atau JID) wajib diisi."
    clean_msg = message.strip()
    if not clean_msg:
        return "Gagal: isi pesan ('message') tidak boleh kosong."

    def _run_wa_msg() -> str:
        res = _post_bridge("/send", {"recipient": target, "message": clean_msg})
        if res.get("success", True):
            return f"Pesan WhatsApp berhasil dikirim ke {target}."
        return f"Gagal mengirim pesan: {res.get('message') or res}"

    from core import confirm
    detail = f"Penerima : {target}\nPesan    :\n{clean_msg}"
    return confirm.request(
        key="whatsapp_send_message",
        title=f"Kirim WhatsApp ke {target}?",
        detail=detail,
        run=_run_wa_msg,
    )


def _send_file(recipient: str, file_path: str, caption: str = "") -> str:
    target = _normalize_recipient(recipient)
    if not target:
        return "Gagal: parameter 'recipient' wajib diisi."
    p = Path(file_path).expanduser().resolve()
    if not p.exists() or not p.is_file():
        return f"Gagal: file tidak ditemukan di '{file_path}'."

    clean_caption = caption.strip()
    payload: dict[str, Any] = {
        "recipient": target,
        "media_path": str(p),
    }
    if clean_caption:
        payload["message"] = clean_caption

    def _run_wa_file() -> str:
        res = _post_bridge("/send", payload)
        if res.get("success", True):
            return f"File '{p.name}' berhasil dikirim via WhatsApp ke {target}."
        return f"Gagal mengirim file: {res.get('message') or res}"

    from core import confirm
    detail = f"Penerima : {target}\nFile     : {p.name}\nPath     : {p}"
    if clean_caption:
        detail += f"\nCaption  :\n{clean_caption}"
    return confirm.request(
        key="whatsapp_send_file",
        title=f"Kirim file WhatsApp ke {target}?",
        detail=detail,
        run=_run_wa_file,
    )


def _download_media(message_id: str, chat_jid: str) -> str:
    if not message_id.strip() or not chat_jid.strip():
        return "Gagal: 'message_id' dan 'chat_jid' wajib diisi untuk mengunduh media."
    res = _post_bridge("/download", {"message_id": message_id.strip(), "chat_jid": chat_jid.strip()})
    saved = res.get("file_path") or res.get("path") or ""
    if res.get("success", bool(saved)):
        return f"Media berhasil diunduh ke: {saved}" if saved else f"Media berhasil diunduh: {res}"
    return f"Gagal mengunduh media: {res.get('message') or res}"


def _bridge_action(action: str, player=None) -> str:
    """Control the hidden whatsapp-bridge process via core/bridge_manager.

    stop/restart can block for a few seconds (taskkill + wait), so with a
    player they run on a thread and report through the activity log — run()
    still returns at once, as the plugin contract requires."""
    from core import bridge_manager
    mgr = bridge_manager.manager()
    if action == "bridge_status":
        s = mgr.snapshot()
        pid = f" (PID {s['pid']})" if s.get("pid") else ""
        detail = f" — {s['detail']}" if s.get("detail") else ""
        extra = ""
        if s.get("qr_needed"):
            extra = (" — sesi perlu scan QR ulang; minta 'tampilkan QR bridge' "
                     "(aksi bridge_show_qr) lalu pindai dengan WhatsApp.")
        return f"WhatsApp bridge: {s['status']}{pid}{detail}{extra}"
    if action in ("bridge_show_qr", "bridge_hide_qr"):
        show = action == "bridge_show_qr"
        fn = getattr(player, "show_bridge_qr" if show else "hide_bridge_qr", None)
        if fn is None:
            return ("Jendela QR bridge hanya tersedia di aplikasi desktop — "
                    "GUI tidak tersedia di sesi ini.")
        fn()    # thread-safe signal emit; returns at once
        return ("Membuka jendela QR bridge di layar — pindai dengan WhatsApp → "
                "Perangkat tertaut → Tautkan perangkat." if show else
                "Menyembunyikan jendela QR — bridge tetap berjalan di latar belakang.")
    if action == "bridge_start":
        _ok, msg = mgr.start()      # spawning is fast; status arrives via log
        return msg

    def _work(fn):
        try:
            _ok, msg = fn()
            if player is not None:
                player.write_log(f"SYS: [WA-Bridge] {msg}")
        except Exception as e:
            if player is not None:
                player.write_log(f"ERR: [WA-Bridge] {e}")

    fn = mgr.stop if action == "bridge_stop" else mgr.restart
    if player is None:
        _ok, msg = fn()
        return msg
    import threading
    threading.Thread(target=_work, args=(fn,), daemon=True,
                     name=f"wa-bridge-{action}").start()
    return ("Mematikan whatsapp-bridge di latar belakang — hasilnya menyusul di log."
            if action == "bridge_stop" else
            "Me-restart whatsapp-bridge di latar belakang — hasilnya menyusul di log.")


def run(parameters: dict[str, Any], player=None, session_memory=None) -> str:
    if not isinstance(parameters, dict):
        parameters = {}
    params = parameters
    action = str(params.get("action") or "").strip().lower()
    raw_limit = params.get("limit")
    try:
        limit = max(1, min(50, int(raw_limit if raw_limit not in (None, "") else 15)))
    except (TypeError, ValueError):
        limit = 15

    try:
        if action in ("bridge_status", "bridge_start", "bridge_stop", "bridge_restart",
                      "bridge_show_qr", "bridge_hide_qr"):
            return _bridge_action(action, player)
        if action == "list_chats":
            return _list_chats(limit=limit)
        if action == "search_contacts":
            return _search_contacts(query=str(params.get("query") or ""), limit=limit)
        if action == "list_messages":
            return _list_messages(
                chat_jid=str(params.get("chat_jid") or ""),
                query=str(params.get("query") or ""),
                limit=limit,
            )
        if action == "get_last_interaction":
            target = str(params.get("chat_jid") or params.get("query") or params.get("recipient") or "")
            return _get_last_interaction(target)
        if action == "send_message":
            target = str(params.get("recipient") or params.get("chat_jid") or "")
            return _send_message(recipient=target, message=str(params.get("message") or ""))
        if action == "send_file":
            target = str(params.get("recipient") or params.get("chat_jid") or "")
            return _send_file(
                recipient=target,
                file_path=str(params.get("file_path") or ""),
                caption=str(params.get("message") or ""),
            )
        if action == "download_media":
            return _download_media(
                message_id=str(params.get("message_id") or ""),
                chat_jid=str(params.get("chat_jid") or ""),
            )
        return (
            f"Action '{action}' tidak dikenali. Gunakan: list_chats, search_contacts, "
            "list_messages, get_last_interaction, send_message, send_file, atau download_media."
        )
    except Exception as e:
        return f"WhatsApp plugin error: {e}"