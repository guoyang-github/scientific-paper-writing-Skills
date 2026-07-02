#!/usr/bin/env python3
"""
Evidence Table Generator
Extracts study design, sample size, main findings, and limitations from literature
search results and outputs a structured Markdown table.
"""

import argparse
import json
import re
import sys
from datetime import datetime
from typing import Dict, List, Optional


DESIGN_KEYWORDS = {
    "randomized controlled trial": "RCT",
    "rct": "RCT",
    "randomised controlled trial": "RCT",
    "clinical trial": "Clinical trial",
    "cohort": "Cohort study",
    "case-control": "Case-control study",
    "case control": "Case-control study",
    "cross-sectional": "Cross-sectional study",
    "cross sectional": "Cross-sectional study",
    "systematic review": "Systematic review",
    "meta-analysis": "Meta-analysis",
    "meta analysis": "Meta-analysis",
    "narrative review": "Narrative review",
    "scoping review": "Scoping review",
    "umbrella review": "Umbrella review",
    "qualitative": "Qualitative study",
    "in vitro": "In vitro study",
    "animal model": "Animal study",
    "mouse model": "Animal study",
    "rat model": "Animal study",
    "computational": "Computational study",
    "simulation": "Simulation study",
    "retrospective": "Retrospective study",
    "prospective": "Prospective study",
    "pilot study": "Pilot study",
    "feasibility": "Feasibility study",
}

SAMPLE_PATTERNS = [
    re.compile(r"\b(n)\s*=\s*([0-9,]+)", re.IGNORECASE),
    re.compile(r"\b([0-9,]+)\s+(participants|patients|subjects|individuals|samples|cells|mice|rats|animals)", re.IGNORECASE),
    re.compile(r"\bsample\s+(size|of)\s+([0-9,]+)", re.IGNORECASE),
    re.compile(r"\b(total\s+of\s+)?([0-9,]+)\s+(were\s+randomized|were\s+enrolled|were\s+included|completed\s+the\s+study)", re.IGNORECASE),
]

LIMITATION_PHRASES = [
    "limitation", "limitations", "constrained by", "restricted by",
    "small sample", "underpowered", "selection bias", "recall bias",
    "observational", "cannot establish causality", "residual confounding",
    "single center", "single-centre", "single center", "lack of",
    "did not assess", "future studies", "further research",
]


def extract_design(text: str) -> str:
    """Infer study design from title and abstract."""
    text_lower = text.lower()
    for phrase, label in DESIGN_KEYWORDS.items():
        if phrase in text_lower:
            return label
    return "Not specified"


def extract_sample_size(text: str) -> str:
    """Extract sample size from abstract using regex patterns."""
    for pattern in SAMPLE_PATTERNS:
        matches = pattern.findall(text)
        if matches:
            # Return the largest numeric match found
            sizes = []
            for match in matches:
                for group in match:
                    group_clean = group.replace(",", "")
                    if group_clean.isdigit():
                        sizes.append(int(group_clean))
            if sizes:
                largest = max(sizes)
                return f"n={largest}"
    return "Not reported"


def extract_main_findings(text: str) -> str:
    """Extract a concise main finding from the abstract."""
    if not text:
        return "Not available"

    # Split into sentences
    sentences = re.split(r"(?<=[.!?])\s+", text)
    if not sentences:
        return "Not available"

    # Prefer sentences containing result indicators
    result_indicators = [
        "found", "showed", "demonstrated", "observed", "reported",
        "identified", "detected", "revealed", "suggest", "indicate",
        "associated with", "increased", "decreased", "reduced", "improved",
        "compared to", "versus", "vs.", "significant", "p ", "p-value",
    ]

    candidates = []
    for sentence in sentences:
        lower = sentence.lower()
        score = sum(1 for indicator in result_indicators if indicator in lower)
        if score > 0:
            candidates.append((score, sentence))

    if candidates:
        candidates.sort(key=lambda x: x[0], reverse=True)
        finding = candidates[0][1].strip()
        if len(finding) > 300:
            finding = finding[:297] + "..."
        return finding

    # Fallback: last sentence (often conclusion)
    finding = sentences[-1].strip()
    if len(finding) > 300:
        finding = finding[:297] + "..."
    return finding


def extract_limitations(text: str) -> str:
    """Extract limitation phrases or sentences from abstract."""
    if not text:
        return "Not available"

    sentences = re.split(r"(?<=[.!?])\s+", text)
    found = []
    for sentence in sentences:
        lower = sentence.lower()
        if any(phrase in lower for phrase in LIMITATION_PHRASES):
            found.append(sentence.strip())

    if found:
        combined = " ".join(found)
        if len(combined) > 300:
            combined = combined[:297] + "..."
        return combined

    return "Not explicitly reported"


def extract_evidence(result: Dict) -> Dict:
    """Extract evidence-row fields from a single search result."""
    title = result.get("title", "")
    abstract = result.get("abstract", "") or ""
    text = f"{title}. {abstract}"

    authors = result.get("authors", "Unknown")
    if isinstance(authors, list):
        authors = ", ".join(authors)
    first_author = authors.split(",")[0].strip() if "," in authors else authors.strip()
    year = result.get("year", "N/A") or "N/A"
    label = f"{first_author} et al., {year}"

    return {
        "study": label,
        "title": title,
        "year": year,
        "source": result.get("source", "Unknown"),
        "doi": result.get("doi", ""),
        "design": extract_design(text),
        "sample_size": extract_sample_size(text),
        "population": "See abstract",
        "main_findings": extract_main_findings(abstract),
        "limitations": extract_limitations(abstract),
        "quality_note": "Heuristic extraction; manual review recommended.",
    }


def build_evidence_table(results: List[Dict]) -> Dict:
    """Build an evidence table from search results."""
    rows = [extract_evidence(r) for r in results if r.get("title")]
    return {
        "generated_at": datetime.now().isoformat(),
        "total_studies": len(rows),
        "design_counts": {},
        "rows": rows,
        "notes": [
            "Study design, sample size, and limitations are inferred heuristically from titles and abstracts.",
            "Review and correct extracted fields before including in a formal review.",
        ]
    }


def update_design_counts(table: Dict) -> Dict:
    """Tally inferred designs."""
    counts = {}
    for row in table["rows"]:
        design = row.get("design", "Not specified")
        counts[design] = counts.get(design, 0) + 1
    table["design_counts"] = counts
    return table


def format_markdown(table: Dict, research_question: str = "") -> str:
    """Format evidence table as a Markdown artifact with frontmatter."""
    md = "---\n"
    md += f"title: \"Evidence Table: {research_question or 'Literature Review'}\"\n"
    md += f"research_question: \"{research_question}\"\n"
    md += "target_journal: \"\"\n"
    md += "stage: \"literature\"\n"
    md += "agent_skills_used:\n  - \"scientific-literature-review\"\n"
    md += "generated_by: \"scientific-literature-review\"\n"
    md += f"date: \"{datetime.now().strftime('%Y-%m-%d')}\"\n"
    md += "version: \"1.0\"\n"
    md += "status: \"draft\"\n"
    md += "---\n\n"

    md += f"# Evidence Table\n\n"
    md += f"**Generated**: {table['generated_at']}\n"
    md += f"**Studies included**: {table['total_studies']}\n\n"

    if table.get("design_counts"):
        md += "## Design Distribution\n\n"
        md += "| Design | Count |\n|--------|-------|\n"
        for design, count in sorted(table["design_counts"].items(), key=lambda x: -x[1]):
            md += f"| {design} | {count} |\n"
        md += "\n"

    md += "## Evidence Summary\n\n"
    md += "| Study | Year | Design | Sample Size | Main Findings | Limitations |\n"
    md += "|-------|------|--------|-------------|---------------|-------------|\n"

    for row in table["rows"]:
        study_link = row["study"]
        if row.get("doi"):
            study_link = f"[{row['study']}](https://doi.org/{row['doi']})"
        md += (
            f"| {study_link} | {row['year']} | {row['design']} | "
            f"{row['sample_size']} | {row['main_findings']} | {row['limitations']} |\n"
        )

    md += "\n## Notes\n\n"
    for note in table["notes"]:
        md += f"- {note}\n"

    md += "\n## Full Extracted Records\n\n"
    for row in table["rows"]:
        md += f"### {row['study']}\n\n"
        md += f"- **Title**: {row['title']}\n"
        md += f"- **Year**: {row['year']}\n"
        md += f"- **Design**: {row['design']}\n"
        md += f"- **Sample size**: {row['sample_size']}\n"
        md += f"- **Main findings**: {row['main_findings']}\n"
        md += f"- **Limitations**: {row['limitations']}\n"
        if row.get("doi"):
            md += f"- **DOI**: [{row['doi']}](https://doi.org/{row['doi']})\n"
        md += "\n"

    return md


def main():
    """Command-line interface."""
    parser = argparse.ArgumentParser(
        description="Generate an evidence table from literature search results",
        epilog=(
            "Examples:\n"
            "  python evidence_table.py search_results.json --output evidence_table.md\n"
            "  python evidence_table.py search_results.json --format json\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("results_file", help="JSON file with search results")
    parser.add_argument("--output", "-o", help="Output file (default: stdout)")
    parser.add_argument("--format", choices=["json", "markdown"], default="markdown",
                        help="Output format (default: markdown)")
    parser.add_argument("--question", help="Research question for artifact frontmatter")
    args = parser.parse_args()

    # Load results
    try:
        with open(args.results_file, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError) as e:
        print(f"Error loading results file: {e}", file=sys.stderr)
        sys.exit(1)

    if isinstance(data, dict) and "results" in data:
        results = data["results"]
        question = args.question or data.get("query", "")
    elif isinstance(data, list):
        results = data
        question = args.question or ""
    else:
        print("JSON file must contain a list of results or an object with a 'results' key.",
              file=sys.stderr)
        sys.exit(1)

    table = build_evidence_table(results)
    table = update_design_counts(table)

    if args.format == "json":
        output = json.dumps(table, indent=2, ensure_ascii=False)
    else:
        output = format_markdown(table, research_question=question)

    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(output)
            print(f"Evidence table saved to: {args.output}", file=sys.stderr)
        except OSError as e:
            print(f"Error writing output: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(output)


if __name__ == "__main__":
    main()
