# Ucha Pipia — Online Resume

A static portfolio rendered from structured data extracted from the source PDF.

## Update your resume

1. Replace `cv/Ucha-Pipia-CV.pdf` with your updated one-page CV (keep the same filename).
2. Commit and push to `main`.
3. GitHub Actions runs `scripts/parse_resume.py` to regenerate `data/resume.json`, then deploys the site to GitHub Pages. The page reads that generated data at runtime, so your CV details are not copied into `index.html` or `app.js`.

## Local development

```bash
python -m pip install pypdf
python scripts/parse_resume.py
python -m http.server 8000
```

Open http://localhost:8000.

The PDF is the original, downloadable CV. `data/resume.json` is a machine-readable version extracted from that PDF so the website can render its sections. It is generated output, not a second manually maintained CV.

Note: use a local HTTP server rather than opening `index.html` directly, because the page fetches `data/resume.json`.

## GitHub Pages setup

In repository Settings → Pages, select **GitHub Actions** as the build and deployment source.

The parser reads the CV section headings and extracts their contents. When changing the PDF layout or headings, inspect `data/resume.json` and adjust `scripts/parse_resume.py` if needed.
