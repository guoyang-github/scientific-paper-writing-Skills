#!/usr/bin/env python3
"""
Generate a 2-minute video abstract script from a manuscript or plain summary.

The script parses a manuscript Markdown file (title, abstract, results,
conclusion) and produces a timed voice-over script with scene descriptions,
suggested visuals, and on-screen text. Output follows the artifact frontmatter
schema so it can be consumed by the scientific-orchestrator skill.

Optionally verifies any DOIs mentioned in the manuscript against CrossRef and
reports broken or unresolvable references. If CrossRef is unavailable, the
script continues with the manuscript content unchanged.
"""

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import requests


WORDS_PER_MINUTE = 140
DEFAULT_DURATION_MINUTES = 2.0


def read_input(path: Optional[str]) -> str:
    """Read text from a file or stdin."""
    if not path:
        return sys.stdin.read()
    try:
        with open(Path(path), "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        print(f"Error: file not found: {path}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error reading {path}: {e}", file=sys.stderr)
        sys.exit(1)


def parse_sections(text: str) -> Dict[str, str]:
    """Extract title, abstract, results, and conclusion from manuscript."""
    sections: Dict[str, str] = {}

    title_match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
    sections["title"] = title_match.group(1).strip() if title_match else "Untitled"

    for name, pattern_name in [
        ("abstract", r"(?i)^#{1,2}\s*abstract\s*$\s*(.*?)(?=^#{1,2}\s|\Z)"),
        ("methods", r"(?i)^#{1,2}\s*(?:methods|materials and methods|methodology)\s*$\s*(.*?)(?=^#{1,2}\s|\Z)"),
        ("results", r"(?i)^#{1,2}\s*results?\s*$\s*(.*?)(?=^#{1,2}\s|\Z)"),
        ("conclusion", r"(?i)^#{1,2}\s*(?:conclusion|concluding remarks)\s*$\s*(.*?)(?=^#{1,2}\s|\Z)"),
        ("discussion", r"(?i)^#{1,2}\s*discussion\s*$\s*(.*?)(?=^#{1,2}\s|\Z)"),
    ]:
        match = re.search(pattern_name, text, re.MULTILINE | re.DOTALL)
        if match:
            sections[name] = re.sub(r"\s+", " ", match.group(1).strip())

    return sections


def extract_dois(text: str) -> List[str]:
    """Extract DOI strings from text."""
    return list(
        dict.fromkeys(
            re.findall(r"10\.\d{4,9}/[-._;()/:A-Z0-9a-z]+", text, flags=re.IGNORECASE)
        )
    )


def verify_doi(doi: str) -> Dict[str, str]:
    """Best-effort CrossRef verification of a single DOI."""
    try:
        url = f"https://api.crossref.org/works/{doi}"
        response = requests.get(url, timeout=15, headers={"User-Agent": "scientific-communication/1.0"})
        response.raise_for_status()
        data = response.json()
        item = data.get("message", {})
        return {
            "doi": doi,
            "status": "resolved",
            "title": item.get("title", [""])[0],
            "published": item.get("published-print", item.get("published-online", {})).get("date-parts", [[""]])[0][0],
        }
    except Exception as e:
        return {"doi": doi, "status": "unresolved", "error": str(e)}


def summarize_to_words(text: str, max_words: int) -> str:
    """Truncate text to max_words by sentence boundary."""
    sentences = re.split(r"(?<=[.!?])\s+", text)
    result: List[str] = []
    word_count = 0
    for sentence in sentences:
        words = sentence.split()
        if word_count + len(words) > max_words and result:
            break
        result.append(sentence)
        word_count += len(words)
    return " ".join(result)


def build_script(sections: Dict[str, str], duration_minutes: float) -> Dict:
    """Build a timed video abstract script."""
    total_words = int(duration_minutes * WORDS_PER_MINUTE)

    title = sections.get("title", "Untitled")
    abstract = sections.get("abstract", "")
    results = sections.get("results", "")
    conclusion = sections.get("conclusion", sections.get("discussion", ""))

    # Allocate word budget across scenes
    intro_words = int(total_words * 0.25)
    methods_words = int(total_words * 0.15)
    results_words = int(total_words * 0.35)
    conclusion_words = int(total_words * 0.25)

    scenes = [
        {
            "scene_number": 1,
            "time_start": "00:00",
            "time_end": f"{int(intro_words / WORDS_PER_MINUTE * 60):02d}s",
            "role": "hook",
            "title": "Opening",
            "voiceover": summarize_to_words(
                abstract or f"This video introduces {title}.", intro_words
            ),
            "visual": "Title card with clean background and paper title.",
            "on_screen_text": title[:120],
        },
        {
            "scene_number": 2,
            "time_start": f"{int(intro_words / WORDS_PER_MINUTE * 60):02d}s",
            "time_end": f"{int((intro_words + methods_words) / WORDS_PER_MINUTE * 60):02d}s",
            "role": "approach",
            "title": "What We Did",
            "voiceover": summarize_to_words(
                sections.get("methods", "We designed a study to answer this question."),
                methods_words,
            )
            if sections.get("methods")
            else "We designed a study to answer this question.",
            "visual": "Simple diagram or workflow icon summarizing the approach.",
            "on_screen_text": "Methods at a glance",
        },
        {
            "scene_number": 3,
            "time_start": f"{int((intro_words + methods_words) / WORDS_PER_MINUTE * 60):02d}s",
            "time_end": f"{int((intro_words + methods_words + results_words) / WORDS_PER_MINUTE * 60):02d}s",
            "role": "results",
            "title": "Main Finding",
            "voiceover": summarize_to_words(
                results or "Our analysis revealed key patterns.", results_words
            ),
            "visual": "One key figure or chart from the paper.",
            "on_screen_text": "Key result",
        },
        {
            "scene_number": 4,
            "time_start": f"{int((intro_words + methods_words + results_words) / WORDS_PER_MINUTE * 60):02d}s",
            "time_end": f"{int(duration_minutes * 60):02d}s",
            "role": "impact",
            "title": "Why It Matters",
            "voiceover": summarize_to_words(
                conclusion or "These findings have important implications.", conclusion_words
            ),
            "visual": "Forward-looking image: application, community, or next step.",
            "on_screen_text": "Take-home message",
        },
    ]

    return {
        "title": title,
        "target_duration_minutes": duration_minutes,
        "target_word_count": total_words,
        "actual_word_count": sum(len(s["voiceover"].split()) for s in scenes),
        "scenes": scenes,
    }


def render_markdown(script: Dict, source_file: str, doi_report: List[Dict]) -> str:
    """Render the video abstract script as Markdown with frontmatter."""
    frontmatter = {
        "title": f"Video Abstract: {script['title']}",
        "research_question": script["title"],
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

    md += f"# Video Abstract Script: {script['title']}\n\n"
    md += f"**Source**: `{source_file}`\n\n"
    md += f"**Target duration**: {script['target_duration_minutes']} minutes\n\n"
    md += f"**Target word count**: {script['target_word_count']}\n\n"
    md += f"**Actual word count**: {script['actual_word_count']}\n\n"

    for scene in script["scenes"]:
        md += f"## Scene {scene['scene_number']}: {scene['title']} ({scene['time_start']}–{scene['time_end']})\n\n"
        md += f"**Role**: {scene['role']}\n\n"
        md += f"**Visual**: {scene['visual']}\n\n"
        md += f"**On-screen text**: {scene['on_screen_text']}\n\n"
        md += f"**Voiceover**:\n\n{scene['voiceover']}\n\n"

    if doi_report:
        md += "## DOI Verification (CrossRef)\n\n"
        for item in doi_report:
            status = "✓" if item["status"] == "resolved" else "✗"
            md += f"- {status} `{item['doi']}` — {item['status']}"
            if item.get("title"):
                md += f" — {item['title']}"
            md += "\n"
        md += "\n"

    md += "## Production Notes\n\n"
    md += "- Record voiceover at a natural pace; do not rush.\n"
    md += "- Use one visual per scene to keep the video clean.\n"
    md += "- Add captions for accessibility.\n"

    return md


def main():
    parser = argparse.ArgumentParser(
        description="Generate a 2-minute video abstract script from a manuscript or summary.",
        epilog="Example: python scripts/video_abstract_script.py manuscript.md -o video_abstract_script.md",
    )
    parser.add_argument("input", nargs="?", help="Input Markdown file (default: stdin)")
    parser.add_argument("-o", "--output", help="Output Markdown file (default: stdout)")
    parser.add_argument(
        "--duration",
        type=float,
        default=DEFAULT_DURATION_MINUTES,
        help="Target duration in minutes (default: 2.0)",
    )
    parser.add_argument(
        "--verify-dois",
        action="store_true",
        help="Verify extracted DOIs against CrossRef (best effort)",
    )
    parser.add_argument(
        "--format",
        choices=["markdown", "json"],
        default="markdown",
        help="Output format (default: markdown)",
    )
    args = parser.parse_args()

    text = read_input(args.input)
    sections = parse_sections(text)

    script = build_script(sections, args.duration)

    doi_report: List[Dict] = []
    if args.verify_dois:
        dois = extract_dois(text)
        for doi in dois[:20]:  # limit to avoid hammering the API
            doi_report.append(verify_doi(doi))

    source_file = args.input or "stdin"

    if args.format == "json":
        output = json.dumps(
            {"script": script, "doi_report": doi_report},
            indent=2,
            ensure_ascii=False,
        )
    else:
        output = render_markdown(script, source_file, doi_report)

    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(output)
            print(f"Wrote video abstract script to {args.output}", file=sys.stderr)
        except Exception as e:
            print(f"Error writing output: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(output)


if __name__ == "__main__":
    main()
