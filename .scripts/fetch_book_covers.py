#!/usr/bin/env python3
"""Fetch missing book covers for References/Books/*.md into Files/Covers/ and link them in YAML.

Zero external dependencies (Python 3 stdlib only).
Sources tried in order:
  1. Open Library Search + Covers API (high-res portrait covers, no key)
  2. Apple Books / iTunes Search API (US + DK stores, crisp ebook covers, no key)
  3. Google Books API (fallback, no key)

Usage:
  python3 .scripts/fetch_book_covers.py              # Fetch all missing covers
  python3 .scripts/fetch_book_covers.py --dry-run    # Preview without downloading
  python3 .scripts/fetch_book_covers.py --book "Wind and Truth"
  python3 .scripts/fetch_book_covers.py --force      # Re-fetch even if cover exists
"""

from __future__ import annotations

import argparse
import json
import re
import struct
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

VAULT_ROOT = Path(__file__).resolve().parent.parent
BOOKS_DIR = VAULT_ROOT / "References" / "Books"
COVERS_DIR = VAULT_ROOT / "Files" / "Covers"

USER_AGENT = "ObsidianVaultCoverFetcher/1.0 (https://github.com/Chriswood12/Obsidian)"
HTTP_TIMEOUT = 15


def slugify(text: str) -> str:
    text = text.replace("æ", "ae").replace("Æ", "ae")
    text = text.replace("ø", "oe").replace("Ø", "oe")
    text = text.replace("å", "aa").replace("Å", "aa")
    norm = unicodedata.normalize("NFKD", text)
    ascii_text = norm.encode("ascii", "ignore").decode("ascii").lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")
    return slug or "book"


def normalize_match(text: str) -> str:
    norm = unicodedata.normalize("NFKD", text or "")
    ascii_text = norm.encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", " ", ascii_text).strip()


def author_last_name(author: str) -> str:
    parts = normalize_match(author).split()
    return parts[-1] if parts else ""


def http_get(url: str, accept: str = "*/*") -> bytes | None:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": accept,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as resp:
            if resp.status != 200:
                return None
            return resp.read()
    except (urllib.error.URLError, TimeoutError, OSError):
        return None


def http_get_json(url: str) -> dict | None:
    raw = http_get(url, accept="application/json")
    if not raw:
        return None
    try:
        return json.loads(raw.decode("utf-8", errors="replace"))
    except json.JSONDecodeError:
        return None


def inspect_image(data: bytes) -> tuple[str, int, int] | None:
    """Return (ext, width, height) if data is a valid JPEG or PNG, else None."""
    if not data or len(data) < 5000:
        return None

    # PNG
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        w, h = struct.unpack(">II", data[16:24])
        return ("png", w, h)

    # JPEG
    if data[:2] == b"\xff\xd8":
        i = 2
        n = len(data)
        while i + 9 < n:
            if data[i] != 0xFF:
                i += 1
                continue
            while i < n and data[i] == 0xFF:
                i += 1
            if i >= n:
                break
            marker = data[i]
            i += 1
            if marker in (0xD8, 0xD9, 0x01) or (0xD0 <= marker <= 0xD7):
                continue
            if i + 2 > n:
                break
            seg_len = struct.unpack(">H", data[i : i + 2])[0]
            if seg_len < 2 or i + seg_len > n:
                break
            if marker in (
                0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF,
            ):
                if i + 7 <= n:
                    h, w = struct.unpack(">HH", data[i + 3 : i + 7])
                    return ("jpg", w, h)
            i += seg_len
        return ("jpg", 0, 0)

    return None


def is_good_cover(data: bytes) -> tuple[str, int, int] | None:
    info = inspect_image(data)
    if not info:
        return None
    ext, w, h = info
    if w < 180 or h < 240:
        return None
    # Reject landscape images (book covers should be portrait or nearly square)
    if w > h * 1.15:
        return None
    return info


def score_candidate(title: str, author: str, cand_title: str, cand_authors: list[str]) -> int:
    nt = normalize_match(title)
    nct = normalize_match(cand_title)
    if not nct:
        return -100

    score = 0
    if nct == nt:
        score += 50
    elif nct.startswith(nt + " ") or nct.startswith(nt + ":"):
        score += 35
    elif nt in nct:
        score += 20
    else:
        t_words = set(nt.split())
        c_words = set(nct.split())
        overlap = len(t_words & c_words)
        if overlap == 0:
            return -100
        score += int(15 * overlap / max(len(t_words), 1))

    # Penalize study guides, summaries, box sets, companions
    junk = ("summary", "study guide", "analysis", "workbook", "box set", "boxed set", "coloring", "trivia", "quiz")
    for bad in junk:
        if bad in nct and bad not in nt:
            score -= 40

    last = author_last_name(author)
    if last and cand_authors:
        joined = " ".join(normalize_match(a) for a in cand_authors)
        if last in joined:
            score += 30
        else:
            score -= 25

    return score


def try_openlibrary(title: str, author: str) -> tuple[bytes, str, str] | None:
    queries = []
    if author:
        queries.append(
            "https://openlibrary.org/search.json?"
            + urllib.parse.urlencode({"title": title, "author": author_last_name(author), "limit": 8})
        )
    queries.append(
        "https://openlibrary.org/search.json?"
        + urllib.parse.urlencode({"title": title, "limit": 8})
    )

    seen_ids: set[int] = set()
    candidates: list[tuple[int, int]] = []
    for q in queries:
        data = http_get_json(q)
        if not data or not data.get("docs"):
            continue
        for doc in data["docs"]:
            cover_i = doc.get("cover_i")
            if not cover_i or cover_i in seen_ids:
                continue
            seen_ids.add(cover_i)
            s = score_candidate(title, author, doc.get("title", ""), doc.get("author_name") or [])
            if s >= 25:
                candidates.append((s, cover_i))
        if candidates:
            break

    candidates.sort(key=lambda x: x[0], reverse=True)
    for _, cover_i in candidates[:4]:
        url = f"https://covers.openlibrary.org/b/id/{cover_i}-L.jpg?default=false"
        img = http_get(url)
        if img:
            info = is_good_cover(img)
            if info:
                return (img, info[0], f"OpenLibrary:{cover_i} ({info[1]}x{info[2]})")
    return None


def try_itunes(title: str, author: str, country: str = "us") -> tuple[bytes, str, str] | None:
    term = f"{title} {author_last_name(author)}".strip() if author else title
    url = "https://itunes.apple.com/search?" + urllib.parse.urlencode(
        {"term": term, "media": "ebook", "country": country, "limit": 8}
    )
    data = http_get_json(url)
    if not data or not data.get("results"):
        return None

    candidates: list[tuple[int, str]] = []
    for item in data["results"]:
        art = item.get("artworkUrl100") or item.get("artworkUrl60")
        if not art:
            continue
        s = score_candidate(
            title,
            author,
            item.get("trackName", ""),
            [item.get("artistName", "")],
        )
        # Prefer major publisher editions over free/$0.99 generic public-domain covers
        price = item.get("price")
        if isinstance(price, (int, float)):
            if price >= 5.0:
                s += 12
            elif price <= 1.0:
                s -= 10
        if s >= 25:
            hi_res = re.sub(r"\d+x\d+bb", "600x900bb", art)
            candidates.append((s, hi_res))

    candidates.sort(key=lambda x: x[0], reverse=True)
    for _, img_url in candidates[:3]:
        img = http_get(img_url)
        if img:
            info = is_good_cover(img)
            if info:
                return (img, info[0], f"AppleBooks({country}) ({info[1]}x{info[2]})")
    return None


def try_google_books(title: str, author: str) -> tuple[bytes, str, str] | None:
    q = f'intitle:"{title}"'
    if author:
        q += f' inauthor:"{author_last_name(author)}"'
    url = "https://www.googleapis.com/books/v1/volumes?" + urllib.parse.urlencode(
        {"q": q, "maxResults": 8, "printType": "books"}
    )
    data = http_get_json(url)
    if not data or not data.get("items"):
        # Retry with looser query
        url2 = "https://www.googleapis.com/books/v1/volumes?" + urllib.parse.urlencode(
            {"q": f"{title} {author}".strip(), "maxResults": 8, "printType": "books"}
        )
        data = http_get_json(url2)
    if not data or not data.get("items"):
        return None

    candidates: list[tuple[int, str]] = []
    for item in data["items"]:
        vi = item.get("volumeInfo") or {}
        links = vi.get("imageLinks") or {}
        thumb = links.get("large") or links.get("medium") or links.get("thumbnail")
        if not thumb:
            continue
        s = score_candidate(title, author, vi.get("title", ""), vi.get("authors") or [])
        if s >= 20:
            thumb = thumb.replace("http://", "https://").replace("&edge=curl", "")
            thumb = re.sub(r"zoom=\d", "zoom=2", thumb)
            candidates.append((s, thumb))

    candidates.sort(key=lambda x: x[0], reverse=True)
    for _, img_url in candidates[:3]:
        img = http_get(img_url)
        if img:
            info = is_good_cover(img)
            if info:
                return (img, info[0], f"GoogleBooks ({info[1]}x{info[2]})")
    return None


def try_isbn(isbn: str) -> tuple[bytes, str, str] | None:
    clean = re.sub(r"[^0-9Xx]", "", isbn or "")
    if len(clean) not in (10, 13):
        return None
    for label, url in (
        ("OpenLibrary-ISBN", f"https://covers.openlibrary.org/b/isbn/{clean}-L.jpg?default=false"),
        ("Saxo-ISBN", f"https://imgcdn.saxo.com/_{clean}/large"),
    ):
        img = http_get(url)
        if img:
            info = is_good_cover(img)
            if info:
                return (img, info[0], f"{label}:{clean} ({info[1]}x{info[2]})")
    return None


def fetch_cover(title: str, author: str, isbn: str = "") -> tuple[bytes, str, str] | None:
    # Try explicit ISBN first if present, then Apple Books (US/DK), Open Library, Google Books
    if isbn:
        res = try_isbn(isbn)
        if res:
            return res
    for fn in (
        lambda: try_itunes(title, author, "us"),
        lambda: try_openlibrary(title, author),
        lambda: try_itunes(title, author, "dk"),
        lambda: try_google_books(title, author),
    ):
        res = fn()
        if res:
            return res
    return None


def parse_book_note(path: Path) -> dict | None:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---\n", 4)
    if end == -1:
        return None
    fm = text[4:end]
    if "media_type: book" not in fm:
        return None

    m_cov = re.search(r"^cover:\s*(.+)$", fm, re.M)
    m_isbn = re.search(r"^isbn:\s*(.+)$", fm, re.M)
    m_auth = re.search(r"^author:\s*\n\s*-\s*(.+)$", fm, re.M)
    if not m_auth:
        m_auth = re.search(r"^author:\s*([^\n]+)$", fm, re.M)
    author = m_auth.group(1).strip().strip('"').strip("'") if m_auth else ""
    isbn = m_isbn.group(1).strip().strip('"').strip("'") if m_isbn else ""

    return {
        "path": path,
        "title": path.stem,
        "author": author,
        "isbn": isbn,
        "cover": m_cov.group(1).strip() if m_cov else None,
        "text": text,
        "fm_end": end,
    }


def write_cover_to_note(book: dict, rel_cover_path: str) -> None:
    text = book["text"]
    end = book["fm_end"]
    fm = text[4:end]
    body = text[end:]
    cover_line = f'cover: "[[{rel_cover_path}]]"'

    if re.search(r"^cover:\s*.*$", fm, re.M):
        new_fm = re.sub(r"^cover:\s*.*$", cover_line, fm, count=1, flags=re.M)
    elif re.search(r"^media_type:\s*book\s*$", fm, re.M):
        new_fm = re.sub(
            r"^(media_type:\s*book\s*)$",
            rf"\1\n{cover_line}",
            fm,
            count=1,
            flags=re.M,
        )
    else:
        new_fm = fm + "\n" + cover_line

    book["path"].write_text("---\n" + new_fm + body, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch missing book covers for References/Books/")
    parser.add_argument("--dry-run", action="store_true", help="Only report missing covers")
    parser.add_argument("--force", action="store_true", help="Re-fetch even if cover already exists")
    parser.add_argument("--book", type=str, help="Only process a single book by exact title")
    args = parser.parse_args()

    COVERS_DIR.mkdir(parents=True, exist_ok=True)
    books = []
    for p in sorted(BOOKS_DIR.glob("*.md")):
        parsed = parse_book_note(p)
        if not parsed:
            continue
        if args.book and parsed["title"].lower() != args.book.lower():
            continue
        if parsed["cover"] and not args.force:
            # Verify linked file exists
            m = re.search(r"\[\[([^\]]+)\]\]", parsed["cover"])
            if m and (VAULT_ROOT / m.group(1)).exists():
                continue
        books.append(parsed)

    if not books:
        print("All books already have covers.")
        return 0

    print(f"Found {len(books)} book(s) missing covers.")
    fetched = 0
    failed = []

    for book in books:
        title = book["title"]
        author = book["author"]
        if args.dry_run:
            print(f"  [dry-run] {title} — {author}")
            continue

        res = fetch_cover(title, author, book.get("isbn", ""))
        if not res:
            print(f"  [MISS] {title} — {author}")
            failed.append(title)
            time.sleep(0.3)
            continue

        img_bytes, ext, source = res
        filename = f"{slugify(title)}.{ext}"
        out_path = COVERS_DIR / filename
        out_path.write_bytes(img_bytes)
        rel_path = f"Files/Covers/{filename}"
        write_cover_to_note(book, rel_path)
        fetched += 1
        print(f"  [OK]   {title} -> {rel_path} [{source}, {len(img_bytes)//1024} KB]")
        time.sleep(0.35)

    print(f"\nDone: {fetched}/{len(books)} fetched, {len(failed)} missed.")
    if failed:
        print("Missed:", ", ".join(failed))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
