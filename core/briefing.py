"""
core/briefing.py — which language and place the opening briefing is for.

The briefing speaks before the user has said a word, so it cannot follow
their language the way an answer does. It used to take only the language
memory had picked up, and a German user with nothing in memory heard the news
in English (reported 2026-10-22). Now, first to last:

    1. what the user asked for this briefing (routines: builtin 'briefing',
       language) — their own words beat every guess
    2. the Speaking language setting
    3. the language memory knows them by
    4. the interface's language

The news is searched in that language and in the country the operating system
says the user lives in (core/region), so the headlines are theirs too.
"""
from __future__ import annotations


def language(options: dict | None, remembered: str = "") -> tuple[str, str]:
    """(the language's English name for the model, its code for the search).
    The code is "" when only a name is known that is not a language name."""
    from core import speech_languages as SL

    def setting() -> str:
        try:
            from memory.config_manager import get_speaking_language
            return get_speaking_language()
        except Exception:
            return ""

    def interface() -> str:
        try:
            from core import i18n
            return i18n.current()
        except Exception:
            return ""

    for get in (lambda: (options or {}).get("language"), setting, lambda: remembered, interface):
        value = " ".join(str(get() or "").split())[:60]
        if not value:
            continue
        found = SL.from_name(value)
        if found:
            return SL.english_name(found), found
        return value, ""
    return "Indonesian", "id"


# What the routine holds when the user never chose a topic (core/routines/desktop).
DEFAULT_TOPIC = "berita terkini Indonesia hari ini"
_LEGACY_DEFAULT_TOPIC = "top world news today"


def news_query(topic: str, country: str = "", language: str = "") -> str:
    """What to search the news for. A topic the user chose is searched as they
    said it. When unset (or still holding the legacy English default), prioritise
    current Indonesian headlines."""
    topic = " ".join(str(topic or "").split())
    if not topic or topic.lower() in (DEFAULT_TOPIC.lower(), _LEGACY_DEFAULT_TOPIC):
        if country.upper() in ("", "ID") or language.lower() in ("", "id"):
            return DEFAULT_TOPIC
        return "news"
    return topic


def country() -> str:
    """Where the user lives (ISO code), defaulting to ID when Windows reports
    no region or US."""
    try:
        from core.region import home_country
        code = (home_country() or "").strip().upper()
        if code and code != "US":
            return code
    except Exception:
        pass
    return "ID"
