#!/usr/bin/env python3
"""
Reporting Guideline Selector

Recommends appropriate reporting guidelines (CONSORT, STROBE, PRISMA, etc.)
based on study type. Outputs a Markdown checklist document or JSON specification
that authors can complete and attach as supplementary material.
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
DEFAULT_GUIDELINE_FILE = SKILL_DIR / "references" / "reporting_guidelines.json"


def load_guidelines(path: Path) -> Dict:
    """Load reporting guideline index from JSON."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        print(f"Warning: could not load guideline index ({e}); using embedded fallback.",
              file=sys.stderr)
        return {
            "guidelines": {
                "STROBE": {
                    "full_name": "Strengthening the Reporting of Observational Studies in Epidemiology",
                    "url": "https://www.strobe-statement.org/",
                    "checklist_url": "https://www.strobe-statement.org/checklists/",
                    "study_types": ["observational study", "cohort", "case-control", "cross-sectional"]
                },
                "CONSORT": {
                    "full_name": "Consolidated Standards of Reporting Trials",
                    "url": "http://www.consort-statement.org/",
                    "checklist_url": "http://www.consort-statement.org/media/default/downloads/consort-2010-checklist.doc",
                    "study_types": ["randomized controlled trial", "rct", "clinical trial"]
                },
                "PRISMA": {
                    "full_name": "Preferred Reporting Items for Systematic Reviews and Meta-Analyses",
                    "url": "http://prisma-statement.org/",
                    "checklist_url": "http://prisma-statement.org/documents/PRISMA_2020_checklist.pdf",
                    "study_types": ["systematic review", "meta-analysis"]
                }
            },
            "default_guidelines": ["STROBE"],
            "cross_cutting": [
                "Declare all pre-registered endpoints and any deviations.",
                "Report sample size calculations and statistical assumptions.",
                "Share data and code availability statements."
            ]
        }


def normalize_study_type(study_type: str) -> str:
    """Normalize user-provided study type for matching."""
    return study_type.lower().strip().replace("_", " ")


def select_guidelines(study_type: str, guidelines: Dict) -> List[Dict]:
    """Select guidelines whose study_types overlap with the provided study type."""
    normalized = normalize_study_type(study_type)
    matches = []
    for key, data in guidelines.get("guidelines", {}).items():
        for candidate in data.get("study_types", []):
            if candidate in normalized or normalized in candidate:
                entry = {"id": key, **data}
                if entry not in matches:
                    matches.append(entry)
                break
    if not matches:
        defaults = guidelines.get("default_guidelines", [])
        for key in defaults:
            if key in guidelines.get("guidelines", {}):
                matches.append({"id": key, **guidelines["guidelines"][key]})
    return matches


def render_markdown(
    study_type: str,
    matches: List[Dict],
    cross_cutting: List[str],
    generated_by: str = "scientific-publishing-ethics"
) -> str:
    """Render a reporting guideline recommendation as Markdown with frontmatter."""
    today = datetime.now().strftime("%Y-%m-%d")
    md = f"""---
title: "Reporting Guideline Checklist"
stage: ethics
generated_by: "{generated_by}"
date: "{today}"
version: "1.0"
status: draft
study_type: "{study_type}"
recommended_guidelines: {json.dumps([m['id'] for m in matches], ensure_ascii=False)}
---

# Reporting Guideline Checklist

**Study type**: {study_type}
**Date**: {today}

## Recommended Guidelines

"""
    for match in matches:
        md += f"""### {match['id']}: {match['full_name']}

- **Official site**: {match.get('url') or 'N/A'}
- **Checklist**: {match.get('checklist_url') or 'N/A'}
- **Applicable study types**: {', '.join(match.get('study_types', []))}

"""
        for ext in match.get("extensions", []):
            md += f"- **Extension**: [{ext.get('name', 'Extension')}]({ext.get('url', '')})\n"
        md += "\n"

    md += """## Cross-Cutting Reporting Items

Regardless of the primary guideline, ensure the following are addressed:

"""
    for item in cross_cutting:
        md += f"- [ ] {item}\n"

    md += """
## Suggested Next Steps

1. Download the official checklist for each recommended guideline.
2. Complete the checklist while drafting the Methods and Results sections.
3. Include the completed checklist as supplementary material or in the submission system.
4. Cite the guideline statement in the manuscript (e.g., "We followed the STROBE guidelines").

## Notes

- Guideline recommendations are based on study-type keywords and may need expert review.
- Always verify the current version of the guideline before submission.
- Some journals mandate specific checklists at submission; consult the journal's instructions.
"""
    return md


def render_json(study_type: str, matches: List[Dict], cross_cutting: List[str]) -> str:
    """Render structured JSON output."""
    data = {
        "study_type": study_type,
        "date": datetime.now().strftime("%Y-%m-%d"),
        "recommended_guidelines": [
            {
                "id": m["id"],
                "full_name": m["full_name"],
                "url": m.get("url", ""),
                "checklist_url": m.get("checklist_url", ""),
                "study_types": m.get("study_types", []),
                "extensions": m.get("extensions", [])
            }
            for m in matches
        ],
        "cross_cutting_items": cross_cutting,
        "note": "Verify current guideline versions and journal-specific requirements before submission."
    }
    return json.dumps(data, indent=2, ensure_ascii=False)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Recommend reporting guidelines based on study type.",
        epilog=(
            "Example: python reporting_guideline_selector.py "
            "--study-type 'randomized controlled trial' "
            "--output reporting_guideline_checklist.md"
        )
    )
    parser.add_argument("--study-type", required=True,
                        help="Type of study (e.g., 'randomized controlled trial', 'cohort', 'systematic review')")
    parser.add_argument("--guideline-file", type=Path, default=DEFAULT_GUIDELINE_FILE,
                        help="Path to reporting_guidelines.json")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown",
                        help="Output format (default: markdown)")
    parser.add_argument("--output", type=Path, default=None,
                        help="Output file (default: stdout)")
    args = parser.parse_args()

    guidelines = load_guidelines(args.guideline_file)
    matches = select_guidelines(args.study_type, guidelines)
    cross_cutting = guidelines.get("cross_cutting", [])

    if args.format == "json":
        output = render_json(args.study_type, matches, cross_cutting)
    else:
        output = render_markdown(args.study_type, matches, cross_cutting)

    if args.output:
        try:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(output)
            print(f"Reporting guideline checklist saved to: {args.output}")
        except OSError as e:
            print(f"Error writing output: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(output)


if __name__ == "__main__":
    main()
