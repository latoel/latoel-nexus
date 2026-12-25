"""
core/sentence_splitter.py — Pecah teks respons per kalimat untuk streaming TTS.

Tujuan: kalimat pertama dapat disintesis dan diputar segera tanpa menunggu
seluruh respons selesai (sentence-level streaming, gaya Pipecat).

Pemecahan dilakukan pada akhir kalimat (`.`, `!`, `?`), dengan penanganan:
  * elips (`…` / `...`) dianggap jeda, bukan akhir kalimat,
  * singkatan umum (`Dr.`, `Jl.`, `etc.`, `pukul 09.00`) tidak dipecah,
  * titik desimal dalam angka tidak dipecah,
  * tanda baca gabungan (`?!`, `!!`, `??`) dipegang sebagai satu akhir kalimat,
  * kurung buka/tutup diikutkan ke kalimat yang bersangkutan.

Semua fungsi murni (tanpa Qt, tanpa thread, tanpa jaringan) sehingga aman
dipanggil dari mana saja, termasuk tes offline.
"""

from __future__ import annotations

import re
from typing import Iterable, Iterator

# Akhir kalimat: satu atau lebih dari . ! ?, diikuti oleh spasi/baris baru/akhir
# string, atau tanda penutup kurung. Tidak menangkap titik di tengah angka.
_SENT_END_RE = re.compile(
    r"(?<!\d)\.(?!\d)|[!?…]",
    re.UNICODE,
)

# Titik yang kemungkinan besar akhir kalimat diikuti huruf besar / baris baru.
_BOUNDARY_RE = re.compile(
    r"(\.|\!\?|\?\!|\!\!|\?\?|\.\.\.|…)\s+(?=[A-Z\u00C0-\u024F\u0400-\u04FF])|"
    r"(\.|\!\?|\?\!|\!\!|\?\?|\.\.\.|…)\s*$",
    re.UNICODE,
)

# Singkatan yang diikuti huruf besar → bukan akhir kalimat (Indonesia/English).
_ABBREV = {
    "dr", "dr.", "dra", "dra.", "ir", "ir.", "prof", "prof.", "prof.dr",
    "prof.dr.", "drs", "drs.", "hl", "hl.", "hus", "hus.", "khd", "khd.",
    "etc", "etc.", "vs", "vs.", "no", "no.", "num", "num.", "pkl", "pkl.",
    "pukul", "jl", "jl.", "jalan", "rt", "rt.", "rw", "rw.", "kg", "kg.",
    "km", "km.", "mr", "mr.", "ms", "ms.", "st", "st.", "sd", "sd.", "smp",
    "smp.", "sma", "sma.", "pt", "pt.", "cv", "cv.", "usa", "uk", "uu",
    "perpu", "perpres", "pp", "pp.", "pasal", "ayat", "no.", "telp", "telp.",
    "fax", "fax.", "hp", "hp.", "blth", "blth.",
}


def _is_sentence_end_after(text: str, pos: int) -> bool:
    """Apakah karakter tanda baca di `pos` benar-benar akhir kalimat."""
    # Ambil kata sebelum tanda baca (mengabaikan spasi).
    i = pos - 1
    while i >= 0 and text[i] in " \t":
        i -= 1
    # Kata akhir sebelum tanda baca.
    j = i
    while j >= 0 and (text[j].isalnum() or text[j] in "'.-"):
        j -= 1
    word = text[j + 1:i + 1].lower().strip(".'-")
    if word in _ABBREV:
        return False
    # Titik desimal: angka.titik.angka → bukan akhir kalimat.
    if text[pos] == ".":
        before = text[pos - 1] if pos > 0 else ""
        after = text[pos + 1] if pos + 1 < len(text) else ""
        if before.isdigit() and after.isdigit():
            return False
    return True


def split_sentences(text: str) -> list[str]:
    """
    Pecah teks menjadi daftar kalimat.

    Mengembalikan [] untuk teks kosong. Setiap kalimat dalam hasil sudah di-strip
    spasi di awal/akhir dan tanda akhir kalimat tetap tersertakan.
    """
    if not text or not text.strip():
        return []

    # Normalisasi baris baru menjadi spasi supaya kalimat tidak terpotong di
    # tengah paragraf, tapi simpan paragraf kosong sebagai pemisah kalimat.
    s = text.strip()
    # Pisahkan dulu pada paragraf baru ganda (jeda paragraf = jeda kalimat).
    paragraphs = [p.strip() for p in s.split("\n")]
    sentences: list[str] = []

    for para in paragraphs:
        if not para:
            continue
        cur = []
        i = 0
        n = len(para)
        while i < n:
            ch = para[i]
            cur.append(ch)
            if ch in ".!?…":
                # Elips (titik beruntun atau karakter …) dianggap satu akhir
                # klausa, bukan beberapa akhir kalimat terpisah.
                if ch == "." and i + 1 < n and para[i + 1] == ".":
                    while i + 1 < n and para[i + 1] == ".":
                        cur.append(para[i + 1])
                        i += 1
                    sentences.append("".join(cur).strip())
                    cur = []
                    i += 1
                    continue
                if ch == "…":
                    sentences.append("".join(cur).strip())
                    cur = []
                    i += 1
                    continue
                # Tanda gabungan (?!, !!, ??) dianggap satu akhir kalimat.
                if i + 1 < n and para[i + 1] in ".!?":
                    cur.append(para[i + 1])
                    i += 1
                if _is_sentence_end_after(para, i):
                    sentences.append("".join(cur).strip())
                    cur = []
            i += 1
        if cur:
            rem = "".join(cur).strip()
            if rem:
                sentences.append(rem)

    # Gabungkan kembali kalimat yang terlalu pendek (sisa inisialisasi) dengan
    # kalimat sebelumnya agar tidak ada fragmen satu kata sebagai "kalimat".
    merged: list[str] = []
    for snt in sentences:
        if merged and len(snt) <= 3 and not snt.endswith((".", "!", "?")):
            merged[-1] = (merged[-1] + " " + snt).strip()
        else:
            merged.append(snt)
    return [s for s in merged if s]


def iter_sentences(text: str) -> Iterator[str]:
    """Generator kalimat dari `text` (alias lazy dari split_sentences)."""
    yield from split_sentences(text)


def stream_sentences(text: str, on_sentence) -> int:
    """
    Panggil `on_sentence(sentence)` untuk tiap kalimat segera setelah ditemukan.

    Mengembalikan jumlah kalimat. Cocok digunakan saat teks respons tiba
    bertahap dari LLM — panggil setiap kali ada chunk teks baru; fungsi ini
    sendiri memecah seluruh teks saat ini, jadi pemanggil harus memastikan
    tidak memproses kalimat duplikat (contoh: pantau panjang teks yang sudah
    diproses).
    """
    count = 0
    for snt in split_sentences(text):
        on_sentence(snt)
        count += 1
    return count


def sentence_boundary_indexes(text: str) -> list[int]:
    """Indeks karakter di `text` yang menandai akhir tiap kalimat."""
    idxs: list[int] = []
    for i, ch in enumerate(text):
        if ch in ".!?":
            if _is_sentence_end_after(text, i):
                idxs.append(i)
    return idxs
