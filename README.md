# mitscha.github.io

Personal academic website for Michael Tschannen. Zero-dependency static site generated from `data/profile.json` and `data/papers.bib`.

## Build & Preview

```bash
python3 build.py
python3 -m http.server 8000
```

Open `http://localhost:8000` to preview. Commit `index.html` alongside any edits to `data/` or `assets/` to deploy directly via GitHub Pages.
