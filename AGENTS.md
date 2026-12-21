# AGENTS.md

Instructions for coding agents maintaining `mitscha.github.io`.

## Architecture
Zero-dependency static site generated from clean data files using Python 3 standard library only:
- `data/profile.json` — name, subtitle, bio paragraphs (Markdown `[label](url)` links supported), social links, and `email_b64_rev` (base64 of the reversed email string so the address never appears in plaintext in the repo or HTML).
- `data/papers.bib` — master BibTeX bibliography.
- `assets/teasers/<bibtex-key>.webp` — teaser pictures / model diagrams (`<=320×260` retina WebP) automatically matched by BibTeX key (optional `teaser = {path}` overrides).
- `assets/css/style.css` — styling (Swiss Minimalist, light default + dark mode toggle).
- `assets/js/site.js` — All/Selected filter, BibTeX drawer & copy, theme toggle, email copy.
- `build.py` — reads `data/` and writes `index.html` at the repository root.

## Adding or Updating a Publication
1. Edit `data/papers.bib` with a standard BibTeX entry (`@inproceedings`, `@article`, etc.).
2. Supported optional website-only fields (automatically stripped from the copyable BibTeX shown to visitors):
   - `selected = {true}` — includes the entry in the **Selected** filter.
   - `award = {Oral}` (or `Spotlight`, etc.) — renders an accent badge.
   - `code = {https://...}`, `colab = {https://...}`, `talk = {https://...}` — renders link pills.
   - `display_author = {Gemini Team (incl. Michael Tschannen)}` — compact display override for large tech reports.
3. Never put raw HTML inside BibTeX fields.
4. Rebuild:
   ```bash
   python3 build.py
   ```
5. Verify `index.html` renders cleanly in a browser (`python3 -m http.server 8000`) and commit both the edited data file(s) and regenerated `index.html`.
