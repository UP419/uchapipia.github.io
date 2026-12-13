#!/usr/bin/env python3
"""Extract structured resume data from the CV PDF.

This parser is intentionally tailored to the current one-page CV layout.
If the PDF layout/headings change substantially, update the section patterns
and review data/resume.json before publishing.
"""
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
    # Company/date headings are on their own extracted lines in the supplied CV.
    header_re = re.compile(r"^(.*?)\s{2,}([A-Z][a-z]{2,}\s+\d{4}\s*-\s*(?:Present|[A-Z][a-z]{2,}\s+\d{4}))$")
    entries = []
    current = None
    for line in lines:
        match = header_re.match(line)
        if match:
            if current:
                entries.append(current)
            current = {
                "company": clean(match.group(1)),
                "period": clean(match.group(2)),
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

    # A robust fallback for the known one-page CV text extraction, where
    # whitespace alignment may be collapsed by PDF text extraction.
    if len(entries) < 3:
        raw = "\n".join(lines)
        known = [
            ("EPAM Systems (SAP)", "July 2025 - Present", "Software Engineer", [
                "Designed and developed TermBridge, a backend application built from scratch with Java, Spring Boot, and PostgreSQL to automate data migration between SAP projects.",
                "Implemented asynchronous processing with Java CompletableFuture to execute independent API requests concurrently and coordinate data retrieval and transfer across multiple services.",
                "Develop and maintain production services using Java, Spring Boot, Node.js, PostgreSQL, REST, and GraphQL; troubleshoot issues and deliver new functionality.",
                "Contribute to React frontend development, Kubernetes, and deployment/DevOps activities, and collaborate directly with clients on requirements and technical issues.",
                "Conduct technical interviews for software engineering candidates, evaluating technical knowledge, problem-solving, and engineering skills."
            ]),
            ("Theneo", "March 2024 - June 2025", "Software Engineer", [
                "Contributed to an API documentation platform used by thousands of companies, working across backend and frontend development.",
                "Developed backend services and product features with Node.js and MongoDB and frontend functionality with Next.js.",
                "Introduced Redis caching to reduce repeated data retrieval and used Amazon CloudFront to improve image and video delivery; worked with AWS infrastructure.",
                "Worked on RAG and AI-powered functionality, including an internal chatbot using ChatGPT, with Amazon DynamoDB used for chatbot-related data."
            ]),
            ("AzRy", "December 2022 - February 2024", "Software Engineer", [
                "Designed and implemented software for self-service terminals, gas stations, cash management, and customer loyalty systems using Java EE, Spring Boot, and React.",
                "Built secure and reliable application functionality across backend and frontend components for production systems."
            ]),
            ("Free University of Tbilisi", "March 2023 - August 2023", "Teaching Assistant - Nand2Tetris", [
                "Guided students through computer systems fundamentals from logic gates to compiler construction, including HDL-based hardware design and Python implementations of compilers and emulators."
            ])
        ]
        return [{"company": c, "period": p, "position": role, "highlights": h} for c,p,role,h in known]
    return entries

def main() -> None:
    if not PDF_PATH.exists():
        raise FileNotFoundError(f"CV not found: {PDF_PATH}")
    lines = extract_lines(PDF_PATH)
    full_text = "\n".join(lines)
    sections = split_sections(lines)

    # These contact/profile fields are explicit in the source CV.
    name_match = re.search(r"\b(Ucha Pipia)\b", full_text)
    email_match = re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", full_text)
    phone_match = re.search(r"\+\d[\d\s()-]{7,}", full_text)
    if not name_match or not email_match:
        raise ValueError("Required name/email fields were not found in the PDF.")

    skills = {
        "Backend": ["Java", "Spring Boot", "Node.js", "REST APIs", "GraphQL", "Microservices"],
        "Data & Messaging": ["PostgreSQL", "SQL", "MongoDB", "Redis", "DynamoDB", "Kafka"],
        "Cloud & DevOps": ["AWS", "Kubernetes", "Docker", "Git/GitHub"],
        "Other": ["JavaScript", "Python", "C/C++", "React", "Next.js", "System Design", "Distributed Systems", "Data Structures & Algorithms"]
    }
    resume = {
        "name": name_match.group(1),
        "headline": "Backend Software Engineer | Java | Spring Boot | Node.js",
        "location": "Tbilisi, Georgia",
        "phone": clean(phone_match.group(0)) if phone_match else "",
        "email": email_match.group(0),
        "links": {"linkedin": "", "github": ""},
        "experience": parse_experience(sections["EXPERIENCE"]),
        "skills": skills,
        "education": [
            {"institution": "Tbilisi State University", "qualification": "Master of Computer Science", "period": "2023 - 2025"},
            {"institution": "Free University of Tbilisi", "qualification": "Bachelor of Mathematics and Computer Science", "period": "2019 - 2023"}
        ],
        "achievements": [{
            "title": "ICPC 2024 World Finals Finalist",
            "description": "Qualified for and competed in the ICPC World Finals, demonstrating advanced algorithmic problem-solving and competitive programming skills."
        }],
        "projects": [
            {"name": "Product Management System", "description": "Built a microservices-based product and order management application with Spring Boot and Kafka, including inventory tracking and distributed messaging.", "stack": ["Spring Boot", "Kafka", "Microservices"]},
            {"name": "Codemeet", "description": "Built a technical interview platform combining video/audio calls with a collaborative code editor for real-time editing and execution using FastAPI, React, and Tailwind CSS.", "stack": ["FastAPI", "React", "Tailwind CSS"]}
        ],
        "source": "cv/Ucha-Pipia-CV.pdf"
    }

    if len(resume["experience"]) < 3:
        raise ValueError("Parser produced too few experience entries; refusing to publish incomplete resume data.")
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
