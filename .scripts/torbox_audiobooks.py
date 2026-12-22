#!/usr/bin/env python3
"""Automated Audiobook Scraper & TorBox Cacher for Obsidian _Books.base.

Zero-dependency Python 3 script. Watches References/Books/*.md for books with
`status: to-read` (without `torbox: cached|sent|not-found|skip`), searches
Knaben API (Audio/Audiobook category 1003000) with AudioBookBay fallback,
checks TorBox instant-cache status, submits the best magnet to TorBox, and
updates the note's YAML frontmatter cleanly.

Usage:
  python3 .scripts/torbox_audiobooks.py sync [--dry-run] [--retry-not-found]
  python3 .scripts/torbox_audiobooks.py search "Project Hail Mary" [--author "Andy Weir"] [--send]
  python3 .scripts/torbox_audiobooks.py status
"""

from __future__ import annotations

import argparse
import datetime as dt
import html as html_lib
import json
import os
import pathlib
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import uuid
from dataclasses import dataclass, field
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Copenhagen")
DEFAULT_ROOT = pathlib.Path(__file__).resolve().parent.parent
ENV_FALLBACK = pathlib.Path.home() / ".config/obsidian-brain/env"

KNABEN_API_URL = "https://api.knaben.org/v1"
KNABEN_AUDIOBOOK_CAT = 1003000
ABB_BASE_URLS = (
    "https://audiobookbay.lu",
    "https://audiobookbay.is",
)
TORBOX_API_BASE = "https://api.torbox.app/v1/api"

BROWSER_UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)
API_UA = "ObsidianTorBoxAudiobooks/1.0"

DEFAULT_TRACKERS = [
    "udp://tracker.opentrackr.org:1337/announce",
    "udp://open.stealth.si:80/announce",
    "udp://tracker.torrent.eu.org:451/announce",
    "udp://exodus.desync.com:6969/announce",
]

STOPWORDS = {
    "a", "an", "the", "of", "and", "or", "in", "on", "at", "to", "for",
    "by", "with", "from", "book", "audiobook", "unabridged", "series",
}

METADATA_NOISE = {
    "audiobook", "audiobooks", "audio", "book", "books", "unabridged",
    "abridged", "m4b", "mp3", "m4a", "flac", "aac", "ogg", "kbps", "cbr",
    "vbr", "cd", "cds", "bbc", "read", "narrated", "narrator", "by",
    "translator", "translated", "translation", "introduction", "intro",
    "penguin", "classics", "classic", "edition", "second", "third", "first",
    "revised", "complete", "full", "series", "volume", "vol", "box", "set",
    "collection", "english", "eng", "retail", "audible", "librivox", "actor",
    "british", "mr", "dr", "more", "author", "mono", "stereo", "hq",
    "i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x",
}

COMMENTARY_PHRASES = (
    "summary of",
    "study guide",
    "based on",
    "analysis of",
    "companion to",
    "workbook",
    "key takeaways",
    "book summary",
)

SKIP_TORBOX_STATES = {"cached", "sent", "skip"}


@dataclass
class Candidate:
    title: str
    infohash: str
    magnet: str
    source: str
    seeders: int = 0
    size_bytes: int = 0
    size_text: str = ""
    cached: bool = False
    score: float = 0.0
    extra: dict = field(default_factory=dict)


def load_env_var(name: str, default: str = "") -> str:
    val = os.environ.get(name, "").strip()
    if val:
        return val
    if ENV_FALLBACK.exists():
        for raw in ENV_FALLBACK.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == name:
                return v.strip().strip('"').strip("'")
    return default


def format_bytes(num_bytes: int) -> str:
    if num_bytes <= 0:
        return "?"
    units = ["B", "KB", "MB", "GB", "TB"]
    size = float(num_bytes)
    for u in units:
        if size < 1024.0 or u == units[-1]:
            return f"{size:.1f} {u}"
        size /= 1024.0
    return f"{num_bytes} B"


def parse_size_text_to_bytes(text: str) -> int:
    m = re.search(r"([\d.,]+)\s*(TB|GB|MB|KB|B)\b", text, re.I)
    if not m:
        return 0
    num = float(m.group(1).replace(",", ""))
    unit = m.group(2).upper()
    mult = {"B": 1, "KB": 1024, "MB": 1024**2, "GB": 1024**3, "TB": 1024**4}[unit]
    return int(num * mult)


def strip_accents(text: str) -> str:
    text = text.replace("’", "'").replace("‘", "'").replace("–", "-").replace("—", "-")
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def normalize_phrase(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9\s]", " ", strip_accents(text).lower())
    return " ".join(cleaned.split())


def normalize_tokens(text: str, keep_stopwords: bool = False) -> list[str]:
    phrase = normalize_phrase(text)
    if keep_stopwords:
        return [t for t in phrase.split() if t]
    return [t for t in phrase.split() if len(t) > 1 and t not in STOPWORDS]


def author_surname(author: str) -> str:
    toks = normalize_tokens(author, keep_stopwords=True)
    # Filter out single-letter initials if longer tokens exist
    long_toks = [t for t in toks if len(t) > 1]
    if long_toks:
        return long_toks[-1]
    return toks[-1] if toks else ""


def extract_hash_from_magnet(magnet: str) -> str:
    m = re.search(r"btih:([0-9a-fA-F]{40})", magnet, re.I)
    if m:
        return m.group(1).lower()
    return ""


def build_magnet(infohash: str, title: str, trackers: list[str] | None = None) -> str:
    ih = infohash.lower().strip()
    params = [("xt", f"urn:btih:{ih}"), ("dn", title)]
    seen: set[str] = set()
    for tr in (trackers or []) + DEFAULT_TRACKERS:
        tr = tr.strip()
        if tr and tr not in seen:
            seen.add(tr)
            params.append(("tr", tr))
    return "magnet:?" + urllib.parse.urlencode(params)


# ---------------------------------------------------------------------------
# Scrapers: Knaben API (primary) + AudioBookBay HTML (fallback)
# ---------------------------------------------------------------------------

def search_knaben(query: str, size: int = 15) -> list[Candidate]:
    payload = json.dumps(
        {
            "query": query,
            "categories": [KNABEN_AUDIOBOOK_CAT],
            "size": size,
            "order_by": "seeders",
            "order_direction": "desc",
            "hide_unsafe": True,
            "hide_xxx": True,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        KNABEN_API_URL,
        data=payload,
        headers={"Content-Type": "application/json", "User-Agent": API_UA},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        print(f"[warn] Knaben search failed for '{query}': {exc}", file=sys.stderr)
        return []

    out: list[Candidate] = []
    for hit in data.get("hits") or []:
        title = (hit.get("title") or "").strip()
        magnet = (hit.get("magnetUrl") or "").strip()
        ih = (hit.get("hash") or "").strip().lower()
        if not ih and magnet:
            ih = extract_hash_from_magnet(magnet)
        if not ih or len(ih) != 40:
            continue
        if not magnet:
            magnet = build_magnet(ih, title)
        size_bytes = int(hit.get("bytes") or 0)
        out.append(
            Candidate(
                title=title,
                infohash=ih,
                magnet=magnet,
                source="Knaben",
                seeders=int(hit.get("seeders") or 0),
                size_bytes=size_bytes,
                size_text=format_bytes(size_bytes),
            )
        )
    return out


def _fetch_text(url: str, timeout: int = 15) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": BROWSER_UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def search_audiobookbay(query: str, max_details: int = 4) -> list[Candidate]:
    q_enc = urllib.parse.quote_plus(query.lower())
    html_text = ""
    base_used = ""
    for base in ABB_BASE_URLS:
        url = f"{base}/?s={q_enc}&cat=undefined%2Cundefined"
        try:
            html_text = _fetch_text(url, timeout=15)
            if "postTitle" in html_text:
                base_used = base
                break
        except Exception:
            continue
    if not html_text or not base_used:
        return []

    raw_links = re.findall(
        r'<div class="postTitle">\s*<h2[^>]*>\s*<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>',
        html_text,
        re.I | re.S,
    )
    if not raw_links:
        return []

    q_tokens = set(normalize_tokens(query))
    ranked_links: list[tuple[int, str, str]] = []
    for href, raw_title in raw_links[:12]:
        clean_title = html_lib.unescape(re.sub(r"<[^>]+>", "", raw_title)).strip()
        t_tokens = set(normalize_tokens(clean_title))
        overlap = len(q_tokens & t_tokens)
        ranked_links.append((overlap, clean_title, href))
    ranked_links.sort(key=lambda x: x[0], reverse=True)

    candidates: list[Candidate] = []
    for overlap, clean_title, href in ranked_links[:max_details]:
        if q_tokens and overlap == 0:
            continue
        detail_url = href if href.startswith("http") else f"{base_used}{href}"
        try:
            detail_html = _fetch_text(detail_url, timeout=15)
        except Exception:
            continue

        m_hash = re.search(
            r"Info\s*Hash:?.*?<td[^>]*>\s*([0-9a-fA-F]{40})\s*</td>",
            detail_html,
            re.I | re.S,
        )
        if not m_hash:
            continue
        ih = m_hash.group(1).lower()

        trackers = re.findall(
            r"<td[^>]*>\s*((?:udp|https?)://[^<\s]+)\s*</td>", detail_html, re.I
        )
        m_size = re.search(
            r"Combined\s*File\s*Size:?\s*</td>\s*<td[^>]*>\s*([^<]+)",
            detail_html,
            re.I | re.S,
        )
        size_text = html_lib.unescape(m_size.group(1)).strip() if m_size else ""
        size_bytes = parse_size_text_to_bytes(size_text) if size_text else 0

        candidates.append(
            Candidate(
                title=clean_title,
                infohash=ih,
                magnet=build_magnet(ih, clean_title, trackers[:8]),
                source="ABB",
                seeders=1,  # ABB doesn't display live seeder counts
                size_bytes=size_bytes,
                size_text=size_text or format_bytes(size_bytes),
            )
        )
    return candidates


# ---------------------------------------------------------------------------
# TorBox API Client
# ---------------------------------------------------------------------------

def torbox_request(
    api_key: str,
    endpoint: str,
    method: str = "GET",
    params: dict | None = None,
    multipart: dict[str, str] | None = None,
) -> dict:
    url = f"{TORBOX_API_BASE}{endpoint}"
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "User-Agent": API_UA,
    }
    data = None
    if multipart is not None:
        boundary = f"----ObsidianTorBox{uuid.uuid4().hex}"
        chunks: list[bytes] = []
        for k, v in multipart.items():
            chunks.append(f"--{boundary}\r\n".encode("utf-8"))
            chunks.append(
                f'Content-Disposition: form-data; name="{k}"\r\n\r\n'.encode("utf-8")
            )
            chunks.append(f"{v}\r\n".encode("utf-8"))
        chunks.append(f"--{boundary}--\r\n".encode("utf-8"))
        data = b"".join(chunks)
        headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(body)
            detail = parsed.get("detail") or parsed.get("error") or body[:200]
        except Exception:
            detail = body[:200]
        raise RuntimeError(f"TorBox API HTTP {exc.code}: {detail}") from exc


def torbox_check_cached(api_key: str, hashes: list[str]) -> set[str]:
    clean = sorted({h.lower() for h in hashes if len(h) == 40})
    if not clean:
        return set()
    res = torbox_request(
        api_key,
        "/torrents/checkcached",
        method="GET",
        params={"hash": ",".join(clean[:50]), "format": "object"},
    )
    data = res.get("data")
    if isinstance(data, dict):
        return {k.lower() for k, v in data.items() if v}
    if isinstance(data, list):
        return {
            str(item.get("hash", "")).lower()
            for item in data
            if isinstance(item, dict) and item.get("hash")
        }
    return set()


def torbox_create_torrent(api_key: str, magnet: str, name: str = "") -> dict:
    fields = {
        "magnet": magnet,
        "seed": "1",
        "allow_zip": "true",
    }
    if name:
        fields["name"] = name
    return torbox_request(
        api_key,
        "/torrents/createtorrent",
        method="POST",
        multipart=fields,
    )


# ---------------------------------------------------------------------------
# Scoring & Search Pipeline
# ---------------------------------------------------------------------------

def score_candidate(cand: Candidate, book_title: str, author: str = "") -> float:
    t_ascii = strip_accents(cand.title).lower()
    t_phrase = normalize_phrase(cand.title)
    t_all_tokens = set(normalize_tokens(cand.title, keep_stopwords=True))
    t_tokens = set(normalize_tokens(cand.title))

    book_phrase = normalize_phrase(book_title)
    book_all_tokens = set(normalize_tokens(book_title, keep_stopwords=True))
    book_tokens = normalize_tokens(book_title)

    author_all_tokens = set(normalize_tokens(author, keep_stopwords=True)) if author else set()
    surname = author_surname(author) if author else ""

    if not book_tokens:
        return -999.0

    # Reject summaries, study guides, and "based on ..." companion books unless requested
    for phrase in COMMENTARY_PHRASES:
        if phrase in t_phrase and phrase not in book_phrase:
            return -999.0

    matched_title = sum(1 for tok in book_tokens if tok in t_tokens)
    title_ratio = matched_title / len(book_tokens)

    # Strict title token coverage: 100% for short titles (<=2 tokens), >=75% for longer
    min_ratio = 1.0 if len(book_tokens) <= 2 else 0.75
    if title_ratio < min_ratio:
        return -999.0

    # Exact contiguous phrase check (with or without leading article)
    bare_book_phrase = re.sub(r"^(?:the|a|an)\s+", "", book_phrase).strip()
    exact_phrase = bool(
        re.search(rf"\b{re.escape(book_phrase)}\b", t_phrase)
        or (bare_book_phrase and re.search(rf"\b{re.escape(bare_book_phrase)}\b", t_phrase))
    )
    if len(book_tokens) <= 2 and not exact_phrase:
        return -999.0

    # Author verification: strictly required for short titles when author is known,
    # and strongly enforced for longer titles too.
    has_surname = bool(surname and surname in t_all_tokens)
    if author:
        if len(book_tokens) <= 2 and not has_surname:
            return -999.0
        if not has_surname:
            # For longer titles, reject if candidate explicitly names a different author
            if not exact_phrase or re.search(r"\bby\s+[a-z]", t_phrase):
                return -999.0

    # Precision check: count extra unrelated content words in the torrent title
    allowed = book_all_tokens | author_all_tokens | STOPWORDS | METADATA_NOISE
    extra_tokens = [
        tok
        for tok in t_all_tokens
        if tok not in allowed
        and not re.fullmatch(r"\d+(?:k|kbps|cd|cds|mb|gb|h|hr|hrs)?", tok)
        and len(tok) > 1
    ]
    # Reject mashups, multi-book anthologies, or wildly different titles
    if len(extra_tokens) > 6:
        return -999.0

    score = title_ratio * 50.0
    if exact_phrase:
        score += 20.0

    # Author match bonus / missing penalty
    if author:
        if has_surname:
            matched_author = sum(1 for tok in author_all_tokens if tok in t_all_tokens)
            score += 25.0 + 10.0 * (matched_author / max(len(author_all_tokens), 1))
        else:
            score -= 35.0

    # Penalize extra unrelated words so clean exact editions rank #1
    score -= len(extra_tokens) * 5.0

    # TorBox instant cache is a strong tiebreaker among verified matches
    if cand.cached:
        score += 60.0

    # Format & quality signals
    if "m4b" in t_ascii:
        score += 15.0
    if "unabridged" in t_ascii:
        score += 8.0
    if "abridged" in t_ascii and "unabridged" not in t_ascii:
        score -= 15.0

    # Reject ebooks that slip into audio categories (word-boundary match so "republic" != "epub")
    if re.search(r"\b(?:epub|mobi|azw3|pdf|ebook)\b", t_ascii) and not re.search(
        r"\b(?:audiobook|m4b|mp3|kbps|flac|aac)\b", t_ascii
    ):
        score -= 80.0

    # Penalize partial splits like "(4 of 5)" or "Part 2" unless requested
    if re.search(r"\(\s*\d+\s*of\s*\d+\s*\)|\bpart\s*\d+\b", t_ascii) and not re.search(
        r"\bpart\s*\d+\b", strip_accents(book_title).lower()
    ):
        score -= 30.0

    # Seeders bonus (capped)
    score += min(cand.seeders, 100) * 0.4

    # Reasonable audiobook size sanity check (> 25 MB)
    if cand.size_bytes >= 25 * 1024 * 1024:
        score += 5.0
    elif 0 < cand.size_bytes < 10 * 1024 * 1024:
        score -= 20.0

    return round(score, 2)


def find_audiobook_candidates(
    api_key: str,
    title: str,
    author: str = "",
    include_abb: bool = False,
) -> list[Candidate]:
    title_q = strip_accents(title).strip()
    author_q = strip_accents(author).strip()
    surname = author_surname(author) if author else ""

    knaben_queries: list[str] = []
    if surname:
        knaben_queries.append(f"{title_q} {surname}")
    if author_q and author_q.lower() != surname:
        knaben_queries.append(f"{title_q} {author_q}")
    if not author_q:
        knaben_queries.append(title_q)

    by_hash: dict[str, Candidate] = {}

    # 1. Knaben API (primary)
    for q in knaben_queries:
        hits = search_knaben(q, size=15)
        for c in hits:
            if c.infohash not in by_hash:
                by_hash[c.infohash] = c
        if len(by_hash) >= 5:
            break

    # Fallback to title-only Knaben query only if author queries returned nothing
    if not by_hash and author_q:
        for c in search_knaben(title_q, size=15):
            if c.infohash not in by_hash:
                by_hash[c.infohash] = c

    # Check TorBox cache on Knaben hits first to see if we even need ABB
    if api_key and by_hash:
        try:
            cached_hashes = torbox_check_cached(api_key, list(by_hash.keys()))
            for ih, c in by_hash.items():
                if ih in cached_hashes:
                    c.cached = True
        except Exception as exc:
            print(f"[warn] TorBox checkcached failed: {exc}", file=sys.stderr)

    has_good_cached = any(
        c.cached and score_candidate(c, title, author) >= 120.0
        for c in by_hash.values()
    )

    # 2. AudioBookBay (fallback when Knaben misses or has no verified cached match, or forced)
    if include_abb or not has_good_cached or len(by_hash) < 2:
        abb_query = f"{title_q} {surname}" if surname else title_q
        abb_hits = search_audiobookbay(abb_query, max_details=5)
        if not abb_hits and surname:
            abb_hits = search_audiobookbay(title_q, max_details=5)
        new_hashes = []
        for c in abb_hits:
            if c.infohash not in by_hash:
                by_hash[c.infohash] = c
                new_hashes.append(c.infohash)
        if api_key and new_hashes:
            try:
                cached_hashes = torbox_check_cached(api_key, new_hashes)
                for ih in new_hashes:
                    if ih in cached_hashes:
                        by_hash[ih].cached = True
            except Exception as exc:
                print(f"[warn] TorBox checkcached (ABB) failed: {exc}", file=sys.stderr)

    ranked: list[Candidate] = []
    for c in by_hash.values():
        c.score = score_candidate(c, title, author)
        if c.score > 0:
            ranked.append(c)

    ranked.sort(key=lambda c: (c.score, c.cached, c.seeders), reverse=True)
    return ranked


# ---------------------------------------------------------------------------
# Frontmatter Parsing & Updating (Zero-Dependency, Preserves Prose)
# ---------------------------------------------------------------------------

def split_frontmatter(text: str) -> tuple[str | None, str]:
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?", text, re.S)
    if not m:
        return None, text
    return m.group(1), text[m.end() :]


def parse_simple_yaml(fm: str) -> dict[str, str | list[str]]:
    data: dict[str, str | list[str]] = {}
    current_list_key: str | None = None
    for raw in fm.splitlines():
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        m_item = re.match(r"^\s+-\s+(.*)$", raw)
        if m_item and current_list_key:
            val = m_item.group(1).strip().strip('"').strip("'")
            existing = data.setdefault(current_list_key, [])
            if isinstance(existing, list):
                existing.append(val)
            continue
        m_kv = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", raw)
        if m_kv:
            key = m_kv.group(1).strip()
            val = m_kv.group(2).strip()
            if val == "":
                current_list_key = key
                data[key] = []
            else:
                current_list_key = None
                if val.startswith("[") and val.endswith("]"):
                    items = [
                        x.strip().strip('"').strip("'")
                        for x in val[1:-1].split(",")
                        if x.strip()
                    ]
                    data[key] = items
                else:
                    data[key] = val.strip('"').strip("'")
        else:
            current_list_key = None
    return data


def yaml_escape(val: str) -> str:
    if not val or any(ch in val for ch in (":", "#", '"', "'", "[", "]", "{", "}", "\n")):
        escaped = val.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    return val


def update_frontmatter_fields(text: str, updates: dict[str, str]) -> str:
    fm, body = split_frontmatter(text)
    if fm is None:
        lines = [f"{k}: {yaml_escape(v)}" for k, v in updates.items()]
        return "---\n" + "\n".join(lines) + "\n---\n\n" + body

    lines = fm.splitlines()
    seen: set[str] = set()
    new_lines: list[str] = []
    for line in lines:
        m = re.match(r"^([A-Za-z0-9_-]+):\s*", line)
        if m and m.group(1) in updates:
            k = m.group(1)
            new_lines.append(f"{k}: {yaml_escape(updates[k])}")
            seen.add(k)
        else:
            new_lines.append(line)
    for k, v in updates.items():
        if k not in seen:
            new_lines.append(f"{k}: {yaml_escape(v)}")
    return "---\n" + "\n".join(new_lines) + "\n---\n" + body


def get_author_str(meta: dict[str, str | list[str]]) -> str:
    raw = meta.get("author", "")
    if isinstance(raw, list):
        return " ".join(x for x in raw if x and x.lower() != "author name")
    if isinstance(raw, str) and raw.lower() != "author name":
        return raw
    return ""


def is_to_read_status(status: str) -> bool:
    s = status.strip().lower().replace("_", "-").replace(" ", "-")
    return s in {"to-read", "toread", "wishlist"}


def send_ntfy(title: str, message: str) -> None:
    topic = load_env_var("NTFY_TOPIC")
    if not topic:
        return
    server = load_env_var("NTFY_SERVER", "https://ntfy.sh").rstrip("/")
    token = load_env_var("NTFY_TOKEN")
    headers = {
        "Title": title,
        "Tags": "headphones,books",
        "User-Agent": API_UA,
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(
        f"{server}/{topic}",
        data=message.encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10):
            pass
    except Exception as exc:
        print(f"[warn] ntfy push failed: {exc}", file=sys.stderr)


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

def cmd_sync(args: argparse.Namespace) -> int:
    root = pathlib.Path(args.vault).resolve()
    books_dir = root / "References" / "Books"
    if not books_dir.exists():
        print(f"Books directory not found: {books_dir}", file=sys.stderr)
        return 1

    pending_notes: list[tuple[pathlib.Path, str, str, dict[str, str | list[str]]]] = []
    for md in sorted(books_dir.glob("*.md")):
        text = md.read_text(encoding="utf-8")
        fm, _ = split_frontmatter(text)
        if not fm:
            continue
        meta = parse_simple_yaml(fm)
        status = str(meta.get("status", ""))
        if not is_to_read_status(status):
            continue
        tb = str(meta.get("torbox", "")).strip().lower()
        if tb in SKIP_TORBOX_STATES:
            continue
        if tb == "not-found" and not args.retry_not_found:
            continue
        title = md.stem
        author = get_author_str(meta)
        pending_notes.append((md, title, author, meta))

    if not pending_notes:
        print("No pending to-read books in References/Books/.")
        return 0

    api_key = load_env_var("TORBOX_API_KEY")
    if not api_key and not args.dry_run:
        print("ERROR: TORBOX_API_KEY not set in env or ~/.config/obsidian-brain/env", file=sys.stderr)
        return 1

    today = dt.datetime.now(TZ).strftime("%Y-%m-%d")
    sent_summary: list[str] = []

    for md, title, author, _meta in pending_notes:
        print(f"Searching audiobook: {title}" + (f" ({author})" if author else ""))
        candidates = find_audiobook_candidates(
            api_key, title, author, include_abb=args.include_abb
        )
        if not candidates:
            print(f"  -> No matching audiobook found for '{title}'")
            if not args.dry_run:
                text = md.read_text(encoding="utf-8")
                updated = update_frontmatter_fields(
                    text,
                    {"torbox": "not-found", "torbox_updated": today},
                )
                md.write_text(updated, encoding="utf-8")
            continue

        best = candidates[0]
        badge = "CACHED" if best.cached else "UNCACHED"
        print(
            f"  -> Best [{badge} | {best.source} | {best.seeders} seeders | {best.size_text} | score {best.score}]: {best.title}"
        )

        if args.dry_run:
            continue

        try:
            res = torbox_create_torrent(api_key, best.magnet, name=title)
            detail = res.get("detail") or "Queued on TorBox"
            tb_state = "cached" if best.cached else "sent"
            print(f"  -> TorBox OK ({tb_state}): {detail}")
            text = md.read_text(encoding="utf-8")
            updated = update_frontmatter_fields(
                text,
                {
                    "torbox": tb_state,
                    "torbox_match": best.title[:120],
                    "torbox_updated": today,
                },
            )
            md.write_text(updated, encoding="utf-8")
            sent_summary.append(f"{title} ({tb_state}, {best.source})")
        except Exception as exc:
            print(f"  -> TorBox submit failed for '{title}': {exc}", file=sys.stderr)

    if sent_summary and not args.dry_run:
        send_ntfy(
            "TorBox Audiobook Queued",
            "\n".join(f"- {item}" for item in sent_summary),
        )
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    api_key = load_env_var("TORBOX_API_KEY")
    candidates = find_audiobook_candidates(
        api_key, args.query, args.author or "", include_abb=args.include_abb
    )
    if not candidates:
        print(f"No matching audiobooks found for '{args.query}'.")
        return 1

    for idx, c in enumerate(candidates[: args.limit], start=1):
        badge = "CACHED" if c.cached else "uncached"
        print(
            f"{idx}. [{badge}] ({c.source}, {c.seeders} seed, {c.size_text}, score {c.score}) {c.title}"
        )

    if args.send:
        if not api_key:
            print("ERROR: TORBOX_API_KEY not set.", file=sys.stderr)
            return 1
        best = candidates[0]
        res = torbox_create_torrent(api_key, best.magnet, name=args.query)
        print(f"\nSent #1 to TorBox: {res.get('detail') or res}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    api_key = load_env_var("TORBOX_API_KEY")
    if not api_key:
        print("ERROR: TORBOX_API_KEY not set.", file=sys.stderr)
        return 1

    me = torbox_request(api_key, "/user/me")
    data = me.get("data") or {}
    print(
        f"TorBox Account: OK (plan={data.get('plan')}, total_downloaded={data.get('total_downloaded')}, is_subscribed={data.get('is_subscribed')})"
    )

    mylist = torbox_request(api_key, "/torrents/mylist", params={"bypass_cache": "true"})
    torrents = mylist.get("data") or []
    print(f"Active/Recent Torrents: {len(torrents)}")
    for t in torrents[:5]:
        print(
            f"  - {t.get('name')} | state={t.get('download_state')} | progress={round(float(t.get('progress') or 0)*100)}% | cached={t.get('cached')}"
        )

    root = pathlib.Path(args.vault).resolve()
    books_dir = root / "References" / "Books"
    to_read = []
    if books_dir.exists():
        for md in sorted(books_dir.glob("*.md")):
            fm, _ = split_frontmatter(md.read_text(encoding="utf-8"))
            if not fm:
                continue
            meta = parse_simple_yaml(fm)
            if is_to_read_status(str(meta.get("status", ""))):
                to_read.append((md.stem, str(meta.get("torbox", "pending") or "pending")))
    print(f"Vault To-Read Books: {len(to_read)}")
    for name, tb in to_read:
        print(f"  - {name} (torbox: {tb})")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="TorBox Audiobook Scraper for Obsidian")
    parser.add_argument("--vault", default=str(DEFAULT_ROOT), help="Path to Obsidian vault")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_sync = sub.add_parser("sync", help="Scan References/Books for status: to-read and send to TorBox")
    p_sync.add_argument("--dry-run", action="store_true", help="Search & rank without submitting or editing notes")
    p_sync.add_argument("--retry-not-found", action="store_true", help="Retry books previously marked not-found")
    p_sync.add_argument("--include-abb", action="store_true", help="Always query AudioBookBay in addition to Knaben")
    p_sync.set_defaults(func=cmd_sync)

    p_search = sub.add_parser("search", help="Search audiobooks on demand")
    p_search.add_argument("query", help="Book title to search")
    p_search.add_argument("--author", default="", help="Optional author name")
    p_search.add_argument("--send", action="store_true", help="Submit the top match to TorBox")
    p_search.add_argument("--include-abb", action="store_true", help="Always include AudioBookBay results")
    p_search.add_argument("--limit", type=int, default=5, help="Max results to print")
    p_search.set_defaults(func=cmd_search)

    p_status = sub.add_parser("status", help="Show TorBox account & vault to-read status")
    p_status.set_defaults(func=cmd_status)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
