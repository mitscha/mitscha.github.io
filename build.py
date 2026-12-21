#!/usr/bin/env python3
"""Zero-dependency static site generator for mitscha.github.io.

Reads data/profile.json and data/papers.bib and writes index.html.
Requires only Python 3 standard library.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import html
import json
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
PROFILE_PATH = DATA_DIR / "profile.json"
BIB_PATH = DATA_DIR / "papers.bib"
OUT_PATH = ROOT / "index.html"

WEBSITE_ONLY_FIELDS = {
    "selected",
    "award",
    "code",
    "colab",
    "talk",
    "display_author",
    "teaser",
}

MONTH_ORDER = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}

LATEX_MAP = [
    (r'{\\"o}', "ö"), (r'\"o', "ö"), (r'{\"o}', "ö"),
    (r'{\\"a}', "ä"), (r'\"a', "ä"), (r'{\"a}', "ä"),
    (r'{\\"u}', "ü"), (r'\"u', "ü"), (r'{\"u}', "ü"),
    (r"{\'e}", "é"), (r"\'e", "é"),
    (r"{\'a}", "á"), (r"\'a", "á"),
    (r"{\'o}", "ó"), (r"\'o", "ó"),
    (r"{\'c}", "ć"), (r"\'c", "ć"),
    (r"{\v{s}}", "š"), (r"\v{s}", "š"),
    (r"{\v{c}}", "č"), (r"\v{c}", "č"),
    (r"{\v{z}}", "ž"), (r"\v{z}", "ž"),
    ("--", "–"),
]

ICONS = {
    "scholar": (
        '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
        '<path d="M12 3 1 9l11 6 9-4.91V17h2V9L12 3zm0 14.18L5 13.36V17c0 2.21 3.13 4 7 4s7-1.79 7-4v-3.64l-7 3.82z"/>'
        "</svg>"
    ),
    "github": (
        '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
        '<path d="M12 .5A11.5 11.5 0 0 0 .5 12c0 5.08 3.29 9.39 7.86 10.91.58.11.79-.25.79-.56v-2.16c-3.2.7-3.87-1.36-3.87-1.36-.52-1.33-1.28-1.69-1.28-1.69-1.05-.71.08-.7.08-.7 1.16.08 1.77 1.19 1.77 1.19 1.03 1.76 2.7 1.25 3.36.96.1-.75.4-1.25.73-1.54-2.55-.29-5.24-1.28-5.24-5.68 0-1.25.45-2.28 1.18-3.08-.12-.29-.51-1.46.11-3.04 0 0 .97-.31 3.16 1.18a10.95 10.95 0 0 1 5.76 0c2.19-1.49 3.16-1.18 3.16-1.18.62 1.58.23 2.75.11 3.04.74.8 1.18 1.83 1.18 3.08 0 4.41-2.69 5.39-5.26 5.67.41.36.78 1.06.78 2.14v3.17c0 .31.21.68.8.56A11.5 11.5 0 0 0 23.5 12 11.5 11.5 0 0 0 12 .5z"/>'
        "</svg>"
    ),
    "linkedin": (
        '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
        '<path d="M4.98 3.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5zM3 9h4v12H3V9zm7 0h3.83v1.64h.05c.53-1.01 1.84-2.08 3.79-2.08 4.05 0 4.8 2.67 4.8 6.14V21h-4v-5.58c0-1.33-.03-3.04-1.85-3.04-1.86 0-2.14 1.45-2.14 2.94V21h-4V9z"/>'
        "</svg>"
    ),
    "bluesky": (
        '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
        '<path d="M5.62 3.87C8.24 5.84 11.05 9.83 12 11.8c.95-1.97 3.76-5.96 6.38-7.93 1.84-1.38 4.82-2.45 4.82.95 0 .68-.39 5.71-.62 6.53-.8 2.84-3.71 3.56-6.31 3.12 4.53.77 5.68 3.32 3.19 5.87-4.72 4.84-6.78-1.21-7.31-2.76-.1-.28-.14-.41-.15-.3-.01-.11-.05.02-.15.3-.53 1.55-2.59 7.6-7.31 2.76-2.49-2.55-1.34-5.1 3.19-5.87-2.6.44-5.51-.28-6.31-3.12-.23-.82-.62-5.85-.62-6.53 0-3.4 2.98-2.33 4.82-.95z"/>'
        "</svg>"
    ),
    "x": (
        '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
        '<path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/>'
        "</svg>"
    ),
    "email": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<rect x="2" y="4" width="20" height="16" rx="2"/>'
        '<path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>'
        "</svg>"
    ),
}


def decode_latex(text: str) -> str:
    """Convert common LaTeX accents and remove protective braces."""
    out = re.sub(r"\s+", " ", text).strip()
    for src, dst in LATEX_MAP:
        out = out.replace(src, dst)
    out = out.replace("{", "").replace("}", "")
    return out


def parse_bibtex(source: str) -> list[dict]:
    """Parse a clean BibTeX file into a list of entry dicts."""
    entries: list[dict] = []
    n = len(source)
    i = 0

    while i < n:
        at = source.find("@", i)
        if at == -1:
            break
        # Skip comment lines starting with %
        line_start = source.rfind("\n", 0, at) + 1
        if "%" in source[line_start:at]:
            i = at + 1
            continue

        m = re.match(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", source[at:])
        if not m:
            i = at + 1
            continue

        entry_type = m.group(1).lower()
        key = m.group(2).strip()
        pos = at + m.end()

        fields: dict[str, str] = {}
        while pos < n:
            while pos < n and source[pos] in " \t\r\n,":
                pos += 1
            if pos >= n or source[pos] == "}":
                pos += 1
                break

            fm = re.match(r"([A-Za-z0-9_-]+)\s*=\s*", source[pos:])
            if not fm:
                pos += 1
                continue
            fname = fm.group(1).lower()
            pos += fm.end()

            if pos < n and source[pos] == "{":
                depth = 0
                start = pos + 1
                while pos < n:
                    ch = source[pos]
                    if ch == "{":
                        depth += 1
                    elif ch == "}":
                        depth -= 1
                        if depth == 0:
                            val = source[start:pos]
                            pos += 1
                            break
                    pos += 1
                else:
                    val = source[start:]
            elif pos < n and source[pos] == '"':
                start = pos + 1
                pos += 1
                while pos < n and source[pos] != '"':
                    pos += 1
                val = source[start:pos]
                pos += 1
            else:
                start = pos
                while pos < n and source[pos] not in ",}\r\n":
                    pos += 1
                val = source[start:pos].strip()

            fields[fname] = val.strip()

        if entry_type not in {"comment", "preamble", "string", "ieeetranbstctl"}:
            entries.append({"type": entry_type, "key": key, "fields": fields})

        i = pos

    return entries


def format_single_author(raw: str) -> str:
    """Normalize 'Last, First' or 'First Last' into 'First Last'."""
    name = decode_latex(raw)
    if "," in name:
        parts = [p.strip() for p in name.split(",", 1)]
        if parts[1]:
            return f"{parts[1]} {parts[0]}"
    return name


def split_authors(author_field: str) -> list[str]:
    parts = re.split(r"\s+and\s+", author_field.strip())
    return [format_single_author(p) for p in parts if p.strip()]


def render_author_name(name: str, highlight: str) -> str:
    escaped = html.escape(name)
    base = name.rstrip("*")
    if base.lower() == highlight.lower():
        return f'<span class="author-me">{escaped}</span>'
    return escaped


def render_authors_html(fields: dict[str, str], highlight: str) -> str:
    if "display_author" in fields:
        text = decode_latex(fields["display_author"])
        escaped = html.escape(text)
        hl_esc = html.escape(highlight)
        escaped = escaped.replace(hl_esc, f'<span class="author-me">{hl_esc}</span>')
        return escaped

    authors = split_authors(fields.get("author", ""))
    if not authors:
        return ""

    full_rendered = ", ".join(render_author_name(a, highlight) for a in authors)
    if len(authors) <= 14:
        return full_rendered

    # Compact view for large consortium papers while keeping Michael visible
    me_idx = next(
        (idx for idx, a in enumerate(authors) if a.rstrip("*").lower() == highlight.lower()),
        -1,
    )
    parts: list[str] = [render_author_name(a, highlight) for a in authors[:3]]
    if me_idx >= 3 and me_idx < len(authors) - 1:
        parts.append("…")
        parts.append(render_author_name(authors[me_idx], highlight))
    parts.append("…")
    parts.append(render_author_name(authors[-1], highlight))

    short_html = ", ".join(parts)
    btn = (
        f' <button type="button" class="author-expand-btn">'
        f"({len(authors)} authors)</button>"
    )
    return (
        f'<span class="authors-short">{short_html}{btn}</span>'
        f'<span class="authors-full" hidden>{full_rendered}</span>'
    )


def build_clean_bibtex(entry: dict) -> str:
    """Produce a clean, standard BibTeX citation without website-only metadata."""
    lines = [f"@{entry['type']}{{{entry['key']},"]
    ordered_keys = [
        "title", "author", "booktitle", "journal", "volume", "number", "pages", "year", "month", "url",
    ]
    fields = entry["fields"]
    keys = [k for k in ordered_keys if k in fields] + [
        k for k in fields if k not in ordered_keys and k not in WEBSITE_ONLY_FIELDS
    ]
    for idx, k in enumerate(keys):
        val = re.sub(r"\s+", " ", fields[k]).strip()
        if k == "author":
            val = val.replace("*", "")
        comma = "," if idx < len(keys) - 1 else ""
        lines.append(f"  {k} = {{{val}}}{comma}")
    lines.append("}")
    return "\n".join(lines)


def markdown_links_to_html(text: str) -> str:
    """Convert [label](url) links in bio prose to safe HTML."""
    out: list[str] = []
    last = 0
    for m in re.finditer(r"\[([^\]]+)\]\((https?://[^)]+)\)", text):
        out.append(html.escape(text[last : m.start()]))
        label = html.escape(m.group(1))
        url = html.escape(m.group(2), quote=True)
        out.append(f'<a href="{url}" target="_blank" rel="noopener noreferrer">{label}</a>')
        last = m.end()
    out.append(html.escape(text[last:]))
    return "".join(out)


def primary_link_label(url: str) -> str:
    low = url.lower()
    if "arxiv.org" in low:
        return "arXiv"
    if low.endswith(".pdf"):
        return "PDF"
    return "Paper"


def month_rank(fields: dict[str, str]) -> int:
    m = decode_latex(fields.get("month", "")).lower().rstrip(".")
    return MONTH_ORDER.get(m, 0)


def year_int(fields: dict[str, str]) -> int:
    try:
        return int(re.sub(r"[^\d]", "", fields.get("year", "0")) or "0")
    except ValueError:
        return 0


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:8]


def webp_dimensions(path: Path) -> tuple[int, int] | None:
    """Read (width, height) from a WebP file header using stdlib only."""
    data = path.read_bytes()[:32]
    if len(data) < 30 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        return None
    chunk = data[12:16]
    if chunk == b"VP8X" and len(data) >= 30:
        w = 1 + int.from_bytes(data[24:27], "little")
        h = 1 + int.from_bytes(data[27:30], "little")
        return (w, h)
    if chunk == b"VP8 " and len(data) >= 30:
        w, h = struct.unpack("<HH", data[26:30])
        return (w & 0x3FFF, h & 0x3FFF)
    if chunk == b"VP8L" and len(data) >= 25:
        bits = struct.unpack("<I", data[21:25])[0]
        return ((bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1)
    return None


def fit_display_dims(w: int, h: int, max_w: int = 136, max_h: int = 92) -> tuple[int, int]:
    scale = min(max_w / w, max_h / h, 1.0)
    return (max(1, round(w * scale)), max(1, round(h * scale)))


def render_pub_item(entry: dict, idx: int, highlight: str) -> str:
    fields = entry["fields"]
    title = decode_latex(fields.get("title", "Untitled"))
    url = fields.get("url", "").strip()
    venue = decode_latex(fields.get("booktitle") or fields.get("journal") or "")
    year = decode_latex(fields.get("year", ""))
    award = decode_latex(fields.get("award", ""))
    selected = fields.get("selected", "").strip().lower() == "true"

    title_html = (
        f'<a href="{html.escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{html.escape(title)}</a>'
        if url
        else html.escape(title)
    )
    authors_html = render_authors_html(fields, highlight)

    venue_text = f"{venue}, {year}" if venue and year else (venue or year)
    award_html = f'<span class="pub-award">{html.escape(award)}</span>' if award else ""

    pills: list[str] = []
    if url:
        pills.append(
            f'<a class="pill" href="{html.escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">'
            f"{primary_link_label(url)}</a>"
        )
    for field_name, label in (("code", "Code"), ("colab", "Colab"), ("talk", "Talk")):
        link = fields.get(field_name, "").strip()
        if link:
            pills.append(
                f'<a class="pill" href="{html.escape(link, quote=True)}" target="_blank" rel="noopener noreferrer">'
                f"{label}</a>"
            )

    bib_id = f"bib-{idx}"
    pills.append(
        f'<button type="button" class="pill bibtex-toggle" aria-expanded="false" aria-controls="{bib_id}">BibTeX</button>'
    )
    bibtex_str = html.escape(build_clean_bibtex(entry))

    teaser_rel = fields.get("teaser", "").strip()
    if not teaser_rel:
        auto_teaser = f"assets/teasers/{entry['key']}.webp"
        if (ROOT / auto_teaser).exists():
            teaser_rel = auto_teaser

    if teaser_rel:
        teaser_path = ROOT / teaser_rel
        dims_attr = ""
        ver_qs = ""
        if teaser_path.exists():
            dims = webp_dimensions(teaser_path)
            if dims:
                dw, dh = fit_display_dims(dims[0], dims[1], max_w=126, max_h=82)
                dims_attr = f' width="{dw}" height="{dh}"'
            ver_qs = f"?v={file_hash(teaser_path)}"
        img_tag = (
            f'<img class="pub-teaser" src="{html.escape(teaser_rel + ver_qs, quote=True)}" '
            f'alt="Teaser figure from {html.escape(title, quote=True)}"'
            f'{dims_attr} loading="lazy" decoding="async">'
        )
        teaser_html = (
            f'            <a class="pub-teaser-wrap" href="{html.escape(url, quote=True)}" '
            f'target="_blank" rel="noopener noreferrer" tabindex="-1" aria-hidden="true">{img_tag}</a>\n'
            if url
            else f'            <div class="pub-teaser-wrap">{img_tag}</div>\n'
        )
        item_cls = "pub-item"
    else:
        teaser_html = ""
        item_cls = "pub-item no-teaser"

    return f"""          <li class="{item_cls}" data-selected="{'true' if selected else 'false'}">
{teaser_html}            <div class="pub-body">
              <div class="pub-title">{title_html}</div>
              <div class="pub-authors">{authors_html}</div>
              <div class="pub-meta">
                <span class="pub-venue">{html.escape(venue_text)}</span>
                {award_html}
                <span class="pub-pills">{"".join(pills)}</span>
              </div>
              <div class="bibtex-box" id="{bib_id}" hidden>
                <div class="bibtex-bar">
                  <span>BibTeX</span>
                  <button type="button" class="bibtex-copy">Copy</button>
                </div>
                <pre class="bibtex-pre">{bibtex_str}</pre>
              </div>
            </div>
          </li>"""


def build() -> None:
    profile = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
    entries = parse_bibtex(BIB_PATH.read_text(encoding="utf-8"))

    # Stable sort: year descending, month descending (preserving file order on ties)
    indexed = list(enumerate(entries))
    indexed.sort(key=lambda pair: (-year_int(pair[1]["fields"]), -month_rank(pair[1]["fields"]), pair[0]))
    sorted_entries = [e for _, e in indexed]

    total_count = len(sorted_entries)
    selected_count = sum(
        1 for e in sorted_entries if e["fields"].get("selected", "").strip().lower() == "true"
    )

    # Group by year
    groups: list[tuple[int, list[dict]]] = []
    for e in sorted_entries:
        y = year_int(e["fields"])
        if not groups or groups[-1][0] != y:
            groups.append((y, [e]))
        else:
            groups[-1][1].append(e)

    highlight = profile.get("highlight_author", profile["name"])
    pub_idx = 0
    year_blocks: list[str] = []
    for y, items in groups:
        rendered_items: list[str] = []
        for item in items:
            rendered_items.append(render_pub_item(item, pub_idx, highlight))
            pub_idx += 1
        year_blocks.append(
            f"""      <div class="year-group" data-year="{y}">
        <h3 class="year-label">{y}</h3>
        <ul class="pub-list">
{chr(10).join(rendered_items)}
        </ul>
      </div>"""
        )

    social_items: list[str] = []
    scholar_url = ""
    for link in profile.get("links", []):
        icon_svg = ICONS.get(link.get("icon", ""), "")
        if link.get("icon") == "scholar":
            scholar_url = link["url"]
        social_items.append(
            f'          <a class="social-link" href="{html.escape(link["url"], quote=True)}" '
            f'target="_blank" rel="noopener noreferrer">{icon_svg}<span>{html.escape(link["label"])}</span></a>'
        )
    if profile.get("email_b64_rev"):
        social_items.append(
            f'          <button type="button" class="social-link" id="email-btn" '
            f'data-e="{html.escape(profile["email_b64_rev"], quote=True)}" '
            f'title="Click to reveal and copy email">'
            f'{ICONS["email"]}<span class="email-label">Email</span></button>'
        )

    bio_html = "\n".join(
        f"          <p>{markdown_links_to_html(p)}</p>"
        for p in profile.get("bio_paragraphs", [])
    )

    scholar_note_html = (
        f'<span class="scholar-note">Full list on '
        f'<a href="{html.escape(scholar_url, quote=True)}" target="_blank" rel="noopener noreferrer">Google Scholar</a>'
        f" &middot; * equal contribution</span>"
        if scholar_url
        else '<span class="scholar-note">* equal contribution</span>'
    )

    now = dt.date.today()
    updated_label = now.strftime("%b %Y")
    css_ver = file_hash(ROOT / "assets/css/style.css")
    js_ver = file_hash(ROOT / "assets/js/site.js")

    page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(profile["title"])}</title>
  <meta name="description" content="{html.escape(profile["description"])}">
  <link rel="stylesheet" href="assets/css/style.css?v={css_ver}">
  <script>
    (function () {{
      var t = localStorage.getItem("theme");
      if (t === "light" || t === "dark") document.documentElement.setAttribute("data-theme", t);
    }})();
  </script>
</head>
<body>
  <div class="page">
    <header class="topbar">
      <button type="button" class="theme-toggle" id="theme-toggle" aria-label="Toggle color theme" title="Toggle light/dark theme">
        <svg class="icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <circle cx="12" cy="12" r="4"/>
          <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>
        </svg>
        <svg class="icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>
        </svg>
      </button>
    </header>

    <main>
      <section class="hero" aria-label="About">
        <div class="hero-photo-wrap">
          <img class="hero-photo" src="{html.escape(profile["photo"], quote=True)}" alt="{html.escape(profile["name"])}" width="152" height="152">
        </div>
        <div class="hero-body">
          <h1 class="hero-title">{html.escape(profile["name"])}</h1>
          <p class="hero-subtitle">{html.escape(profile["subtitle"])}</p>
          <div class="social-links">
{chr(10).join(social_items)}
          </div>
          <div class="bio">
{bio_html}
          </div>
        </div>
      </section>

      <section class="publications" id="publications" aria-labelledby="publications-heading">
        <div class="section-header">
          <div class="section-title-group">
            <h2 class="section-title" id="publications-heading">Publications</h2>
            {scholar_note_html}
          </div>
          <div class="filter-control" role="group" aria-label="Filter publications">
            <button type="button" class="filter-btn" data-filter="all" aria-pressed="true">
              All<span class="filter-count">{total_count}</span>
            </button>
            <button type="button" class="filter-btn" data-filter="selected" aria-pressed="false">
              Selected<span class="filter-count">{selected_count}</span>
            </button>
          </div>
        </div>

{chr(10).join(year_blocks)}
      </section>
    </main>

    <footer class="footer">
      <span>&copy; {now.year} {html.escape(profile["name"])}</span>
      <span>Updated {updated_label}</span>
    </footer>
  </div>

  <script src="assets/js/site.js?v={js_ver}" defer></script>
</body>
</html>
"""

    OUT_PATH.write_text(page_html, encoding="utf-8")
    print(f"Built {OUT_PATH} ({total_count} publications, {selected_count} selected).")


if __name__ == "__main__":
    build()
