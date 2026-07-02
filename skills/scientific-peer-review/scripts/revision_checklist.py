#!/usr/bin/env python3
"""
Revision Checklist Generator
Convert a structured peer-review JSON into an actionable revision checklist (Markdown).
"""

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from typing import Dict, List


def load_review(path: str) -> Dict:
    """Load structured review JSON."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError) as exc:
        print(f"Error loading review JSON: {exc}", file=sys.stderr)
        sys.exit(1)


def build_checklist(review: Dict) -> Dict:
    """
    Build a structured checklist object from a review.

    Args:
        review: Structured review dictionary.

    Returns:
        Checklist dictionary ready for Markdown rendering.
    """
    major = review.get("major_comments", [])
    minor = review.get("minor_comments", [])
    recommendation = review.get("recommendation", {})
    venue = review.get("venue", {})
    manuscript = review.get("manuscript", {})

    items = []
    for i, comment in enumerate(major, 1):
        items.append({
            "id": f"M{i:02d}",
            "priority": "major",
            "dimension": comment.get("dimension", ""),
            "location": comment.get("location", ""),
            "issue": comment.get("issue", ""),
            "suggestion": comment.get("suggestion", ""),
            "done": False,
        })

    for i, comment in enumerate(minor, 1):
        items.append({
            "id": f"m{i:02d}",
            "priority": "minor",
            "dimension": comment.get("dimension", ""),
            "location": comment.get("location", ""),
            "issue": comment.get("issue", ""),
            "suggestion": comment.get("suggestion", ""),
            "done": False,
        })

    return {
        "recommendation": recommendation.get("label", "TBD"),
        "venue": venue,
        "manuscript": manuscript,
        "items": items,
        "generated_at": review.get("generated_at", date.today().isoformat()),
    }


def render_markdown(checklist: Dict, title: str, research_question: str = "") -> str:
    """
    Render the checklist as Markdown with YAML frontmatter.

    Args:
        checklist: Checklist dictionary.
        title: Manuscript title for frontmatter.
        research_question: Optional research question.

    Returns:
        Markdown string.
    """
    venue = checklist.get("venue", {})
    manuscript = checklist.get("manuscript", {})

    frontmatter = {
        "title": title or "Revision Checklist",
        "research_question": research_question or "",
        "target_journal": venue.get("venue_name") or "",
        "stage": "review",
        "agent_skills_used": ["scientific-peer-review"],
        "generated_by": "scientific-peer-review",
        "date": checklist.get("generated_at", date.today().isoformat())[:10],
        "version": "1.0",
        "status": "draft",
    }

    fm_lines = ["---"]
    for key, value in frontmatter.items():
        if isinstance(value, list):
            fm_lines.append(f"{key}:")
            for item in value:
                fm_lines.append(f"  - \"{item}\"")
        else:
            fm_lines.append(f'{key}: "{value}"')
    fm_lines.append("---\n")

    md = "\n".join(fm_lines)
    md += f"# Revision Checklist: {title or 'Manuscript Review'}\n\n"
    md += f"**Recommendation**: {checklist['recommendation']}\n\n"
    md += f"**Venue**: {venue.get('venue_name') or 'Not specified'} "
    md += f"({venue.get('venue_type') or 'journal'})\n\n"
    md += f"**Source file**: {manuscript.get('source_file') or 'N/A'}\n\n"
    md += "## How to use this checklist\n\n"
    md += "1. Address each item in the order listed.\n"
    md += "2. Tick the box `[x]` when an item is completed.\n"
    md += "3. Map each response to the corresponding comment ID in `review_report.md`.\n\n"

    major_items = [it for it in checklist["items"] if it["priority"] == "major"]
    minor_items = [it for it in checklist["items"] if it["priority"] == "minor"]

    if major_items:
        md += "## Major Revisions\n\n"
        for item in major_items:
            md += render_item(item)

    if minor_items:
        md += "## Minor Revisions\n\n"
        for item in minor_items:
            md += render_item(item)

    md += "## Final Verification\n\n"
    md += "- [ ] All major comments have a corresponding revision in the manuscript.\n"
    md += "- [ ] Response letter references each comment ID (M01, m01, etc.).\n"
    md += "- [ ] Manuscript frontmatter and status have been updated.\n"
    md += "- [ ] Re-run `structured_review.py` to verify scores improved.\n\n"

    return md


def render_item(item: Dict) -> str:
    """Render a single checklist item."""
    checkbox = "[x]" if item.get("done") else "[ ]"
    md = f"- {checkbox} **{item['id']}** ({item['dimension']} / {item['location']})\n"
    md += f"  - **Issue**: {item['issue']}\n"
    md += f"  - **Action**: {item['suggestion']}\n\n"
    return md


def main():
    """Command-line interface."""
    parser = argparse.ArgumentParser(
        description="Generate a revision checklist Markdown file from a structured review JSON.",
        epilog="Example: python revision_checklist.py review.json --title 'My Paper' -o revision_checklist.md",
    )
    parser.add_argument(
        "review",
        help="Structured review JSON file produced by structured_review.py",
    )
    parser.add_argument(
        "--title",
        help="Manuscript title for frontmatter",
    )
    parser.add_argument(
        "--research-question",
        help="Research question for frontmatter",
    )
    parser.add_argument(
        "--output",
        "-o",
        default="revision_checklist.md",
        help="Output Markdown file (default: revision_checklist.md)",
    )
    parser.add_argument(
        "--json",
        help="Optional output JSON file for the checklist data",
    )
    args = parser.parse_args()

    review = load_review(args.review)
    checklist = build_checklist(review)

    title = args.title or review.get("manuscript", {}).get("source_file", "Manuscript")
    md = render_markdown(checklist, title, args.research_question)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(md)
    print(f"Revision checklist saved to: {args.output}")

    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(checklist, f, indent=2, ensure_ascii=False)
        print(f"Checklist JSON saved to: {args.json}")


if __name__ == "__main__":
    main()
