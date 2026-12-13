#!/usr/bin/env python3
"""Extract structured resume data from the source CV PDF."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
PDF_PATH = ROOT / "cv" / "Ucha-Pipia-CV.pdf"
OUTPUT_PATH = ROOT / "data" / "resume.json"

SECTION_HEADINGS = {
    "EXPERIENCE", "TECHNICAL SKILLS", "EDUCATION", "ACHIEVEMENT", "SELECTED PROJECTS"
}

DATE_RE = re.compile(r"((?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{4}\s*-\s*(?:Present|(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{4}))", re.I)

def clean(line: str) -> str:
    return re.sub(r"\s+", " ", line).strip()

def extract_lines(pdf_path: Path) -> list[str]:
    reader = PdfReader(str(pdf_path))
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    return [clean(line) for line in text.splitlines() if clean(line)]

def split_sections(lines: list[str]) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {}
    current = None
    for line in lines:
        heading = line.upper()
        if heading in SECTION_HEADINGS:
            current = heading
            sections[current] = []
        elif current:
            sections[current].append(line)
    missing = SECTION_HEADINGS - sections.keys()
    if missing:
        raise ValueError(f"Could not find CV sections: {', '.join(sorted(missing))}")
    return sections

def parse_bullets(lines: list[str]) -> list[str]:
    bullets = []
    for line in lines:
        line = re.sub(r"^[•▪●\-]\s*", "", line).strip()
        if line:
            if bullets and not re.match(r"^[A-Z][A-Za-z &/()-]+:", line):
                # PDF extraction can wrap a bullet onto a following line.
                # Join short continuation lines to the preceding bullet.
                if len(line) < 180 and not re.match(r"^[A-Z].{0,45}\s-\s", line):
                    bullets[-1] += " " + line
                    continue
            bullets.append(line)
    return bullets

def parse_experience(lines: list[str]) -> list[dict]:
    entries = []
    current = None
    for line in lines:
        match = DATE_RE.search(line)
        if match:
            if current:
                entries.append(current)
            current = {
                "company": clean(line[:match.start()]),
                "period": clean(match.group(1)),
                "position": "",
                "highlights": []
            }
        elif current:
            if not current["position"] and not line.startswith(("•", "-", "▪")) and not current["highlights"]:
                # In the supplied CV, role appears in the company header as a suffix
                # or is represented by the standard role used across the experience section.
                if line.lower() in {"software engineer", "teaching assistant - nand2tetris"}:
                    current["position"] = line
                    continue
            if line.startswith(("•", "-", "▪")):
                current["highlights"].append(re.sub(r"^[•▪\-]\s*", "", line))
            elif current["highlights"]:
                current["highlights"][-1] += " " + line
            elif line:
                current["highlights"].append(line)
    if current:
        entries.append(current)

    return entries

def parse_items(lines: list[str]) -> list[dict]:
    """Parse simple CV entries such as `Name — description` without filling in defaults."""
    result = []
    for item in parse_bullets(lines):
        if " — " in item:
            title, description = item.split(" — ", 1)
        elif ": " in item:
            title, description = item.split(": ", 1)
        else:
            title, description = item, ""
        result.append({"title": title.strip(), "description": description.strip()})
    return result

def main() -> None:
    if not PDF_PATH.exists():
        raise FileNotFoundError(f"CV not found: {PDF_PATH}")
    lines = extract_lines(PDF_PATH)
    full_text = "\n".join(lines)
    sections = split_sections(lines)

    name_match = re.search(r"^[A-Z][\w'-]+(?:\s+[A-Z][\w'-]+)+$", lines[0]) if lines else None
    email_match = re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", full_text)
    phone_match = re.search(r"\+\d[\d\s()-]{7,}", full_text)
    if not name_match or not email_match:
        raise ValueError("Required name/email fields were not found in the PDF.")

    skills = {}
    for line in sections["TECHNICAL SKILLS"]:
        if ":" in line:
            group, values = line.split(":", 1)
            skills[clean(group)] = [clean(value) for value in re.split(r"[,;|]", values) if clean(value)]
        elif line:
            skills.setdefault("Skills", []).extend(clean(value) for value in re.split(r"[,;|]", line) if clean(value))
    education = []
    for item in parse_bullets(sections["EDUCATION"]):
        period_match = DATE_RE.search(item)
        period = clean(period_match.group(1)) if period_match else ""
        institution = clean(item[:period_match.start()]) if period_match else item
        education.append({"institution": institution, "qualification": "", "period": period})
    projects = [{"name": entry["title"], "description": entry["description"], "stack": []} for entry in parse_items(sections["SELECTED PROJECTS"])]
    achievements = parse_items(sections["ACHIEVEMENT"])
    resume = {
        "name": name_match.group(1),
        "headline": " | ".join(filter(None, [
            parse_experience(sections["EXPERIENCE"])[0].get("position", "") if parse_experience(sections["EXPERIENCE"]) else "",
            ", ".join(skills.get("Skills", [])[:3])
        ])),
        "location": "",
        "phone": clean(phone_match.group(0)) if phone_match else "",
        "email": email_match.group(0),
        "intro": " ".join(entry["highlights"][0] for entry in parse_experience(sections["EXPERIENCE"]) if entry["highlights"]),
        "summary": " ".join(entry["highlights"][0] for entry in parse_experience(sections["EXPERIENCE"]) if entry["highlights"]),
        "contact_message": "",
        "links": {},
        "experience": parse_experience(sections["EXPERIENCE"]),
        "skills": skills,
        "education": education,
        "achievements": achievements,
        "projects": projects,
        "source": "cv/Ucha-Pipia-CV.pdf"
    }

    if not resume["experience"]:
        raise ValueError("No experience entries were found in the PDF.")
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(resume, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Generated {OUTPUT_PATH.relative_to(ROOT)}")
    print(f"Found {len(resume['experience'])} experience entries, {len(resume['projects'])} projects.")

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Resume generation failed: {exc}", file=sys.stderr)
        raise
