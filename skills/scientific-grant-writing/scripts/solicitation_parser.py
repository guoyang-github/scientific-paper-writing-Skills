#!/usr/bin/env python3
"""
Funding Solicitation Parser

Parse a funding solicitation / program announcement (plain text, Markdown, or URL)
and extract structured metadata: agency, program, deadline, page limits, budget
limits, key research directions, eligibility, contacts, and submission URL.

Outputs JSON for downstream tools or a Markdown summary with YAML frontmatter.
"""

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import urlparse


# Optional dependency: requests for URL fetching.
try:
    import requests
except ImportError:  # pragma: no cover
    requests = None  # type: ignore


class SolicitationParser:
    """Parse free-text funding solicitations into structured metadata."""

    # Known agency keywords mapped to normalized IDs.
    AGENCY_PATTERNS = {
        "nsf": [
            "national science foundation",
            "nsf",
            "program solicitation",
            "dear colleague letter",
        ],
        "nih": [
            "national institutes of health",
            "nih",
            "funding opportunity announcement",
            "foa",
            "pa-",
            "rfa-",
        ],
        "doe": [
            "department of energy",
            "doe",
            "office of science",
            "arpa-e",
        ],
        "darpa": [
            "defense advanced research projects agency",
            "darpa",
            "broad agency announcement",
            "baa",
        ],
        "nsfc": [
            "national natural science foundation of china",
            "国家自然科学基金",
            "nsfc",
            "项目指南",
            "申报指南",
        ],
        "nkrd": [
            "national key research and development program",
            "国家重点研发计划",
            "nkrd",
            "重点专项",
        ],
    }

    def __init__(self, text: str, source: str = "text"):
        self.text = text
        self.source = source
        self.lines = [line.strip() for line in text.splitlines()]
        self.metadata: Dict = {
            "source": source,
            "agency": None,
            "program": None,
            "announcement_number": None,
            "deadline": None,
            "page_limits": {},
            "budget_limits": {},
            "key_directions": [],
            "eligibility": [],
            "contacts": [],
            "submission_url": None,
            "important_dates": [],
        }

    def parse(self) -> Dict:
        """Run all extraction heuristics and return metadata."""
        self._detect_agency()
        self._extract_program()
        self._extract_announcement_number()
        self._extract_deadlines()
        self._extract_page_limits()
        self._extract_budget_limits()
        self._extract_key_directions()
        self._extract_eligibility()
        self._extract_contacts()
        self._extract_submission_url()
        return self.metadata

    def _detect_agency(self) -> None:
        text_lower = self.text.lower()
        scores: Dict[str, int] = {agency: 0 for agency in self.AGENCY_PATTERNS}
        for agency, patterns in self.AGENCY_PATTERNS.items():
            for pat in patterns:
                scores[agency] += text_lower.count(pat)
        if scores:
            best = max(scores, key=scores.get)
            if scores[best] > 0:
                self.metadata["agency"] = best

    def _extract_program(self) -> None:
        # Common patterns like "Program: XYZ" or "Funding Opportunity Title: XYZ"
        patterns = [
            r"(?:Funding Opportunity Title|Program Title|Announcement Title|项目类型)[\s:：]+(.{3,120})",
            r"(?:Program\(s\)|Program)[\s:：]+(.{3,120})",
            r"(?:Solicitation|Program Announcement)\s+(?:Title)?[\s:：]+(.{3,120})",
        ]
        for pattern in patterns:
            match = re.search(pattern, self.text, re.IGNORECASE)
            if match:
                self.metadata["program"] = match.group(1).strip()
                return

    def _extract_announcement_number(self) -> None:
        patterns = [
            r"\b(NSF\s*\d{2,4}-\d{3,4})\b",
            r"\b(PA-\d{2}-\d{3}|RFA-[A-Z]{2,4}-\d{2}-\d{3})\b",
            r"\b(DEAR\s+COLL\s+LET\s+\d{2,4}-\d{2,4})\b",
            r"公告编号[：:]\s*([A-Za-z0-9\-]+)",
            r"指南编号[：:]\s*([A-Za-z0-9\-]+)",
        ]
        for pattern in patterns:
            match = re.search(pattern, self.text, re.IGNORECASE)
            if match:
                self.metadata["announcement_number"] = match.group(1).strip()
                return

    def _extract_deadlines(self) -> None:
        # Extract explicit due dates.
        date_patterns = [
            r"(?:Due Date|Deadline|Submission Date|Letter of Intent|LOI|提交截止日期)[\s:：]*([A-Za-z]+\s+\d{1,2},?\s+\d{4}|\d{4}[/-]\d{1,2}[/-]\d{1,2}|\d{1,2}[/-]\d{1,2}[/-]\d{4})",
            r"(\d{4}[/-]\d{1,2}[/-]\d{1,2})\s*(?:due|deadline|截止|到期)",
        ]
        dates: List[str] = []
        for pattern in date_patterns:
            for match in re.finditer(pattern, self.text, re.IGNORECASE):
                dates.append(match.group(1).strip())

        if dates:
            # Prefer the earliest future-looking date as the deadline.
            parsed_dates = []
            for d in dates:
                for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%m/%d/%Y", "%B %d, %Y", "%b %d, %Y"):
                    try:
                        parsed_dates.append((datetime.strptime(d, fmt), d))
                        break
                    except ValueError:
                        continue
            if parsed_dates:
                parsed_dates.sort(key=lambda x: x[0])
                self.metadata["deadline"] = parsed_dates[0][1]
                self.metadata["important_dates"] = [
                    {"date": d, "description": "deadline or milestone"}
                    for _, d in parsed_dates
                ]

    def _extract_page_limits(self) -> None:
        text_lower = self.text.lower()
        page_section_map = [
            (r"project description\s*:?\s*(?:up to|limit|maximum|max|no more than)?\s*(\d+)\s*pages?", "project_description"),
            (r"research strategy\s*:?\s*(?:up to|limit|maximum|max|no more than)?\s*(\d+)\s*pages?", "research_strategy"),
            (r"specific aims\s*:?\s*(?:up to|limit|maximum|max|no more than)?\s*(\d+)\s*pages?", "specific_aims"),
            (r"project summary\s*:?\s*(?:up to|limit|maximum|max|no more than)?\s*(\d+)\s*pages?", "project_summary"),
            (r"technical narrative\s*:?\s*(?:up to|limit|maximum|max|no more than)?\s*(\d+)\s*pages?", "technical_narrative"),
            (r"(?:\d+)\s*page\s+(?:limit|maximum)\s+(?:for\s+)?([a-z\s]+)", None),
        ]
        for pattern, key in page_section_map:
            for match in re.finditer(pattern, text_lower):
                pages = int(match.group(1))
                section_key = key
                if section_key is None:
                    # Use the captured section name if available.
                    section_key = match.group(2).strip().replace(" ", "_") if len(match.groups()) > 1 else "section"
                self.metadata["page_limits"][section_key] = pages

    def _extract_budget_limits(self) -> None:
        # Require either a dollar sign or an explicit unit to avoid matching page counts.
        patterns = [
            r"(?:award|budget|funding)\s+(?:ceiling|limit|upper limit)\s*:?\s*\$\s*([\d,]+(?:\.\d{1,2})?)\s*(million|billion|k|thousand)?",
            r"(?:up to|not exceed|maximum)\s+\$\s*([\d,]+(?:\.\d{1,2})?)\s*(million|billion|k|thousand)?",
            r"(?:up to|not exceed|maximum)\s+\$?\s*([\d,]+(?:\.\d{1,2})?)\s+(million|billion|k|thousand)",
            r"(?:anticipated|total)\s+funding\s*:?\s*\$\s*([\d,]+(?:\.\d{1,2})?)\s*(million|billion|k|thousand)?",
            r"资助强度[：:]\s*约?\s*(\d+(?:\.\d+)?)\s*[万亿]?元",
        ]
        for pattern in patterns:
            match = re.search(pattern, self.text, re.IGNORECASE)
            if match:
                amount_str = match.group(1).replace(",", "")
                try:
                    amount = float(amount_str)
                except ValueError:
                    continue
                unit = match.group(2).lower() if len(match.groups()) > 1 and match.group(2) else ""
                if unit.startswith("million"):
                    amount *= 1_000_000
                elif unit.startswith("billion"):
                    amount *= 1_000_000_000
                elif unit in ("k", "thousand"):
                    amount *= 1_000
                self.metadata["budget_limits"]["total_usd"] = amount
                return

    def _extract_key_directions(self) -> None:
        # Look for numbered/bulleted research areas or "Areas of Interest".
        patterns = [
            r"(?:Research [Tt]opics?|Areas? of [Ii]nterest|Research [Dd]irections?|Key [Aa]reas|重点方向|研究方向|研究内容)\s*[：:\n]\s*((?:\s*(?:\d+\.\s*|[-*•]\s*)[^\n]+\n?){2,20})",
            r"(?:Solicitation [Tt]opics?|Program [Tt]opics?)\s*[：:\n]\s*((?:\s*(?:\d+\.\s*|[-*•]\s*)[^\n]+\n?){2,20})",
        ]
        for pattern in patterns:
            match = re.search(pattern, self.text, re.IGNORECASE | re.DOTALL)
            if match:
                block = match.group(1)
                items = re.findall(r"(?:\d+\.\s*|[-*•]\s*)([^\n]+)", block)
                self.metadata["key_directions"] = [i.strip() for i in items if i.strip()]
                return

    def _extract_eligibility(self) -> None:
        patterns = [
            r"(?:Eligibility|Who [Mm]ay [Aa]pply|申请人条件|申报条件|申请资格)[\s:：\n]+(.{20,800}?)(?=\n\n|\n[A-Z]|\Z)",
        ]
        for pattern in patterns:
            match = re.search(pattern, self.text, re.IGNORECASE | re.DOTALL)
            if match:
                text = match.group(1).strip()
                # Split into sentences or clauses.
                items = [s.strip() for s in re.split(r"[。；;\n]", text) if len(s.strip()) > 5]
                self.metadata["eligibility"] = items[:8]
                return

    def _extract_contacts(self) -> None:
        email_pattern = r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
        emails = list(dict.fromkeys(re.findall(email_pattern, self.text)))
        self.metadata["contacts"] = [{"email": e, "role": "program contact"} for e in emails[:5]]

    def _extract_submission_url(self) -> None:
        url_patterns = [
            r"(https?://(?:www\.)?(?:research\.gov|grants\.gov|application\.science\.cn|isisn\.nsfc\.cn|service\.most\.gov\.cn|[^\s<>]+))",
        ]
        for pattern in url_patterns:
            match = re.search(pattern, self.text, re.IGNORECASE)
            if match:
                url = match.group(1).strip(".,;:\")'")
                if url.startswith("http"):
                    self.metadata["submission_url"] = url
                    return

    def to_markdown(self) -> str:
        """Render parsed metadata as Markdown with YAML frontmatter."""
        m = self.metadata
        today = datetime.now().strftime("%Y-%m-%d")
        title = m.get("program") or "Funding Solicitation Summary"
        agency = m.get("agency") or "unknown"

        md = f"""---
title: "{title}"
research_question: ""
target_journal: ""
stage: grant
agent_skills_used:
  - "scientific-grant-writing"
generated_by: "scientific-grant-writing"
date: "{today}"
version: "1.0"
status: draft
funding_agency: "{agency}"
announcement_number: "{m.get('announcement_number') or ''}"
deadline: "{m.get('deadline') or ''}"
---

# Funding Solicitation Summary

**Source**: {self.source}

**Agency**: {agency.upper() if agency else 'Not detected'}

**Program / Title**: {m.get('program') or 'Not detected'}

**Announcement Number**: {m.get('announcement_number') or 'Not detected'}

**Deadline**: {m.get('deadline') or 'Not detected'}

**Submission URL**: {m.get('submission_url') or 'Not detected'}

## Page Limits

"""
        if m.get("page_limits"):
            for section, pages in m["page_limits"].items():
                md += f"- **{section.replace('_', ' ').title()}**: {pages} page{'s' if pages != 1 else ''}\n"
        else:
            md += "_No page limits detected._\n"

        md += "\n## Budget Limits\n\n"
        if m.get("budget_limits"):
            for key, value in m["budget_limits"].items():
                if key == "total_usd" and isinstance(value, (int, float)):
                    md += f"- **Total Award Ceiling**: ${value:,.0f}\n"
                else:
                    md += f"- **{key}**: {value}\n"
        else:
            md += "_No budget limits detected._\n"

        md += "\n## Key Research Directions\n\n"
        if m.get("key_directions"):
            for item in m["key_directions"]:
                md += f"- {item}\n"
        else:
            md += "_No key directions extracted; review source text manually._\n"

        md += "\n## Eligibility\n\n"
        if m.get("eligibility"):
            for item in m["eligibility"]:
                md += f"- {item}\n"
        else:
            md += "_No eligibility constraints extracted._\n"

        md += "\n## Contacts\n\n"
        if m.get("contacts"):
            for contact in m["contacts"]:
                md += f"- {contact.get('role', 'Contact')}: {contact.get('email', '')}\n"
        else:
            md += "_No contact emails detected._\n"

        md += "\n## Important Dates\n\n"
        if m.get("important_dates"):
            for d in m["important_dates"]:
                md += f"- **{d.get('date', '')}**: {d.get('description', '')}\n"
        else:
            md += "_No important dates extracted._\n"

        md += "\n## Raw Source Snippet\n\n"
        snippet = self.text[:800].replace("\n", " ")
        md += f"> {snippet}{'...' if len(self.text) > 800 else ''}\n"

        return md


def fetch_url(url: str, timeout: int = 20) -> str:
    """Fetch URL content; gracefully degrade if requests is unavailable."""
    if requests is None:
        raise RuntimeError("The 'requests' package is required to fetch URLs.")
    try:
        resp = requests.get(url, timeout=timeout, headers={
            "User-Agent": "Mozilla/5.0 (compatible; GrantSolicitationParser/1.0)"
        })
        resp.raise_for_status()
        return resp.text
    except requests.RequestException as exc:
        raise RuntimeError(f"Failed to fetch {url}: {exc}") from exc


def main():
    parser = argparse.ArgumentParser(
        description="Parse a funding solicitation into structured metadata"
    )
    parser.add_argument(
        "input",
        nargs="?",
        help="Path to solicitation file (.md/.txt) or URL; omit to read from stdin",
    )
    parser.add_argument(
        "--format",
        choices=["json", "markdown", "md"],
        default="markdown",
        help="Output format (default: markdown)",
    )
    parser.add_argument(
        "--output",
        "-o",
        help="Output file (default: stdout)",
    )
    parser.add_argument(
        "--source",
        default="text",
        help="Human-readable source label for the solicitation",
    )
    args = parser.parse_args()

    # Load input text.
    if args.input:
        parsed_url = urlparse(args.input)
        if parsed_url.scheme and parsed_url.netloc:
            try:
                text = fetch_url(args.input)
            except RuntimeError as exc:
                print(f"Error: {exc}", file=sys.stderr)
                sys.exit(1)
            source_label = args.source or args.input
        else:
            path = Path(args.input)
            if not path.exists():
                print(f"Error: File not found: {args.input}", file=sys.stderr)
                sys.exit(1)
            try:
                text = path.read_text(encoding="utf-8")
            except OSError as exc:
                print(f"Error reading file: {exc}", file=sys.stderr)
                sys.exit(1)
            source_label = args.source or str(path)
    else:
        text = sys.stdin.read()
        source_label = args.source or "stdin"

    if not text.strip():
        print("Error: Empty solicitation text.", file=sys.stderr)
        sys.exit(1)

    parser_obj = SolicitationParser(text, source=source_label)
    metadata = parser_obj.parse()

    if args.format in ("markdown", "md"):
        output = parser_obj.to_markdown()
    else:
        output = json.dumps(metadata, indent=2, ensure_ascii=False)

    if args.output:
        try:
            Path(args.output).write_text(output, encoding="utf-8")
            print(f"Saved solicitation summary to {args.output}")
        except OSError as exc:
            print(f"Error writing output: {exc}", file=sys.stderr)
            sys.exit(1)
    else:
        print(output)


if __name__ == "__main__":
    main()
