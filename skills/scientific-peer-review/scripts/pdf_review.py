#!/usr/bin/env python3
"""
PDF Review Parser
Extract text from a manuscript PDF or Markdown file and segment it by IMRAD structure.
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional


def extract_text_from_pdf(pdf_path: str) -> str:
    """
    Extract text from a PDF file.

    Tries PyPDF2 first, then pdfplumber as a fallback.

    Args:
        pdf_path: Path to the PDF file.

    Returns:
        Extracted text.
    """
    text = ""
    errors = []

    # Try PyPDF2 first
    try:
        import PyPDF2
        with open(pdf_path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            pages = []
            for i, page in enumerate(reader.pages):
                try:
                    page_text = page.extract_text() or ""
                    pages.append(page_text)
                except Exception as exc:
                    errors.append(f"PyPDF2 page {i+1}: {exc}")
            text = "\n".join(pages)
        if text.strip():
            return text
    except Exception as exc:
        errors.append(f"PyPDF2: {exc}")

    # Fallback to pdfplumber
    try:
        import pdfplumber
        pages = []
        with pdfplumber.open(pdf_path) as pdf:
            for i, page in enumerate(pdf.pages):
                try:
                    page_text = page.extract_text() or ""
                    pages.append(page_text)
                except Exception as exc:
                    errors.append(f"pdfplumber page {i+1}: {exc}")
        text = "\n".join(pages)
        if text.strip():
            return text
    except Exception as exc:
        errors.append(f"pdfplumber: {exc}")

    if not text.strip():
        print(
            f"Warning: could not extract text from PDF. Errors: {'; '.join(errors)}",
            file=sys.stderr,
        )

    return text


def read_text_file(file_path: str) -> str:
    """Read a plain text or Markdown file."""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    except UnicodeDecodeError:
        # Try fallback encoding
        with open(file_path, "r", encoding="latin-1") as f:
            return f.read()


def load_manuscript_text(input_path: str) -> str:
    """
    Load manuscript text from PDF or text/Markdown.

    Args:
        input_path: Path to input file.

    Returns:
        Raw text content.
    """
    path = Path(input_path)
    suffix = path.suffix.lower()

    if suffix == ".pdf":
        return extract_text_from_pdf(input_path)
    elif suffix in {".md", ".txt", ".markdown", ".rst"}:
        return read_text_file(input_path)
    else:
        # Try text first, then PDF
        try:
            return read_text_file(input_path)
        except Exception:
            return extract_text_from_pdf(input_path)


def segment_imrad(text: str) -> Dict[str, str]:
    """
    Segment manuscript text into IMRAD sections using heuristics.

    Args:
        text: Raw manuscript text.

    Returns:
        Dictionary of section name to content.
    """
    # Normalize whitespace
    text = re.sub(r"\r\n?", "\n", text)
    text = re.sub(r"[ \t]+", " ", text)

    # Patterns tolerate Markdown/rST headings (# Abstract, ## Methods, etc.)
    section_patterns = {
        "abstract": [
            r"(?i)^\s*#*\s*abstract\b",
            r"(?i)^\s*#*\s*summary\b",
        ],
        "introduction": [
            r"(?i)^\s*#*\s*introduction\b",
            r"(?i)^\s*#*\s*background\b",
            r"(?i)^\s*#*\s*1\.?\s+introduction\b",
        ],
        "methods": [
            r"(?i)^\s*#*\s*methods?\b",
            r"(?i)^\s*#*\s*materials?\s+and\s+methods?\b",
            r"(?i)^\s*#*\s*methodology\b",
            r"(?i)^\s*#*\s*experimental\s+(?:procedures?|setup)\b",
            r"(?i)^\s*#*\s*2\.?\s+methods?\b",
        ],
        "results": [
            r"(?i)^\s*#*\s*results?\b",
            r"(?i)^\s*#*\s*findings\b",
            r"(?i)^\s*#*\s*3\.?\s+results?\b",
        ],
        "discussion": [
            r"(?i)^\s*#*\s*discussion\b",
            r"(?i)^\s*#*\s*4\.?\s+discussion\b",
        ],
        "conclusion": [
            r"(?i)^\s*#*\s*conclusions?\b",
            r"(?i)^\s*#*\s*concluding\s+remarks?\b",
        ],
        "acknowledgments": [
            r"(?i)^\s*#*\s*acknowledgments?\b",
            r"(?i)^\s*#*\s*acknowledgements?\b",
        ],
        "references": [
            r"(?i)^\s*#*\s*references?\b",
            r"(?i)^\s*#*\s*bibliography\b",
            r"(?i)^\s*#*\s*literature\s+cited\b",
        ],
        "supplementary": [
            r"(?i)^\s*#*\s*supplementary\s+(?:materials?|information|data)\b",
            r"(?i)^\s*#*\s*supporting\s+information\b",
        ],
    }

    lines = text.splitlines()
    section_boundaries = {}
    current_section = "front_matter"
    ordered_sections = [current_section]

    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            continue
        matched_section = None
        for section, patterns in section_patterns.items():
            if section in section_boundaries:
                # Already found this section; skip to avoid re-matching sub-headings
                continue
            for pattern in patterns:
                if re.match(pattern, stripped):
                    matched_section = section
                    break
            if matched_section:
                break

        if matched_section:
            section_boundaries[matched_section] = i
            if ordered_sections[-1] != matched_section:
                ordered_sections.append(matched_section)
            current_section = matched_section

    # Build sections based on boundaries
    sections = {}
    boundary_items = sorted(
        ((line_no, name) for name, line_no in section_boundaries.items()),
        key=lambda x: x[0],
    )

    for idx, (line_no, name) in enumerate(boundary_items):
        end_line = boundary_items[idx + 1][0] if idx + 1 < len(boundary_items) else len(lines)
        section_text = "\n".join(lines[line_no:end_line]).strip()
        # Remove the section header line itself for cleaner output
        section_lines = section_text.splitlines()
        if section_lines:
            first_line = section_lines[0].strip()
            if re.match(
                r"(?i)^\s*#*\s*(abstract|summary|introduction|background|methods?|materials?|methodology|experimental|results?|findings|discussion|conclusions?|acknowledgments?|references?|bibliography|supplementary|supporting)\b",
                first_line,
            ):
                section_text = "\n".join(section_lines[1:]).strip()
        sections[name] = section_text

    # Front matter (before first detected section)
    if boundary_items:
        first_boundary = boundary_items[0][0]
        front_text = "\n".join(lines[:first_boundary]).strip()
        if front_text:
            sections["front_matter"] = front_text
    else:
        sections["front_matter"] = text.strip()

    # Detect title from front matter or first non-empty line, stripping Markdown heading markers
    title = ""
    for line in lines:
        stripped = line.strip()
        if stripped and len(stripped) > 5:
            title = re.sub(r"^#+\s*", "", stripped).strip()
            break
    sections["title"] = title

    return sections


def detect_research_type(sections: Dict[str, str]) -> str:
    """
    Infer the likely research type from section content.

    Args:
        sections: IMRAD sections.

    Returns:
        Inferred research type label.
    """
    full_text = "\n".join(sections.values()).lower()

    indicators = {
        "systematic_review": ["prisma", "systematic review", "meta-analysis", "meta-analysis", "search strategy"],
        "clinical_trial": ["randomized", "rct", "clinical trial", "consort", "intervention"],
        "observational_study": ["cohort", "case-control", "cross-sectional", "strobe", "observational"],
        "preclinical_animal": ["animal", "mice", "rat ", "rats", "iacuc", "arrive"],
        "computational": ["algorithm", "simulation", "machine learning", "deep learning", "model"],
        "case_report": ["case report", "care guidelines"],
    }

    scores = {rtype: 0 for rtype in indicators}
    for rtype, keywords in indicators.items():
        for kw in keywords:
            scores[rtype] += full_text.count(kw)

    best = max(scores, key=scores.get)
    if scores[best] == 0:
        return "original_research"
    return best


def build_review_json(input_path: str, text: str, sections: Dict[str, str]) -> Dict:
    """Build the structured JSON output for the parsed manuscript."""
    return {
        "source_file": input_path,
        "word_count": len(text.split()),
        "character_count": len(text),
        "research_type": detect_research_type(sections),
        "sections": sections,
        "section_order": [k for k in sections if k != "title"],
    }


def main():
    """Command-line interface."""
    parser = argparse.ArgumentParser(
        description="Parse a manuscript PDF or Markdown file into IMRAD sections.",
        epilog="Example: python pdf_review.py manuscript.pdf --output parsed.json",
    )
    parser.add_argument(
        "input",
        help="Path to manuscript file (PDF, .md, .txt)",
    )
    parser.add_argument(
        "--output",
        "-o",
        help="Output JSON file (default: stdout)",
    )
    parser.add_argument(
        "--format",
        choices=["json", "markdown"],
        default="json",
        help="Output format (default: json)",
    )
    args = parser.parse_args()

    text = load_manuscript_text(args.input)
    if not text or not text.strip():
        print(
            f"Error: no text extracted from {args.input}",
            file=sys.stderr,
        )
        sys.exit(1)

    sections = segment_imrad(text)
    review_data = build_review_json(args.input, text, sections)

    if args.format == "json":
        output = json.dumps(review_data, indent=2, ensure_ascii=False)
    else:
        output = format_markdown(review_data)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output)
        print(f"Parsed manuscript saved to: {args.output}")
    else:
        print(output)


def format_markdown(data: Dict) -> str:
    """Format parsed manuscript as Markdown."""
    md = "# Manuscript Structure Review\n\n"
    md += f"**Source**: {data['source_file']}\n\n"
    md += f"**Word count**: {data['word_count']}\n\n"
    md += f"**Detected research type**: {data['research_type']}\n\n"
    md += "## Sections\n\n"

    for section in data["section_order"]:
        content = data["sections"].get(section, "").strip()
        if not content:
            continue
        md += f"### {section.replace('_', ' ').title()}\n\n"
        # Truncate very long sections for readability
        preview = content[:2000]
        if len(content) > 2000:
            preview += f"\n\n_... ({len(content) - 2000} more characters)_"
        md += preview + "\n\n"

    return md


if __name__ == "__main__":
    main()
