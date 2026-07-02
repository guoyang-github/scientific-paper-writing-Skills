#!/usr/bin/env python3
"""
AI Disclosure Statement Generator

Generates publisher- and funder-specific AI usage disclosure statements for
manuscripts, grant proposals, and reports. When a venue is not in the local
policy index, the script degrades to a generic, conservatively worded template
that can be manually reviewed.
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
DEFAULT_POLICY_FILE = SKILL_DIR / "references" / "ai_policy_index.json"


def load_policy_index(path: Path) -> Dict:
    """Load publisher/funder AI policy index from JSON."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        print(f"Warning: could not load policy index ({e}); using embedded fallback.",
              file=sys.stderr)
        return {
            "publishers": {
                "generic_open_access": {
                    "display_name": "Generic publisher",
                    "requires_disclosure": True,
                    "allowed_in_writing": "limited",
                    "allowed_in_figures": False,
                    "notes": "Most publishers require disclosure of generative AI use and prohibit listing AI as an author.",
                    "template": "During the preparation of this manuscript, the author(s) used {tools} for {usages}. The author(s) reviewed and edited all AI-assisted output and assume full responsibility for the final content."
                }
            },
            "funders": {},
            "defaults": {"publisher": "generic_open_access", "funder": None}
        }


def match_key(name: str, index: Dict) -> Optional[str]:
    """Fuzzy-match a venue/funder name against the policy index keys."""
    if not name:
        return None
    normalized = name.lower().strip()
    # Exact key match.
    if normalized in index:
        return normalized
    # Substring match.
    for key, data in index.items():
        display = data.get("display_name", "").lower()
        if normalized in key or key in normalized or normalized in display:
            return key
    return None


def oxford_join(items: List[str]) -> str:
    """Join a list with Oxford comma formatting."""
    items = [i.strip() for i in items if i.strip()]
    if len(items) == 0:
        return "generative AI tools"
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} and {items[1]}"
    return ", ".join(items[:-1]) + ", and " + items[-1]


def render_markdown(
    venue_name: str,
    funder_name: Optional[str],
    tools: List[str],
    usages: List[str],
    publisher: Dict,
    funder: Optional[Dict],
    generated_by: str = "scientific-publishing-ethics"
) -> str:
    """Render a disclosure statement as a Markdown document with frontmatter."""
    today = datetime.now().strftime("%Y-%m-%d")
    tools_str = oxford_join(tools)
    usages_str = oxford_join(usages)

    statement = publisher.get("template", "").format(tools=tools_str, usages=usages_str)
    if not statement.strip():
        statement = (
            f"During the preparation of this work, the author(s) used {tools_str} "
            f"for {usages_str}. The author(s) reviewed and edited all generated "
            "content and take full responsibility for the final publication."
        )

    funder_statement = ""
    if funder:
        fstmt = funder.get("template", "").format(tools=tools_str, usages=usages_str)
        if fstmt.strip():
            funder_statement = f"\n\n## Funder-Specific Disclosure\n\n{fstmt}"

    md = f"""---
title: "AI Usage Disclosure Statement"
stage: ethics
generated_by: "{generated_by}"
date: "{today}"
version: "1.0"
status: draft
venue: "{venue_name}"
funder: "{funder_name or ''}"
ai_tools: {json.dumps(tools, ensure_ascii=False)}
---

# AI Usage Disclosure Statement

## Publisher-Specific Guidance

**Venue**: {publisher.get('display_name', venue_name)}
**Requires disclosure**: {publisher.get('requires_disclosure', True)}
**AI in writing/editing**: {publisher.get('allowed_in_writing', 'check policy')}
**AI-generated figures**: {publisher.get('allowed_in_figures', 'check policy')}
**Policy URL**: {publisher.get('policy_url') or 'Not available'}

**Publisher notes**: {publisher.get('notes', 'No additional notes.')}

## Suggested Disclosure Text

{statement}
{funder_statement}

## Usage Details

| AI tool | Purpose |
|---------|---------|
"""
    for tool, usage in zip(tools, usages):
        md += f"| {tool} | {usage} |\n"

    md += """
## Compliance Checklist

- [ ] AI tools are not listed as authors or co-authors.
- [ ] All AI-generated text has been reviewed and edited by the author(s).
- [ ] AI-generated images/figures comply with the venue's image policy.
- [ ] The disclosure is placed in the Methods, Acknowledgements, or designated section as required by the venue.
- [ ] Funder-specific disclosure rules (if any) have been followed.
- [ ] The final statement has been checked against the latest publisher/funder guidance before submission.
"""
    return md


def render_json(
    venue_name: str,
    funder_name: Optional[str],
    tools: List[str],
    usages: List[str],
    publisher: Dict,
    funder: Optional[Dict]
) -> str:
    """Render structured JSON output."""
    tools_str = oxford_join(tools)
    usages_str = oxford_join(usages)
    statement = publisher.get("template", "").format(tools=tools_str, usages=usages_str)
    if not statement.strip():
        statement = (
            f"During the preparation of this work, the author(s) used {tools_str} "
            f"for {usages_str}. The author(s) reviewed and edited all generated "
            "content and take full responsibility for the final publication."
        )

    data = {
        "venue": venue_name,
        "funder": funder_name,
        "matched_publisher": publisher.get("display_name", venue_name),
        "matched_funder": funder.get("display_name", funder_name) if funder else None,
        "requires_disclosure": publisher.get("requires_disclosure", True),
        "disclosure_text": statement,
        "policy_url": publisher.get("policy_url", ""),
        "ai_tools": tools,
        "usages": usages,
        "compliance_notes": {
            "allowed_in_writing": publisher.get("allowed_in_writing", "check policy"),
            "allowed_in_figures": publisher.get("allowed_in_figures", "check policy"),
            "additional_notes": publisher.get("notes", "")
        },
        "date": datetime.now().strftime("%Y-%m-%d")
    }
    return json.dumps(data, indent=2, ensure_ascii=False)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate AI usage disclosure statements for journals and funders.",
        epilog=(
            "Example: python ai_disclosure.py --venue 'Nature Medicine' "
            "--tools ChatGPT Claude --usages 'language editing' 'idea brainstorming' "
            "--output ai_disclosure_statement.md"
        )
    )
    parser.add_argument("--venue", required=True,
                        help="Target journal, publisher, or venue name")
    parser.add_argument("--funder", default=None,
                        help="Target funding agency (optional)")
    parser.add_argument("--tools", nargs="+", required=True,
                        help="List of AI tools used (e.g., ChatGPT Claude DeepL)")
    parser.add_argument("--usages", nargs="+", required=True,
                        help="List of purposes for which AI was used (parallel to --tools)")
    parser.add_argument("--policy-file", type=Path, default=DEFAULT_POLICY_FILE,
                        help="Path to ai_policy_index.json")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown",
                        help="Output format (default: markdown)")
    parser.add_argument("--output", type=Path, default=None,
                        help="Output file (default: stdout)")
    args = parser.parse_args()

    if len(args.tools) != len(args.usages):
        print(
            "Error: --tools and --usages must have the same number of items "
            "(one purpose per tool).",
            file=sys.stderr
        )
        sys.exit(1)

    policy_index = load_policy_index(args.policy_file)

    publisher_key = match_key(args.venue, policy_index.get("publishers", {}))
    if publisher_key:
        publisher = policy_index["publishers"][publisher_key]
    else:
        print(
            f"Warning: venue '{args.venue}' not found in policy index; "
            "using conservative generic template.",
            file=sys.stderr
        )
        publisher = policy_index.get("publishers", {}).get(
            "generic_open_access",
            {
                "display_name": args.venue,
                "requires_disclosure": True,
                "allowed_in_writing": "check policy",
                "allowed_in_figures": "check policy",
                "policy_url": "",
                "notes": "No venue-specific policy on file; verify against the journal's author guidelines.",
                "template": (
                    "During the preparation of this work, the author(s) used {tools} "
                    "for {usages}. The author(s) reviewed and edited all generated "
                    "content and assume full responsibility for the final publication."
                )
            }
        )

    funder = None
    if args.funder:
        funder_key = match_key(args.funder, policy_index.get("funders", {}))
        if funder_key:
            funder = policy_index["funders"][funder_key]
        else:
            print(
                f"Warning: funder '{args.funder}' not found in policy index; "
                "omitting funder-specific statement.",
                file=sys.stderr
            )

    if args.format == "json":
        output = render_json(args.venue, args.funder, args.tools, args.usages,
                             publisher, funder)
    else:
        output = render_markdown(args.venue, args.funder, args.tools, args.usages,
                                 publisher, funder)

    if args.output:
        try:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(output)
            print(f"AI disclosure statement saved to: {args.output}")
        except OSError as e:
            print(f"Error writing output: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(output)


if __name__ == "__main__":
    main()
