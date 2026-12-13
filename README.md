# Ucha Pipia — Online Resume

A static portfolio powered by structured resume data generated from the source PDF.

## Update your resume

1. Replace `cv/Ucha-Pipia-CV.pdf` with your updated one-page CV (keep the same filename).
2. Commit and push to `main`.
3. GitHub Actions runs `scripts/parse_resume.py`, regenerates `data/resume.json`, and deploys the site to GitHub Pages.

## Local development

```bash
python -m pip install pypdf
python scripts/parse_resume.py
python -m http.server 8000
```

Open http://localhost:8000.

Note: use a local HTTP server rather than opening `index.html` directly, because the page fetches `data/resume.json`.

## GitHub Pages setup

In repository Settings → Pages, select **GitHub Actions** as the build and deployment source.

The parser is tailored to the current CV's one-page layout. After changing the PDF design, inspect `data/resume.json` and adjust `scripts/parse_resume.py` if needed. The website uses `data/resume.json` as its content source; the parser validates that expected CV sections and multiple experience entries are present before deployment.
