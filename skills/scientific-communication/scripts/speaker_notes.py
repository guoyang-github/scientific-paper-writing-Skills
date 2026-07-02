#!/usr/bin/env python3
"""
Generate speaker notes for a slide deck plan or an existing PowerPoint file.

Input sources:
  - Markdown slide plan (e.g. presentation_plan.md produced by narrative_extractor.py)
  - PowerPoint file (.pptx)

Output is a Markdown file (`speaker_notes.md`) with one section per slide,
including a concise speaking script, timing guidance, and a transition cue.
"""

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


def read_markdown(path: Path) -> str:
    """Read a Markdown file, exiting gracefully on failure."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        print(f"Error: file not found: {path}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error reading {path}: {e}", file=sys.stderr)
        sys.exit(1)


def parse_slide_plan(text: str) -> List[Dict]:
    """Parse a Markdown slide plan into slide records."""
    slides: List[Dict] = []
    current: Optional[Dict] = None

    lines = text.splitlines()
    for line in lines:
        # Skip frontmatter
        if line.strip() == "---":
            continue

        heading_match = re.match(r"^#{2,3}\s+Slide\s+(\d+).*?[-—]\s*(.+)$", line, re.IGNORECASE)
        if heading_match:
            if current:
                slides.append(current)
            current = {
                "slide_number": int(heading_match.group(1)),
                "title": heading_match.group(2).strip(),
                "bullets": [],
                "speaker_note": "",
            }
            continue

        bullet_match = re.match(r"^[-*]\s+(.+)$", line)
        if bullet_match and current is not None:
            current["bullets"].append(bullet_match.group(1).strip())
            continue

        note_match = re.match(r"(?i)^\*\*Speaker note\*\*:\s*(.+)$", line)
        if note_match and current is not None:
            current["speaker_note"] = note_match.group(1).strip()

    if current:
        slides.append(current)

    return slides


def parse_pptx(path: Path) -> List[Dict]:
    """Parse a PowerPoint file into slide records (best effort)."""
    try:
        from pptx import Presentation
    except ImportError:
        print("Error: python-pptx is required to read .pptx files.", file=sys.stderr)
        sys.exit(1)

    prs = Presentation(path)
    slides: List[Dict] = []

    for i, slide in enumerate(prs.slides, start=1):
        title = ""
        bullets: List[str] = []
        for shape in slide.shapes:
            if not shape.has_text_frame:
                continue
            text = shape.text_frame.text.strip()
            if not text:
                continue
            if shape.shape_type == 1 or shape.name.lower().startswith("title"):  # TITLE
                title = text
            else:
                for paragraph in shape.text_frame.paragraphs:
                    para_text = paragraph.text.strip()
                    if para_text:
                        bullets.append(para_text)
        slides.append(
            {
                "slide_number": i,
                "title": title or f"Slide {i}",
                "bullets": bullets[:6],
                "speaker_note": "",
            }
        )

    return slides


def estimate_timing(slide: Dict, total_minutes: Optional[float]) -> Dict[str, float]:
    """Estimate speaking seconds for a slide based on content density."""
    base_seconds = 45.0
    bullet_bonus = min(len(slide.get("bullets", [])) * 10.0, 60.0)
    text_length = len(" ".join(slide.get("bullets", [])))
    word_bonus = min(text_length / 5.0, 60.0)
    estimated = base_seconds + bullet_bonus + word_bonus

    if total_minutes:
        target_total = total_minutes * 60.0
        current_total = sum(
            base_seconds
            + min(len(s.get("bullets", [])) * 10.0, 60.0)
            + min(len(" ".join(s.get("bullets", []))) / 5.0, 60.0)
            for s in [slide]
        )
        # Simple proportional scaling would require all slides; we only warn here.
        if estimated > target_total / max(len(slide.get("bullets", [1])), 1):
            estimated = max(estimated * 0.8, 30.0)

    return {"estimated_seconds": round(estimated, 1), "word_count": int(text_length / 5.0)}


def generate_note(slide: Dict) -> str:
    """Generate a natural-language speaker note for a slide."""
    title = slide.get("title", f"Slide {slide['slide_number']}")
    bullets = slide.get("bullets", [])

    if bullets:
        script_parts = [f"On this slide, '{title}', I want to emphasize three things."]
        for bullet in bullets[:3]:
            script_parts.append(f"First, {bullet}.")
        script_parts.append(
            "This connects back to our central question and sets up the next point."
        )
    else:
        script_parts = [
            f"This slide, '{title}', is a visual anchor.",
            "Walk the audience through what they are looking at, then state the one takeaway.",
        ]

    return " ".join(script_parts)


def build_notes(slides: List[Dict], total_minutes: Optional[float]) -> Dict:
    """Build the full speaker-notes data structure."""
    notes = []
    total_seconds = 0.0

    for slide in slides:
        timing = estimate_timing(slide, total_minutes)
        total_seconds += timing["estimated_seconds"]
        notes.append(
            {
                "slide_number": slide["slide_number"],
                "title": slide["title"],
                "estimated_seconds": timing["estimated_seconds"],
                "word_count": timing["word_count"],
                "note": slide.get("speaker_note") or generate_note(slide),
                "transition": "Next, let's look at..." if slide["slide_number"] < len(slides) else "Thank you — questions?",
            }
        )

    return {
        "total_slides": len(notes),
        "estimated_total_seconds": round(total_seconds, 1),
        "estimated_total_minutes": round(total_seconds / 60.0, 1),
        "slides": notes,
    }


def render_markdown(notes: Dict, source_file: str) -> str:
    """Render speaker notes as Markdown with YAML frontmatter."""
    frontmatter = {
        "title": f"Speaker Notes: {Path(source_file).name}",
        "research_question": "",
        "target_journal": "",
        "stage": "communication",
        "agent_skills_used": ["scientific-communication"],
        "generated_by": "scientific-communication",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "version": "1.0",
        "status": "draft",
    }

    md = "---\n"
    md += json.dumps(frontmatter, indent=2, ensure_ascii=False)
    md += "\n---\n\n"

    md += f"# Speaker Notes\n\n"
    md += f"**Source**: `{source_file}`\n\n"
    md += f"**Total slides**: {notes['total_slides']}\n\n"
    md += f"**Estimated duration**: {notes['estimated_total_minutes']} minutes\n\n"

    for slide in notes["slides"]:
        md += f"## Slide {slide['slide_number']} — {slide['title']}\n\n"
        md += f"- **Estimated time**: {slide['estimated_seconds']} seconds\n"
        md += f"- **Word count**: ~{slide['word_count']} words\n"
        md += f"- **Transition cue**: {slide['transition']}\n\n"
        md += f"**Script**: {slide['note']}\n\n"

    md += "## Delivery Tips\n\n"
    md += "- Speak slowly; pause after each key point.\n"
    md += "- Look at the audience, not the slides.\n"
    md += "- Use the transition cue to move smoothly between slides.\n"

    return md


def main():
    parser = argparse.ArgumentParser(
        description="Generate speaker notes for a slide plan or PowerPoint file.",
        epilog="Example: python scripts/speaker_notes.py presentation_plan.md -o speaker_notes.md",
    )
    parser.add_argument("input", help="Input Markdown slide plan or .pptx file")
    parser.add_argument("-o", "--output", help="Output Markdown file (default: stdout)")
    parser.add_argument(
        "--duration",
        type=float,
        help="Target total talk duration in minutes (for timing guidance)",
    )
    parser.add_argument(
        "--format",
        choices=["markdown", "json"],
        default="markdown",
        help="Output format (default: markdown)",
    )
    args = parser.parse_args()

    input_path = Path(args.input)

    if input_path.suffix.lower() == ".pptx":
        slides = parse_pptx(input_path)
    else:
        text = read_markdown(input_path)
        slides = parse_slide_plan(text)

    if not slides:
        print("Warning: no slides detected in input.", file=sys.stderr)

    notes = build_notes(slides, args.duration)

    if args.format == "json":
        output = json.dumps(notes, indent=2, ensure_ascii=False)
    else:
        output = render_markdown(notes, args.input)

    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(output)
            print(f"Wrote speaker notes to {args.output}", file=sys.stderr)
        except Exception as e:
            print(f"Error writing output: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(output)


if __name__ == "__main__":
    main()
