#!/usr/bin/env python3
"""
Citation Fabrication / Integrity Check

Cross-verifies in-text citations and reference-list entries against CrossRef
(and optionally OpenAlex/Semantic Scholar) metadata. Reports unresolved DOIs,
title/year mismatches, and references requiring manual review. If no network
access is available, the script degrades to a spec/template report.
"""

import argparse
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import requests


class CitationIntegrityChecker:
    """Verify citation integrity using free public APIs."""

    DOI_PATTERN = re.compile(r'10\.\d{4,}/[^\s\]\)"\'<>]+')
    REFERENCE_LINE_PATTERN = re.compile(r'^\s*(?:\[?\d+\]?[\.\)]?\s+)?(.+)$', re.MULTILINE)

    def __init__(self, polite_email: Optional[str] = None, delay: float = 0.5):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': (
                'CitationIntegrityChecker/1.0 '
                '(https://github.com/; mailto:example@example.com)'
            )
        })
        self.delay = delay
        self.polite_email = polite_email

    def extract_dois(self, text: str) -> List[str]:
        """Extract all DOI strings from text."""
        return list(set(self.DOI_PATTERN.findall(text)))

    def extract_context(self, text: str, doi: str, window: int = 60) -> str:
        """Extract a short text window around a DOI occurrence."""
        idx = text.find(doi)
        if idx == -1:
            return ""
        start = max(0, idx - window)
        end = min(len(text), idx + len(doi) + window)
        return "..." + text[start:end].replace("\n", " ") + "..."

    def _crossref_metadata(self, doi: str) -> Optional[Dict]:
        """Fetch metadata from CrossRef. Returns None on failure."""
        url = f"https://api.crossref.org/works/{doi}"
        try:
            response = self.session.get(url, timeout=15)
            if response.status_code == 200:
                message = response.json().get("message", {})
                return {
                    "title": self._first(message.get("title", [])),
                    "authors": self._format_authors(message.get("author", [])),
                    "year": self._extract_year(message),
                    "journal": self._first(message.get("container-title", [])),
                    "doi": doi,
                    "url": f"https://doi.org/{doi}",
                    "source": "CrossRef"
                }
            if response.status_code == 404:
                return None
        except requests.RequestException:
            pass
        return None

    def _openalex_metadata(self, doi: str) -> Optional[Dict]:
        """Fetch metadata from OpenAlex as a fallback."""
        url = "https://api.openalex.org/works/doi:" + doi
        params = {}
        if self.polite_email:
            params["mailto"] = self.polite_email
        try:
            response = self.session.get(url, params=params, timeout=15)
            if response.status_code == 200:
                data = response.json()
                return {
                    "title": data.get("display_name", ""),
                    "authors": self._format_openalex_authors(data.get("authorships", [])),
                    "year": str(data.get("publication_year", "")),
                    "journal": data.get("primary_location", {}).get("source", {}).get("display_name", ""),
                    "doi": doi,
                    "url": f"https://doi.org/{doi}",
                    "source": "OpenAlex"
                }
        except requests.RequestException:
            pass
        return None

    def _format_authors(self, authors: List[Dict]) -> str:
        """Format CrossRef author list."""
        if not authors:
            return ""
        formatted = []
        for author in authors[:3]:
            family = author.get("family", "")
            given = author.get("given", "")
            if family:
                formatted.append(f"{family}, {given[0]}." if given else family)
        if len(authors) > 3:
            formatted.append("et al.")
        return ", ".join(formatted)

    def _format_openalex_authors(self, authorships: List[Dict]) -> str:
        """Format OpenAlex author list."""
        if not authorships:
            return ""
        formatted = []
        for authorship in authorships[:3]:
            author = authorship.get("author", {})
            name = author.get("display_name", "")
            if name:
                formatted.append(name)
        if len(authorships) > 3:
            formatted.append("et al.")
        return ", ".join(formatted)

    def _extract_year(self, message: Dict) -> str:
        """Extract publication year from CrossRef message."""
        for key in ("published-print", "published-online", "created"):
            parts = message.get(key, {}).get("date-parts", [[]])
            if parts and parts[0]:
                return str(parts[0][0])
        return ""

    def _first(self, items: List[str]) -> str:
        return items[0] if items else ""

    def verify_doi(self, doi: str) -> Tuple[bool, Optional[Dict]]:
        """Verify a single DOI. Returns (resolved, metadata_or_error)."""
        metadata = self._crossref_metadata(doi)
        if metadata is None:
            metadata = self._openalex_metadata(doi)
        if metadata is not None:
            return True, metadata
        return False, None

    def _simple_similarity(self, a: str, b: str) -> float:
        """Return a very simple normalized overlap score between two strings."""
        if not a or not b:
            return 0.0
        a_set = set(a.lower().split())
        b_set = set(b.lower().split())
        if not a_set or not b_set:
            return 0.0
        intersection = a_set & b_set
        return len(intersection) / max(len(a_set), len(b_set))

    def check_file(self, filepath: Path) -> Dict:
        """Check all citations in a file and return a structured report."""
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                text = f.read()
        except OSError as e:
            return {"error": f"Could not read file: {e}"}

        dois = self.extract_dois(text)
        report = {
            "file": str(filepath),
            "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "total_dois": len(dois),
            "verified": [],
            "failed": [],
            "manual_review": [],
            "summary": {"verified": 0, "failed": 0, "manual_review": 0}
        }

        for doi in dois:
            context = self.extract_context(text, doi)
            is_valid, metadata = self.verify_doi(doi)
            if is_valid and metadata:
                # Heuristic title/year check against context.
                title_score = self._simple_similarity(metadata.get("title", ""), context)
                year_score = 0.0
                year = metadata.get("year", "")
                if year and re.search(r'\b' + re.escape(year) + r'\b', context):
                    year_score = 1.0
                entry = {
                    "doi": doi,
                    "metadata": metadata,
                    "context": context,
                    "title_similarity": round(title_score, 2),
                    "year_in_context": bool(year_score > 0.5)
                }
                report["verified"].append(entry)
                report["summary"]["verified"] += 1
            else:
                report["failed"].append({
                    "doi": doi,
                    "context": context,
                    "note": "DOI could not be resolved via CrossRef or OpenAlex."
                })
                report["summary"]["failed"] += 1
            time.sleep(self.delay)

        # Extract non-DOI reference lines for manual review.
        non_doi_refs = self._extract_non_doi_references(text, dois)
        for ref in non_doi_refs:
            report["manual_review"].append({
                "raw": ref,
                "note": "No DOI found; verify manually against the source."
            })
            report["summary"]["manual_review"] += 1

        return report

    def _extract_non_doi_references(self, text: str, known_dois: List[str]) -> List[str]:
        """Heuristically extract reference-list entries that lack a DOI."""
        # Remove resolved DOIs from text to avoid re-matching.
        scrubbed = text
        for doi in known_dois:
            scrubbed = scrubbed.replace(doi, "")

        candidates = []
        # Match lines that look like references (start with year or journal-like tokens).
        for line in scrubbed.splitlines():
            stripped = line.strip()
            if len(stripped) < 20:
                continue
            if re.search(r'\b(19|20)\d{2}\b', stripped) and (
                re.search(r'\b(vol|pp|pages|doi|http|et al|ed(s)?)\b', stripped, re.I)
                or re.search(r'[A-Z][^.]+\.', stripped)
            ):
                candidates.append(stripped)
        # Limit to plausible references and deduplicate.
        seen = set()
        unique = []
        for c in candidates[:50]:
            if c not in seen:
                seen.add(c)
                unique.append(c)
        return unique


def render_markdown(report: Dict) -> str:
    """Render the integrity report as Markdown with frontmatter."""
    if "error" in report:
        return f"# Error\n\n{report['error']}"

    today = datetime.now().strftime("%Y-%m-%d")
    md = f"""---
title: "Citation Integrity Report"
stage: ethics
generated_by: "scientific-publishing-ethics"
date: "{today}"
version: "1.0"
status: draft
source_file: "{report.get('file', '')}"
---

# Citation Integrity Report

**Source file**: {report.get('file', '')}
**Check date**: {report.get('date', '')}

## Summary

| Category | Count |
|----------|-------|
| DOIs verified | {report['summary']['verified']} |
| DOIs failed | {report['summary']['failed']} |
| Manual review needed | {report['summary']['manual_review']} |

"""

    if report["verified"]:
        md += "## Verified Citations\n\n"
        for item in report["verified"]:
            meta = item["metadata"]
            md += f"""### DOI: `{item['doi']}`

- **Title**: {meta.get('title', 'N/A')}
- **Authors**: {meta.get('authors', 'N/A')}
- **Year**: {meta.get('year', 'N/A')}
- **Journal**: {meta.get('journal', 'N/A')}
- **Source API**: {meta.get('source', 'N/A')}
- **Title/context similarity**: {item.get('title_similarity', 'N/A')}
- **Year appears in context**: {'Yes' if item.get('year_in_context') else 'No'}
- **Context**: {item.get('context', '')}

"""

    if report["failed"]:
        md += "## Failed / Unresolved DOIs\n\n"
        for item in report["failed"]:
            md += f"""- `{item['doi']}` — {item['note']}
  - Context: {item.get('context', '')}

"""

    if report["manual_review"]:
        md += "## References Requiring Manual Review\n\n"
        for item in report["manual_review"]:
            md += f"- {item['raw']}\n  - *{item['note']}*\n"
        md += "\n"

    md += """## Recommendations

1. Replace or correct any failed DOIs before submission.
2. For verified citations, ensure the in-text claim matches the source's actual findings.
3. Manually verify references without DOIs, especially preprints, reports, and books.
4. Re-run this check after any citation edits.
"""
    return md


def render_spec_template(filepath: str, error_msg: str) -> str:
    """Render a template/spec report when network access is unavailable."""
    today = datetime.now().strftime("%Y-%m-%d")
    return f"""---
title: "Citation Integrity Report (Offline Template)"
stage: ethics
generated_by: "scientific-publishing-ethics"
date: "{today}"
version: "1.0"
status: draft
source_file: "{filepath}"
---

# Citation Integrity Report — Offline Template

**Source file**: {filepath}
**Check date**: {today}
**Network status**: unavailable ({error_msg})

Because the verification APIs could not be reached, this is a manual review template.

## Instructions

1. Open the source file and list every DOI/reference.
2. For each DOI, visit `https://doi.org/<DOI>` and confirm the title, authors, and year.
3. Compare the in-text claim against the source's actual findings.
4. Mark each item below.

## Manual Checklist

- [ ] All DOIs resolve to the intended articles.
- [ ] In-text years match reference-list years.
- [ ] Author lists are not fabricated or truncated inaccurately.
- [ ] Claims attributed to sources are supported by those sources.
- [ ] References without DOIs have been verified against the original source.

## Common Red Flags

- DOI does not resolve (404 error).
- Citation lists authors who do not appear on the paper.
- In-text claim contradicts the cited paper's conclusions.
- Reference metadata appears to be hallucinated.
"""


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Cross-check citations against public bibliographic APIs.",
        epilog=(
            "Example: python citation_fabrication_check.py manuscript.md "
            "--output citation_integrity_report.md"
        )
    )
    parser.add_argument("input_file", help="Markdown or text file to check")
    parser.add_argument("--output", type=Path, default=None,
                        help="Output file (default: stdout)")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown",
                        help="Output format (default: markdown)")
    parser.add_argument("--email", default=None,
                        help="Email for polite CrossRef/OpenAlex pool (optional)")
    parser.add_argument("--delay", type=float, default=0.5,
                        help="Delay between API calls in seconds (default: 0.5)")
    args = parser.parse_args()

    input_path = Path(args.input_file)
    checker = CitationIntegrityChecker(polite_email=args.email, delay=args.delay)

    try:
        report = checker.check_file(input_path)
    except requests.RequestException as e:
        print(f"Network error: {e}; generating offline template.", file=sys.stderr)
        report = None

    if report and "error" in report:
        print(f"Error: {report['error']}", file=sys.stderr)
        sys.exit(1)

    if report is None:
        output = render_spec_template(str(input_path), "network request failed")
    elif args.format == "json":
        output = json.dumps(report, indent=2, ensure_ascii=False)
    else:
        output = render_markdown(report)

    if args.output:
        try:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(output)
            print(f"Citation integrity report saved to: {args.output}")
        except OSError as e:
            print(f"Error writing output: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(output)


if __name__ == "__main__":
    main()
