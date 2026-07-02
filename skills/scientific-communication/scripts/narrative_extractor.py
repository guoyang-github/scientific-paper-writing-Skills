#!/usr/bin/env python3
"""
Extract a presentation narrative arc from a manuscript Markdown file.

Reads a manuscript (e.g. manuscript.md) produced by the scientific-manuscript
skill, identifies its structural sections, and emits a presentation plan
(`presentation_plan.md`) with a story-driven slide sequence, key talking
points, and suggested transitions.

Optionally enriches the narrative with related-work context from OpenAlex
when a topic/keyword is provided and the network is available. If the API
call fails, the script degrades gracefully and still produces the plan.
"""

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import requests


SECTION_PATTERNS = [
    ("title", re.compile(r"^#\s+(.+)$", re.MULTILINE)),
    ("abstract", re.compile(r"(?i)^#{1,2}\s*(abstract|summary)\s*$\s*(.*?)(?=^#{1,2}\s|\Z)", re.MULTILINE | re.DOTALL)),
    ("introduction", re.compile(r"(?i)^#{1,2}\s*(introduction|background)\s*$\s*(.*?)(?=^#{1,2}\s|\Z)", re.MULTILINE | re.DOTALL)),
    ("methods", re.compile(r"(?i)^#{1,2}\s*(methods|materials and methods|methodology)\s*$\s*(.*?)(?=^#{1,2}\s|\Z)", re.MULTILINE | re.DOTALL)),
    ("results", re.compile(r"(?i)^#{1,2}\s*(results?)\s*$\s*(.*?)(?=^#{1,2}\s|\Z)", re.MULTILINE | re.DOTALL)),
    ("discussion", re.compile(r"(?i)^#{1,2}\s*(discussion)\s*$\s*(.*?)(?=^#{1,2}\s|\Z)", re.MULTILINE | re.DOTALL)),
    ("conclusion", re.compile(r"(?i)^#{1,2}\s*(conclusion|concluding remarks)\s*$\s*(.*?)(?=^#{1,2}\s|\Z)", re.MULTILINE | re.DOTALL)),
]


def read_file(path: Path) -> str:
    """Read a text file, exiting gracefully on failure."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        print(f"Error: file not found: {path}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error reading {path}: {e}", file=sys.stderr)
        sys.exit(1)


def parse_sections(text: str) -> Dict[str, str]:
    """Extract standard IMRaD-ish sections from a Markdown manuscript."""
    sections: Dict[str, str] = {}

    # First line as title fallback
    title_match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
    if title_match:
        sections["title"] = title_match.group(1).strip()

    for name, pattern in SECTION_PATTERNS:
        if name == "title":
            continue
        match = pattern.search(text)
        if match:
            sections[name] = re.sub(r"\s+", " ", match.group(2).strip())

    return sections


def extract_key_findings(results_text: str, max_findings: int = 4) -> List[str]:
    """Extract candidate key findings from the Results section."""
    if not results_text:
        return []

    findings = []
    # Sentences containing quantitative signals
    quantitative = re.findall(
        r"[^.]*?(?:\d+(?:\.\d+)?%?|p\s*[<>=]\s*0?\.\d+|significant(?:ly)?)[^.]*\.",
        results_text,
        flags=re.IGNORECASE,
    )
    findings.extend([s.strip() for s in quantitative[:max_findings]])

    # Fallback: first few sentences
    if not findings:
        sentences = re.split(r"(?<=[.!?])\s+", results_text)
        findings = [s.strip() for s in sentences[:max_findings] if len(s.strip()) > 20]

    return findings


def extract_takeaways(conclusion_text: str, max_takeaways: int = 3) -> List[str]:
    """Extract concise takeaways from the Conclusion/Discussion section."""
    if not conclusion_text:
        return []

    # Sentences that summarize (we, show, demonstrate, conclude, suggest)
    summarizers = re.findall(
        r"[^.]*?(?:we show|we demonstrate|our findings|we conclude|taken together|in summary|overall)[^.]*\.",
        conclusion_text,
        flags=re.IGNORECASE,
    )
    candidates = [s.strip() for s in summarizers[:max_takeaways]]

    if not candidates:
        sentences = re.split(r"(?<=[.!?])\s+", conclusion_text)
        candidates = [s.strip() for s in sentences[:max_takeaways] if len(s.strip()) > 20]

    return candidates


def fetch_openalex_context(query: str, limit: int = 3) -> List[Dict[str, str]]:
    """Fetch a few highly-cited related works from OpenAlex (best effort)."""
    try:
        url = "https://api.openalex.org/works"
        params = {"search": query, "per-page": limit, "sort": "cited_by_count:desc"}
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()
        papers = []
        for work in data.get("results", [])[:limit]:
            papers.append(
                {
                    "title": work.get("display_name", ""),
                    "cited_by_count": work.get("cited_by_count", 0),
                    "openalex_id": work.get("id", ""),
                }
            )
        return papers
    except Exception as e:
        print(f"OpenAlex enrichment skipped: {e}", file=sys.stderr)
        return []


def build_presentation_plan(
    sections: Dict[str, str],
    findings: List[str],
    takeaways: List[str],
    related_work: List[Dict[str, str]],
) -> Dict:
    """Build a structured presentation plan."""
    title = sections.get("title", "Untitled Presentation")
    problem_gap = sections.get("introduction", sections.get("abstract", ""))[:400]
    methods_summary = sections.get("methods", "")[:300]

    slides = [
        {
            "slide_number": 1,
            "role": "hook",
            "title": title,
            "content": [
                "Why this question matters now",
                "One-sentence stake for the audience",
            ],
            "speaker_note": "Open with the question, not the answer. Connect to audience interest.",
        },
        {
            "slide_number": 2,
            "role": "context",
            "title": "The Gap",
            "content": [problem_gap[:200] + "..." if len(problem_gap) > 200 else problem_gap],
            "speaker_note": "Establish what is known and what is missing. Cite 1-2 key papers.",
        },
        {
            "slide_number": 3,
            "role": "approach",
            "title": "What We Did",
            "content": [methods_summary[:200] + "..." if len(methods_summary) > 200 else methods_summary],
            "speaker_note": "Keep methods high-level. Focus on design logic, not every parameter.",
        },
    ]

    for i, finding in enumerate(findings, start=4):
        slides.append(
            {
                "slide_number": i,
                "role": "result",
                "title": f"Finding {i - 3}",
                "content": [finding],
                "speaker_note": "State the result, then interpret it in one sentence.",
            }
        )

    slides.append(
        {
            "slide_number": len(slides) + 1,
            "role": "synthesis",
            "title": "What It Means",
            "content": takeaways if takeaways else ["Summarize the main implication here"],
            "speaker_note": "Bridge results to broader meaning. Avoid introducing new data.",
        }
    )

    slides.append(
        {
            "slide_number": len(slides) + 1,
            "role": "closing",
            "title": "Take-Home Message",
            "content": [takeaways[0] if takeaways else title],
            "speaker_note": "End with one memorable sentence. Pause before Q&A.",
        }
    )

    plan = {
        "title": title,
        "story_arc": {
            "setup": f"Why {title.lower()} is an important open question.",
            "conflict": "Gap or limitation that motivates the study.",
            "resolution": "Key finding and its implication.",
        },
        "audience_recommendation": "expert",
        "estimated_slides": len(slides),
        "slides": slides,
        "transitions": [
            "From the broad question to the specific gap...",
            "Having established the gap, here is how we approached it...",
            "This design led to three main findings...",
            "Taken together, these findings suggest...",
        ],
        "related_work_context": related_work,
    }
    return plan


def render_markdown(plan: Dict, source_file: str) -> str:
    """Render the plan as Markdown with YAML frontmatter."""
    today = datetime.now().strftime("%Y-%m-%d")
    frontmatter = {
        "title": plan["title"],
        "research_question": plan["title"],
        "target_journal": "",
        "stage": "communication",
        "agent_skills_used": ["scientific-communication"],
        "generated_by": "scientific-communication",
        "date": today,
        "version": "1.0",
        "status": "draft",
    }

    md = "---\n"
    md += json.dumps(frontmatter, indent=2, ensure_ascii=False)
    md += "\n---\n\n"

    md += f"# Presentation Plan: {plan['title']}\n\n"
    md += f"**Source manuscript**: `{source_file}`\n\n"
    md += f"**Estimated slides**: {plan['estimated_slides']}\n\n"

    md += "## Story Arc\n\n"
    for key, value in plan["story_arc"].items():
        md += f"- **{key.capitalize()}**: {value}\n"
    md += "\n"

    md += "## Slide Sequence\n\n"
    for slide in plan["slides"]:
        md += f"### Slide {slide['slide_number']} — {slide['title']} ({slide['role']})\n\n"
        for bullet in slide["content"]:
            md += f"- {bullet}\n"
        md += f"\n**Speaker note**: {slide['speaker_note']}\n\n"

    md += "## Suggested Transitions\n\n"
    for transition in plan["transitions"]:
        md += f"- {transition}\n"
    md += "\n"

    if plan.get("related_work_context"):
        md += "## Related-Work Context (OpenAlex)\n\n"
        for paper in plan["related_work_context"]:
            md += f"- {paper['title']} (cited by {paper['cited_by_count']})\n"
        md += "\n"

    md += "## Prompt Template for Next Step\n\n"
    md += "Use the slide sequence above with `scripts/generate_slide_image.py` or "
    md += "`scripts/speaker_notes.py` to produce individual slides and notes.\n"

    return md


def main():
    parser = argparse.ArgumentParser(
        description="Extract a presentation narrative arc from a manuscript Markdown file.",
        epilog="Example: python scripts/narrative_extractor.py manuscript.md -o presentation_plan.md",
    )
    parser.add_argument("manuscript", help="Input manuscript Markdown file")
    parser.add_argument("-o", "--output", help="Output Markdown file (default: stdout)")
    parser.add_argument(
        "--keywords",
        help="Optional keywords/topic for OpenAlex related-work enrichment",
    )
    parser.add_argument(
        "--format",
        choices=["markdown", "json"],
        default="markdown",
        help="Output format (default: markdown)",
    )
    args = parser.parse_args()

    text = read_file(Path(args.manuscript))
    sections = parse_sections(text)

    findings = extract_key_findings(sections.get("results", ""))
    takeaways = extract_takeaways(sections.get("conclusion", sections.get("discussion", "")))

    related_work = []
    if args.keywords:
        related_work = fetch_openalex_context(args.keywords)

    plan = build_presentation_plan(sections, findings, takeaways, related_work)

    if args.format == "json":
        output = json.dumps(plan, indent=2, ensure_ascii=False)
    else:
        output = render_markdown(plan, args.manuscript)

    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(output)
            print(f"Wrote presentation plan to {args.output}", file=sys.stderr)
        except Exception as e:
            print(f"Error writing output: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(output)


if __name__ == "__main__":
    main()
