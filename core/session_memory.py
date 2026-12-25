"""
core/session_memory.py
Memori Jangka Panjang Lintas Sesi berbasis SQLite FTS5 untuk AMI — MARK LVIII.
- Menyimpan fakta penting, nomor agenda, jalur berkas, dan tugas tertunda secara permanen.
- Otomatis merangkum sesi saat sleep atau aplikasi ditutup via gemini-2.5-flash (dengan fallback lokal).
- Pencarian kilat BM25 + injeksi konteks otomatis saat startup tanpa membebani RAM.
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
import threading
import uuid
from datetime import datetime, timedelta
from typing import List, Optional, Tuple


def _now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _sanitize_fts_query(raw: str) -> str:
    """Amankan query pengguna agar tidak memicu syntax error pada SQLite FTS5."""
    tokens = re.findall(r"[0-9A-Za-zÀ-ÿ_]{2,}", raw or "")
    if not tokens:
        return ""
    unique = list(dict.fromkeys(tokens))[:10]
    return " OR ".join(f'"{t}"' for t in unique)


class LongTermSessionMemory:
    def __init__(self, db_path: str = os.path.join("memory", "ami_long_term.db")) -> None:
        self.db_path = db_path
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        self._lock = threading.RLock()

        self._session_id = f"ses_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
        self._started_at = _now_iso()
        self._turns: List[Tuple[str, str, str]] = []  # (timestamp, role, text)
        self._flushed_turn_count = 0

        self._init_db()
        self._prune_old_raw_turns(days=30)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        return conn

    def _init_db(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL DEFAULT 'umum',
                    content TEXT NOT NULL,
                    keywords TEXT NOT NULL DEFAULT '',
                    importance INTEGER NOT NULL DEFAULT 3,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    access_count INTEGER NOT NULL DEFAULT 0
                );

                CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts USING fts5(
                    content,
                    keywords,
                    category,
                    content='memories',
                    content_rowid='id'
                );

                CREATE TRIGGER IF NOT EXISTS memories_ai AFTER INSERT ON memories BEGIN
                    INSERT INTO memories_fts(rowid, content, keywords, category)
                    VALUES (new.id, new.content, new.keywords, new.category);
                END;

                CREATE TRIGGER IF NOT EXISTS memories_ad AFTER DELETE ON memories BEGIN
                    INSERT INTO memories_fts(memories_fts, rowid, content, keywords, category)
                    VALUES ('delete', old.id, old.content, old.keywords, old.category);
                END;

                CREATE TRIGGER IF NOT EXISTS memories_au AFTER UPDATE ON memories BEGIN
                    INSERT INTO memories_fts(memories_fts, rowid, content, keywords, category)
                    VALUES ('delete', old.id, old.content, old.keywords, old.category);
                    INSERT INTO memories_fts(rowid, content, keywords, category)
                    VALUES (new.id, new.content, new.keywords, new.category);
                END;

                CREATE TABLE IF NOT EXISTS session_summaries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT UNIQUE NOT NULL,
                    summary TEXT NOT NULL,
                    pending_items TEXT NOT NULL DEFAULT '[]',
                    turn_count INTEGER NOT NULL DEFAULT 0,
                    started_at TEXT NOT NULL,
                    ended_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS raw_turns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    def _prune_old_raw_turns(self, days: int = 30) -> None:
        cutoff = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
        try:
            with self._lock, self._connect() as conn:
                conn.execute("DELETE FROM raw_turns WHERE created_at < ?", (cutoff,))
        except Exception:
            pass

    def record_turn(self, role: str, text: str) -> None:
        """Catat setiap ucapan pengguna maupun respons AMI secara real-time."""
        cleaned = (text or "").strip()
        if not cleaned or cleaned.startswith("[CAMERA_PRESENCE]"):
            return
        ts = _now_iso()
        norm_role = "user" if role.lower() in ("user", "anda") else "assistant"
        with self._lock:
            # Gabungkan potongan transkrip beruntun dari peran yang sama dalam 4 detik terakhir
            if self._turns and self._turns[-1][1] == norm_role and len(self._turns[-1][2]) < 600:
                prev_ts, _, prev_txt = self._turns[-1]
                if cleaned not in prev_txt:
                    self._turns[-1] = (prev_ts, norm_role, f"{prev_txt} {cleaned}".strip())
                    return
            self._turns.append((ts, norm_role, cleaned))
            try:
                with self._connect() as conn:
                    conn.execute(
                        "INSERT INTO raw_turns(session_id, role, content, created_at) VALUES (?, ?, ?, ?)",
                        (self._session_id, norm_role, cleaned, ts),
                    )
            except Exception:
                pass

    def remember(
        self,
        content: str,
        category: str = "umum",
        importance: int = 4,
        keywords: str = "",
    ) -> str:
        """Simpan atau perbarui fakta permanen ke database memori."""
        text = (content or "").strip()
        if not text:
            return "Tidak ada catatan yang disimpan."
        cat = (category or "umum").strip().lower()
        imp = max(1, min(5, int(importance)))
        now = _now_iso()

        with self._lock, self._connect() as conn:
            # Cek duplikasi identik atau sangat mirip
            existing = conn.execute(
                "SELECT id, importance FROM memories WHERE LOWER(content) = LOWER(?)",
                (text,),
            ).fetchone()
            if existing:
                new_imp = max(existing["importance"], imp)
                conn.execute(
                    "UPDATE memories SET updated_at = ?, importance = ?, keywords = COALESCE(NULLIF(?, ''), keywords) WHERE id = ?",
                    (now, new_imp, keywords.strip(), existing["id"]),
                )
                return f"Catatan memori diperbarui: {text}"

            conn.execute(
                """
                INSERT INTO memories(category, content, keywords, importance, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (cat, text, keywords.strip(), imp, now, now),
            )
        return f"Tersimpan di memori permanen [{cat}]: {text}"

    def recall(self, query: str, limit: int = 6) -> str:
        """Cari fakta dari seluruh sesi terdahulu menggunakan FTS5 BM25."""
        q_clean = (query or "").strip()
        fts_q = _sanitize_fts_query(q_clean)
        rows = []

        with self._lock, self._connect() as conn:
            if fts_q:
                try:
                    rows = conn.execute(
                        """
                        SELECT m.id, m.category, m.content, m.importance, m.updated_at
                        FROM memories_fts f
                        JOIN memories m ON m.id = f.rowid
                        WHERE memories_fts MATCH ?
                        ORDER BY (bm25(memories_fts) - m.importance * 0.6) ASC
                        LIMIT ?
                        """,
                        (fts_q, limit),
                    ).fetchall()
                except sqlite3.OperationalError:
                    rows = []

            if not rows and q_clean:
                like_pat = f"%{q_clean}%"
                rows = conn.execute(
                    """
                    SELECT id, category, content, importance, updated_at
                    FROM memories
                    WHERE content LIKE ? OR keywords LIKE ? OR category LIKE ?
                    ORDER BY importance DESC, updated_at DESC
                    LIMIT ?
                    """,
                    (like_pat, like_pat, like_pat, limit),
                ).fetchall()

            if not rows:
                rows = conn.execute(
                    """
                    SELECT id, category, content, importance, updated_at
                    FROM memories
                    ORDER BY importance DESC, updated_at DESC
                    LIMIT ?
                    """,
                    (min(limit, 4),),
                ).fetchall()

            # Perbarui hitungan akses & cari juga ringkasan sesi relevan
            ids = [r["id"] for r in rows]
            if ids:
                placeholders = ",".join("?" for _ in ids)
                conn.execute(
                    f"UPDATE memories SET access_count = access_count + 1 WHERE id IN ({placeholders})",
                    ids,
                )

            summaries = conn.execute(
                """
                SELECT summary, pending_items, ended_at
                FROM session_summaries
                ORDER BY id DESC
                LIMIT 2
                """
            ).fetchall()

        if not rows and not summaries:
            return "Belum ada catatan di memori lintas sesi."

        lines = []
        if rows:
            lines.append("Fakta Tersimpan [SQLite]:")
            for r in rows:
                lines.append(f"- [SQLite] [{r['category']}] {r['content']} (dicatat: {r['updated_at'][:10]})")
        if summaries:
            lines.append("Ringkasan Sesi Terakhir [SQLite]:")
            for s in summaries:
                lines.append(f"- [SQLite] ({s['ended_at'][:16]}) {s['summary']}")
        return "\n".join(lines)

    def forget(self, query: str) -> str:
        """Hapus memori yang cocok — tapi tampilkan pratinjau dulu bila >1 cocok."""
        q_clean = (query or "").strip()
        if len(q_clean) < 3:
            return "Kata kunci penghapusan terlalu pendek."
        pat = f"%{q_clean}%"
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT id, category, content FROM memories "
                "WHERE content LIKE ? OR keywords LIKE ? "
                "ORDER BY importance DESC, updated_at DESC",
                (pat, pat),
            ).fetchall()
            if not rows:
                return f"Tidak ditemukan memori dengan kata kunci '{q_clean}'."
            if len(rows) > 1:
                preview = "\n".join(
                    f"- [{r['category']}] {r['content'][:120]}" for r in rows[:8])
                more = f"\n(+{len(rows) - 8} catatan lagi)" if len(rows) > 8 else ""
                return (
                    f"Ditemukan {len(rows)} catatan cocok '{q_clean}'. Belum ada yang "
                    f"dihapus — sebutkan kata kunci yang lebih sempit untuk menghapus "
                    f"catatan tertentu:\n{preview}{more}"
                )
            # Cuma satu — kata kunci sudah cukup spesifik, hapus sekarang.
            conn.execute("DELETE FROM memories WHERE id = ?", (rows[0]["id"],))
        return f"Berhasil menghapus catatan terkait '{q_clean}': {rows[0]['content'][:120]}"

    def get_startup_context(self, max_chars: int = 1600) -> str:
        """Susun blok konteks ringkas untuk disuntikkan ke system instruction saat startup."""
        with self._lock, self._connect() as conn:
            last_ses = conn.execute(
                "SELECT summary, pending_items, ended_at FROM session_summaries ORDER BY id DESC LIMIT 1"
            ).fetchone()
            top_mem = conn.execute(
                """
                SELECT category, content, updated_at
                FROM memories
                ORDER BY importance DESC, updated_at DESC
                LIMIT 6
                """
            ).fetchall()

        parts: List[str] = []
        if last_ses:
            parts.append(f"Last session ({last_ses['ended_at'][:16]}): {last_ses['summary']}")
            try:
                pendings = json.loads(last_ses["pending_items"] or "[]")
                if pendings:
                    parts.append("Pending follow-ups: " + "; ".join(str(p) for p in pendings[:4]))
            except Exception:
                pass

        if top_mem:
            mem_lines = [f"[{m['category']}] {m['content']}" for m in top_mem]
            parts.append("Persistent facts: " + " | ".join(mem_lines))

        combined = "\n".join(parts).strip()
        if len(combined) > max_chars:
            combined = combined[: max_chars - 3].rstrip() + "..."
        return combined

    def _heuristic_extract(self, turns: List[Tuple[str, str, str]]) -> dict:
        """Ekstraksi lokal tanpa API jika offline atau saat shutdown cepat."""
        user_msgs = [t[2] for t in turns if t[1] == "user"]
        summary = (
            f"Diskusi {len(turns)} giliran percakapan. Topik utama: "
            + "; ".join(m[:90] for m in user_msgs[-3:])
        )[:320]

        facts = []
        pendings = []
        important_pattern = re.compile(
            r"(nomor|surat|perbup|rad|sakip|srikandi|deadline|tenggat|besok|jadwal|rapat|latoel|e:\\|d:\\|\.docx|\.xlsx)",
            re.IGNORECASE,
        )
        for msg in user_msgs:
            if important_pattern.search(msg) and len(msg) >= 12:
                facts.append(
                    {
                        "category": "catatan_sesi",
                        "content": msg[:220],
                        "keywords": "",
                        "importance": 3,
                    }
                )
            if any(k in msg.lower() for k in ("besok", "nanti", "belum selesai", "tolong ingatkan", "lanjutkan")):
                pendings.append(msg[:140])

        return {"summary": summary, "facts": facts[:5], "pending_items": pendings[:4]}

    def _llm_extract(self, turns: List[Tuple[str, str, str]], api_key: str) -> Optional[dict]:
        """Ekstraksi terstruktur lewat ladder `core.gemini`, di background.

        Nama model tidak lagi ditulis mati di sini: `core.gemini` memegang
        daftar model, cooldown kuota dan provider cadangan, jadi satu nama
        mati berarti melewati ladder, cooldown, dan fallback sekaligus. Kalau
        ladder habis dan hasilnya kosong, pemanggil jatuh ke
        `_heuristic_extract` — jalur offline tetap utuh.
        """
        try:
            from core import gemini

            transcript = "\n".join(f"{r.upper()}: {txt}" for _, r, txt in turns[-30:])
            prompt = (
                "Ekstrak memori jangka panjang dari transkrip asisten kerja berikut ke JSON valid.\n"
                "Aturan:\n"
                "1. Abaikan basa-basi.\n"
                "2. Simpan hanya fakta konkret: nomor surat, nama kegiatan, tenggat waktu, lokasi berkas, keputusan, atau tugas belum selesai.\n"
                "3. Format JSON wajib:\n"
                '{"summary": "ringkasan 1-2 kalimat bahasa Indonesia", '
                '"facts": [{"category": "kedinasan|usaha|tugas|umum", "content": "fakta ringkas", "keywords": "kata kunci", "importance": 1-5}], '
                '"pending_items": ["tugas lanjutan jika ada"]}\n\n'
                f"TRANSKRIP:\n{transcript}"
            )
            data = gemini.as_json(prompt, tier=gemini.SMART, key=api_key,
                                  timeout_ms=60_000)
            if isinstance(data, dict) and data.get("summary"):
                if not isinstance(data.get("facts"), list):
                    data["facts"] = []
                if not isinstance(data.get("pending_items"), list):
                    data["pending_items"] = []
                return data
        except Exception as e:
            print(f"[Memory] LLM extraction failed: {e}")
            return None
        return None

    def flush_session(self, api_key: Optional[str] = None, blocking: bool = False) -> None:
        """Konsolidasi percakapan sesi aktif ke memori jangka panjang."""
        with self._lock:
            if len(self._turns) < 2 or len(self._turns) == self._flushed_turn_count:
                return
            turns_snapshot = list(self._turns)
            self._flushed_turn_count = len(self._turns)

        def _worker() -> None:
            extracted = self._llm_extract(turns_snapshot, api_key or "")
            if not extracted:
                extracted = self._heuristic_extract(turns_snapshot)

            for f in extracted.get("facts", [])[:6]:
                if isinstance(f, dict) and f.get("content"):
                    self.remember(
                        content=str(f["content"]),
                        category=str(f.get("category", "umum")),
                        importance=int(f.get("importance", 3)),
                        keywords=str(f.get("keywords", "")),
                    )

            pendings_json = json.dumps(extracted.get("pending_items", []), ensure_ascii=False)
            now = _now_iso()
            with self._lock, self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO session_summaries(session_id, summary, pending_items, turn_count, started_at, ended_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(session_id) DO UPDATE SET
                        summary = excluded.summary,
                        pending_items = excluded.pending_items,
                        turn_count = excluded.turn_count,
                        ended_at = excluded.ended_at
                    """,
                    (
                        self._session_id,
                        str(extracted.get("summary", ""))[:500],
                        pendings_json,
                        len(turns_snapshot),
                        self._started_at,
                        now,
                    ),
                )

        if blocking:
            _worker()
        else:
            threading.Thread(target=_worker, daemon=True, name="ami-memory-flush").start()