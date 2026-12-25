# actions/web_search.py
import json
import re
import sys
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

# ── Gemini grounding quota circuit breaker ────────────────────────────────────
_QUOTA_COOLDOWN_SEC  = 900          # 15 minutes
_quota_blocked_until = 0.0
_quota_lock          = threading.Lock()


def _gemini_available() -> bool:
    with _quota_lock:
        return time.monotonic() >= _quota_blocked_until


def _note_gemini_error(exc: Exception) -> None:
    """Trip the breaker when the error is a quota / rate-limit rejection."""
    global _quota_blocked_until
    msg = str(exc)
    if "429" in msg or "RESOURCE_EXHAUSTED" in msg:
        with _quota_lock:
            already = time.monotonic() < _quota_blocked_until
            _quota_blocked_until = time.monotonic() + _QUOTA_COOLDOWN_SEC
        if not already:
            print(
                "[WebSearch] Gemini grounding quota exhausted — skipping it for "
                f"{_QUOTA_COOLDOWN_SEC // 60} min and serving results from DDG/Fallback."
            )


class _QuotaCooldown(RuntimeError):
    """Raised instead of calling Gemini while the quota breaker is open."""


def _log_gemini_failure(context: str, exc: Exception) -> None:
    """Log a Gemini failure — silently when it is just the expected cooldown."""
    if isinstance(exc, _QuotaCooldown):
        return
    print(f"[WebSearch] ⚠️ {context} failed ({exc}) — using fallback instead")


def _run_bounded(fn, timeout: float, label: str = "task"):
    """Run fn() in a daemon thread; return its result, or None if it overruns."""
    box = [None]

    def _run():
        try:
            box[0] = fn()
        except Exception as e:
            _log_gemini_failure(label, e)

    t = threading.Thread(target=_run, daemon=True)
    t.start()
    t.join(timeout)
    if t.is_alive():
        print(f"[WebSearch] {label} exceeded {timeout:.0f}s — moving on")
    return box[0]


def _get_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


BASE_DIR        = _get_base_dir()
API_CONFIG_PATH = BASE_DIR / "config" / "api_keys.json"


def _get_api_key() -> str:
    try:
        from memory.config_manager import get_gemini_key
        key = get_gemini_key()
        if key:
            return key
    except Exception:
        pass
    with open(API_CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)["gemini_api_key"]


def _gemini_search(query: str) -> str:
    if not _gemini_available():
        raise _QuotaCooldown("Gemini grounding is in quota cooldown")

    from core import gemini

    try:
        response = gemini.call(
            query,
            tier=gemini.SEARCH,
            config={"tools": [{"google_search": {}}]},
            timeout_ms=30_000,
        )
        if response is None:
            raise RuntimeError("every Gemini model on the ladder failed")
    except Exception as e:
        _note_gemini_error(e)
        raise

    text = ""
    for part in response.candidates[0].content.parts:
        if hasattr(part, "text") and part.text:
            text += part.text

    text = text.strip()
    if not text:
        raise ValueError("Gemini returned an empty response.")
    return text


def _gemini_knowledge_fallback(query: str) -> str:
    """Fallback terakhir menggunakan penalaran Gemini tanpa grounding saat DDG & grounding limit."""
    from core import gemini

    prompt = (
        f"Berikan jawaban yang ringkas, akurat, dan terstruktur untuk kueri berikut "
        f"(catatan: pencarian web real-time sedang tidak tersedia, gunakan pengetahuan umum yang pasti):\n\n"
        f"{query}"
    )
    ans = gemini.text(prompt, tier=gemini.FAST, timeout_ms=20_000)
    return (ans or "").strip()


def _get_ddgs():
    try:
        from ddgs import DDGS
        return DDGS
    except ImportError:
        try:
            from duckduckgo_search import DDGS
            print(
                "[WebSearch] ⚠️ Using deprecated 'duckduckgo-search' — "
                "run: pip install -U ddgs"
            )
            return DDGS
        except ImportError:
            return None


# ── Query normalisation & light retry ─────────────────────────────────────────
# A first call used to fail outright on a transient DDG hiccup, or on a query
# that was too long / too narrow ("... site:kependidikan.com OR site:media..."
# with pdf/slideshare keywords). These helpers clean the query, retry once
# briefly on failure or empty results, then fall back to simpler phrasings.

_MAX_QUERY_CHARS = 200
_RETRY_PAUSE_SEC = 0.8          # small pause before the one automatic retry
_FALLBACK_PAUSE_SEC = 0.4       # small pause before a simpler fallback query

# Words that narrow a search to one file format or document host — dropped
# only in the FALLBACK query, never in the query the user/model first asked.
_NARROW_WORDS = {
    "pdf", "ppt", "pptx", "doc", "docx", "xls", "xlsx", "filetype",
    "slideshare", "scribd", "academia", "researchgate", "download", "unduh",
}


def _normalize_query(query: str) -> str:
    """Collapse whitespace, strip wrapping quotes, cap runaway length."""
    q = " ".join(str(query or "").split()).strip()
    q = q.strip('"').strip("'").strip()
    if len(q) > _MAX_QUERY_CHARS:
        cut = q[:_MAX_QUERY_CHARS]
        q = (cut.rsplit(" ", 1)[0] if " " in cut else cut).rstrip()
    # A truncated query can end in a dangling operator — drop it.
    q = re.sub(r"\s+(?:OR|AND|site:\S*|filetype:\S*)$", "", q).strip()
    return q


def _query_variants(query: str) -> list[str]:
    """[normalised, simplified, short] — deduplicated, never empty strings.

    The simplified variant drops search operators (site:, filetype:, quotes,
    OR) and narrow media/file words; the short variant keeps the first 8
    keywords. Fallbacks are only TRIED when the earlier variant found nothing.
    """
    q = _normalize_query(query)
    if not q:
        return []
    variants = [q]

    simple = re.sub(r"\b(?:site|filetype|intitle|inurl):\S*", " ", q, flags=re.I)
    simple = simple.replace('"', " ")
    simple = re.sub(r"\bOR\b", " ", simple)
    simple = " ".join(w for w in simple.split()
                      if w.lower().strip(".,;:") not in _NARROW_WORDS)
    simple = " ".join(simple.split()).strip(" ,;:")
    if len(simple) >= 3 and simple.lower() != q.lower():
        variants.append(simple)

    words = variants[-1].split()
    if len(words) > 8:
        short = " ".join(words[:8]).strip(" ,;:")
        if short and short not in variants:
            variants.append(short)
    return variants[:3]


def _search_rows(query: str, max_results: int = 6, news: bool = False) -> list[dict]:
    """Fetch result rows with one light retry, then simpler fallback queries.

    Retry (once, after a short pause) applies to the original query only —
    on a timeout, a transient network error or an empty result. If it still
    finds nothing, the simpler query variants are tried once each, so a too
    long / too narrow query degrades gracefully instead of failing outright.
    """
    fetch = _ddg_news if news else _ddg_search
    label = "news" if news else "search"
    variants = _query_variants(query)
    for i, q in enumerate(variants):
        tries = 2 if i == 0 else 1
        for t in range(tries):
            try:
                rows = fetch(q, max_results=max_results) or []
            except Exception as e:
                print(f"[WebSearch] ⚠️ {label} attempt {t + 1} failed: {e}")
                rows = []
            rows = [r for r in rows if r.get("url") or r.get("title")]
            if rows:
                if i > 0:
                    print(f"[WebSearch] ✓ fallback query worked: {q!r}")
                return rows
            if t + 1 < tries:
                time.sleep(_RETRY_PAUSE_SEC)
        if i + 1 < len(variants):
            time.sleep(_FALLBACK_PAUSE_SEC)
    return []


def _ddg_search(query: str, max_results: int = 6) -> list[dict]:
    DDGS = _get_ddgs()
    if DDGS is None:
        return []

    results = []
    # Coba beberapa kombinasi backend & region agar tidak kosong untuk kueri Indonesia
    attempts = [
        {"region": "id-id", "backend": "auto"},
        {"region": "wt-wt", "backend": "lite"},
        {"region": "wt-wt", "backend": "html"},
    ]
    for opt in attempts:
        try:
            with DDGS() as ddgs:
                try:
                    gen = ddgs.text(
                        query,
                        region=opt["region"],
                        backend=opt["backend"],
                        max_results=max_results,
                    )
                except TypeError:
                    # Kompatibilitas versi lama yang tidak menerima argumen backend
                    gen = ddgs.text(query, region=opt["region"], max_results=max_results)

                for r in gen:
                    results.append({
                        "title":   r.get("title", ""),
                        "snippet": r.get("body",  ""),
                        "url":     r.get("href",  ""),
                    })
            if results:
                return results
        except Exception as e:
            print(f"[WebSearch] ⚠️ DDG attempt ({opt}) failed: {e}")

    return results


def _wiki_search(query: str, max_results: int = 4) -> list[dict]:
    """Fallback pencarian ke API Wikipedia (id.wikipedia.org lalu en.wikipedia.org)."""
    results = []
    q_enc = urllib.parse.quote(query)
    for lang in ("id", "en"):
        url = (
            f"https://{lang}.wikipedia.org/w/api.php?action=query&list=search"
            f"&srsearch={q_enc}&utf8=&format=json&srlimit={max_results}"
        )
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "MarkLVIII-Assistant/1.0"})
            with urllib.request.urlopen(req, timeout=6) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="ignore"))
            hits = data.get("query", {}).get("search", [])
            for h in hits:
                title = h.get("title", "")
                snippet = (
                    h.get("snippet", "")
                    .replace('<span class="searchmatch">', "")
                    .replace("</span>", "")
                )
                page_url = f"https://{lang}.wikipedia.org/wiki/{urllib.parse.quote(title.replace(' ', '_'))}"
                if title:
                    results.append({
                        "title":   f"{title} (Wikipedia)",
                        "snippet": snippet,
                        "url":     page_url,
                        "source":  f"{lang}.wikipedia.org",
                    })
            if results:
                return results
        except Exception:
            continue
    return results


def _ddg_news(query: str, max_results: int = 8) -> list[dict]:
    DDGS = _get_ddgs()
    results = []
    if DDGS is not None:
        try:
            with DDGS() as ddgs:
                for r in ddgs.news(query, region="id-id", max_results=max_results):
                    results.append({
                        "title":   r.get("title",  ""),
                        "snippet": r.get("body",   ""),
                        "url":     r.get("url",    ""),
                        "source":  r.get("source", ""),
                    })
        except Exception as e:
            print(f"[WebSearch] ⚠️ DDG news() failed ({e}) — falling back to text search")
    if not results:
        results = _ddg_search(query, max_results=max_results)
    return results


def _ddg_images(query: str, max_results: int = 12) -> list[dict]:
    DDGS = _get_ddgs()
    if DDGS is None:
        return []
    out = []
    try:
        with DDGS() as ddgs:
            for r in ddgs.images(query, max_results=max_results):
                if r.get("image"):
                    out.append({
                        "title": r.get("title", ""),
                        "snippet": "",
                        "url": r.get("url", ""),
                        "source": r.get("source", ""),
                        "image": r.get("image", ""),
                    })
    except Exception as e:
        print(f"[WebSearch] ⚠️ DDG images() failed: {e}")
    return out


# ── Results as data, for plugins ──────────────────────────────────────────────

def search_results(query: str, max_results: int = 6, region: str = "") -> list[dict]:
    res = _search_rows(query, max_results=max_results)
    return res if res else _wiki_search(_normalize_query(query), max_results=max_results)


def news_results(query: str, max_results: int = 8, region: str = "", language: str = "") -> list[dict]:
    return _search_rows(query, max_results=max_results, news=True)


def image_results(query: str, max_results: int = 12) -> list[dict]:
    q = _normalize_query(query)
    rows = _ddg_images(q, max_results=max_results)
    if not rows:                       # one light retry on empty / transient error
        time.sleep(_RETRY_PAUSE_SEC)
        rows = _ddg_images(q, max_results=max_results)
    return rows


def _format_ddg(query: str, results: list[dict]) -> str:
    if not results:
        return ""

    lines = [f"Search results for: {query}\n"]
    for i, r in enumerate(results, 1):
        if r.get("title"):   lines.append(f"{i}. {r['title']}")
        if r.get("snippet"): lines.append(f"   {r['snippet']}")
        if r.get("url"):     lines.append(f"   Source: {r['url']}")
        lines.append("")
    return "\n".join(lines).strip()


def _format_news(query: str, results: list[dict]) -> str:
    if not results:
        return f"No news found for: {query}"

    lines = [f"Latest news: {query}\n"]
    for i, r in enumerate(results, 1):
        title = r.get("title", "")
        if not title:
            continue
        src = f"  [{r['source']}]" if r.get("source") else ""
        lines.append(f"{i}. {title}{src}")
        if r.get("snippet"):
            lines.append(f"   {r['snippet'][:140]}")
        if r.get("url"):
            lines.append(f"   {r['url']}")
        lines.append("")
    return "\n".join(lines).strip()


# ── Briefing helper ────────────────────────────────────────────────────────────

def _gemini_headlines(n: int = 5) -> tuple[list[str], str]:
    import re
    from core import gemini

    response = gemini.call(
        f"Current world news: {n} headlines. Numbered list, titles only.",
        tier=gemini.SEARCH,
        config={"tools": [{"google_search": {}}]},
        timeout_ms=30_000,
    )
    if response is None:
        return [], ""

    raw = ""
    for part in response.candidates[0].content.parts:
        if hasattr(part, "text") and part.text:
            raw += part.text

    headlines = []
    for line in raw.strip().split("\n"):
        line = line.strip()
        if not line:
            continue
        if not re.match(r'^[\d]+[.\)\-]', line):
            continue
        clean = re.sub(r'^[\d]+[.\)\-]\s*', '', line)
        clean = re.sub(r'^\*+\s*',          '', clean).strip()
        if clean and len(clean) > 10:
            headlines.append(clean)

    return headlines[:n], raw.strip()


# ── Modes ──────────────────────────────────────────────────────────────────────

def _search(query: str) -> str:
    """Default search — Gemini grounded -> DDG multi-backend -> Wikipedia -> Gemini Knowledge."""
    try:
        return _gemini_search(query)
    except Exception as e:
        _log_gemini_failure("Gemini search", e)

    results = _search_rows(query)
    if not results:
        results = _wiki_search(_normalize_query(query))
    formatted = _format_ddg(query, results)
    if formatted:
        return formatted

    kb = _gemini_knowledge_fallback(query)
    if kb:
        return f"Ringkasan jawaban untuk '{query}':\n\n{kb}"

    return f"No results found for: {query}"


def _news(query: str) -> str:
    gemini_query = f"berita terbaru hari ini: {query}" if query else "berita terkini Indonesia hari ini"
    ddg_query    = query if query else "berita terkini indonesia hari ini"

    def _ddg_attempt() -> str:
        return _format_news(ddg_query, _search_rows(ddg_query, max_results=8, news=True))

    # 8 s leaves room for the one light retry inside _search_rows.
    text = _run_bounded(_ddg_attempt, timeout=8.0, label="DDG news")
    if text and len(text) > 60 and not text.startswith("No news found"):
        return text

    text = _run_bounded(
        lambda: _gemini_search(gemini_query), timeout=8.0, label="Gemini news"
    )
    if text and len(text) > 60:
        return text

    return f"No news found for: {query}"


def _research(query: str) -> str:
    research_query = (
        f"Comprehensive, detailed explanation of: {query}. "
        "Include background context, key facts, current state, and important nuances."
    )
    try:
        return _gemini_search(research_query)
    except Exception as e:
        _log_gemini_failure("Gemini research", e)

    results = (_search_rows(query, max_results=10)
               or _wiki_search(_normalize_query(query), max_results=5))
    formatted = _format_ddg(query, results)
    if formatted:
        return formatted

    kb = _gemini_knowledge_fallback(research_query)
    return kb if kb else f"No results found for: {query}"


def _price(query: str) -> str:
    price_query = f"current price of {query} — how much does it cost today"
    try:
        return _gemini_search(price_query)
    except Exception as e:
        _log_gemini_failure("Gemini price", e)
    results = _search_rows(f"{query} harga price", max_results=6)
    formatted = _format_ddg(query, results)
    return formatted if formatted else f"No results found for: {query}"


def _compare(items: list[str], aspect: str) -> str:
    query = (
        f"Compare {', '.join(items)} in terms of {aspect}. "
        "Give specific facts and data."
    )
    try:
        return _gemini_search(query)
    except Exception as e:
        _log_gemini_failure("Gemini compare", e)

    all_results: dict[str, list] = {}
    for item in items:
        try:
            all_results[item] = _search_rows(f"{item} {aspect}", max_results=3)
        except Exception:
            all_results[item] = []

    lines = [f"Comparison — {aspect.upper()}", "─" * 40]
    has_any = False
    for item in items:
        lines.append(f"\n▸ {item}")
        for r in all_results.get(item, [])[:2]:
            has_any = True
            if r.get("snippet"):
                lines.append(f"  • {r['snippet']}")
            if r.get("url"):
                lines.append(f"    {r['url']}")

    if not has_any:
        kb = _gemini_knowledge_fallback(query)
        # Nothing at all: return "" so the entry point reports a structured
        # failure instead of an empty comparison skeleton.
        return kb if kb else ""

    return "\n".join(lines)


# ── Public entry point ─────────────────────────────────────────────────────────

from core import outcome


def web_search(
    parameters:     dict,
    response=None,
    player=None,
    session_memory=None,
) -> str:
    params = parameters or {}
    query  = _normalize_query(params.get("query", ""))
    mode   = params.get("mode",  "search").lower().strip()
    items  = params.get("items", [])
    aspect = params.get("aspect", "general").strip() or "general"

    if not query and not items:
        return "Please provide a search query."

    if items and mode not in ("compare",):
        mode = "compare"

    if player:
        print(f"[WebSearch] {mode}: {query or ', '.join(items)}")

    print(f"[WebSearch] 🔍 mode={mode!r}  query={query!r}")

    try:
        if mode == "compare" and items:
            found = _compare(items, aspect)
        elif mode == "news":
            found = _news(query)
        elif mode == "research":
            found = _research(query)
        elif mode == "price":
            found = _price(query)
        else:
            found = _search(query)

    except Exception as e:
        print(f"[WebSearch] ❌ All backends failed: {e}")
        return outcome.failed("web_search", f"the search failed: {e}",
                              query=query or ", ".join(items))

    # Empty results must reach the model as a structured failure, never as
    # silence or a bare sentence it could mistake for an answer — otherwise
    # the conversation hangs waiting for something that never comes.
    found = (found or "").strip()
    if not found or found.startswith(("No results found", "No news found")):
        return outcome.failed(
            "web_search",
            "no results after automatic retries and simpler fallback queries — "
            "try shorter or different words, another language, or a broader topic",
            query=query or ", ".join(items), mode=mode)

    return outcome.untrusted("web", found)


# ── Tool declaration (auto-discovered by core/action_loader.py) ──────────────
TOOL = {
    "name": "web_search",
    "description": "Searches the web. Use for anything that changes or that you are not sure of — news, events, results, prices, schedules, anything recent — always prefer this over guessing. Not for settled general knowledge you are sure of (a country's capital, a definition, history, arithmetic, a translation): answer that directly. Modes: 'search' (default), 'news' (latest headlines on a topic), 'research' (deep comprehensive answer), 'price' (product cost lookup), 'compare' (side-by-side comparison of items).",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "query": {
                "type": "STRING",
                "description": "Search query or topic"
            },
            "mode": {
                "type": "STRING",
                "description": "search | news | research | price | compare"
            },
            "items": {
                "type": "ARRAY",
                "items": {
                    "type": "STRING"
                },
                "description": "Items to compare (compare mode)"
            },
            "aspect": {
                "type": "STRING",
                "description": "Comparison aspect: price | specs | reviews | features"
            }
        },
        "required": [
            "query"
        ]
    },
    "behavior": "NON_BLOCKING",
    "scheduling": "WHEN_IDLE",
    "handler": web_search,
}