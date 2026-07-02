#!/usr/bin/env python3
"""
Literature Synthesis Generator
Generates a source-anchored narrative synthesis from literature search results.
Each claim is tied to one or more source records.
"""

import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime
from typing import Dict, List, Tuple

from evidence_table import extract_evidence


STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for", "of",
    "with", "by", "from", "as", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "could", "should",
    "this", "that", "these", "those", "we", "our", "study", "studies", "paper",
    "using", "used", "use", "based", "via", "among", "between", "during", "after",
    "before", "over", "under", "within", "across", "into", "through", "results",
    "show", "showed", "found", "demonstrated", "reported", "analysis", "analyses",
    "effect", "effects", "data", "model", "models", "method", "methods", "approach"
}


def extract_themes(titles: List[str], top_k: int = 5) -> List[Tuple[str, int]]:
    """Extract recurring themes from paper titles using simple word frequency."""
    words = []
    for title in titles:
        for token in re.split(r"[^a-zA-Z0-9]", title.lower()):
            if len(token) > 3 and token not in STOPWORDS and not token.isdigit():
                words.append(token)
    counts = Counter(words)
    return counts.most_common(top_k)


def top_papers_by_citations(results: List[Dict], n: int = 3) -> List[Dict]:
    """Return the top-N papers by citation count."""
    scored = [(r.get("citations", 0), r) for r in results]
    scored.sort(key=lambda x: x[0], reverse=True)
    return [r for _, r in scored[:n] if r.get("citations", 0) > 0]


def top_papers_by_relevance(results: List[Dict], n: int = 3) -> List[Dict]:
    """Return the top-N papers by relevance score (Semantic Scholar influence)."""
    scored = [(r.get("relevance_score", 0), r) for r in results]
    scored.sort(key=lambda x: x[0], reverse=True)
    return [r for _, r in scored[:n] if r.get("relevance_score", 0) > 0]


def source_distribution(results: List[Dict]) -> Dict[str, int]:
    """Count results by source database."""
    dist = Counter(r.get("source", "Unknown") for r in results)
    return dict(dist)


def year_range(results: List[Dict]) -> Tuple[str, str]:
    """Return the min and max years as strings."""
    years = []
    for r in results:
        try:
            years.append(int(r.get("year", 0)))
        except (ValueError, TypeError):
            continue
    if not years:
        return ("N/A", "N/A")
    return (str(min(years)), str(max(years)))


def peak_year(results: List[Dict]) -> Tuple[str, int]:
    """Return the most common publication year."""
    years = [str(r.get("year", "")) for r in results if r.get("year")]
    if not years:
        return ("N/A", 0)
    counts = Counter(years)
    return counts.most_common(1)[0]


def citation_anchor(result: Dict, index: int) -> str:
    """Create a short citation label and reference entry."""
    authors = result.get("authors", "Unknown")
    if isinstance(authors, list):
        authors = ", ".join(authors)
    first_author = authors.split(",")[0].strip() if "," in authors else authors.strip()
    year = result.get("year", "n.d.") or "n.d."
    return f"{first_author} et al., {year}"


def synthesize(results: List[Dict], research_question: str) -> Dict:
    """Build a source-anchored synthesis structure."""
    if not results:
        return {
            "research_question": research_question,
            "generated_at": datetime.now().isoformat(),
            "summary": "No results available for synthesis.",
            "sections": [],
            "references": [],
            "notes": ["Provide search results to generate a synthesis."]
        }

    evidence_rows = [extract_evidence(r) for r in results if r.get("title")]
    titles = [r.get("title", "") for r in results if r.get("title")]
    themes = extract_themes(titles)
    sources = source_distribution(results)
    y_min, y_max = year_range(results)
    y_peak, y_peak_count = peak_year(results)
    top_cited = top_papers_by_citations(results, n=3)
    top_relevant = top_papers_by_relevance(results, n=3)

    # Build references list with anchors
    references = []
    for i, r in enumerate(results, 1):
        label = citation_anchor(r, i)
        doi = r.get("doi", "")
        url = r.get("url", f"https://doi.org/{doi}" if doi else "")
        references.append({
            "id": i,
            "label": label,
            "title": r.get("title", "Untitled"),
            "source": r.get("source", "Unknown"),
            "doi": doi,
            "url": url,
            "year": r.get("year", "n.d.") or "n.d.",
        })

    def cite(result: Dict) -> str:
        for ref in references:
            if ref["title"] == result.get("title"):
                return f"[^{ref['id']}^]"
        return ""

    sections = []

    # Background / themes
    theme_text = ", ".join([f"'{t}' (n={c})" for t, c in themes]) if themes else "not identified"
    sections.append({
        "heading": "Background and Recurring Themes",
        "content": (
            f"The retrieved literature addresses the question: '{research_question}'. "
            f"Recurring thematic terms across titles include {theme_text}. "
            f"These themes suggest the main conceptual lenses currently applied in this area."
        ),
        "anchors": [cite(r) for r in results[:5]]
    })

    # Current evidence
    source_sentences = []
    for src, count in sorted(sources.items(), key=lambda x: -x[1]):
        source_sentences.append(f"{src} contributed {count} records")
    evidence_summary = "; ".join(source_sentences)
    sections.append({
        "heading": "Current Evidence",
        "content": (
            f"The search retrieved {len(results)} unique records published between {y_min} and {y_max}, "
            f"with a peak in {y_peak} (n={y_peak_count}). {evidence_summary}. "
            f"Evidence tables should be reviewed to confirm designs and sample sizes before drawing conclusions."
        ),
        "anchors": []
    })

    # Top cited
    if top_cited:
        cited_list = ", ".join([f"'{r.get('title')}' {cite(r)}" for r in top_cited])
        sections.append({
            "heading": "Highly Cited Works",
            "content": f"The most frequently cited retrieved works are {cited_list}. These may represent foundational or influential studies in the field.",
            "anchors": [cite(r) for r in top_cited]
        })

    # Influential / relevant
    if top_relevant:
        rel_list = ", ".join([f"'{r.get('title')}' {cite(r)}" for r in top_relevant])
        sections.append({
            "heading": "Influential or Highly Relevant Works",
            "content": f"Works scoring highest on relevance or influential citations include {rel_list}. They may be prioritized for full-text review.",
            "anchors": [cite(r) for r in top_relevant]
        })

    # Findings and limitations
    findings = [row["main_findings"] for row in evidence_rows if row["main_findings"] not in ("Not available", "")]
    limitations = [row["limitations"] for row in evidence_rows if row["limitations"] not in ("Not explicitly reported", "")]
    sections.append({
        "heading": "Reported Findings and Limitations",
        "content": (
            f"Across {len(findings)} abstracts with extractable findings, common result statements mention "
            f"{themes[0][0] if themes else 'the target topic'}. "
            f"{len(limitations)} abstracts explicitly note limitations such as small samples, observational design, or residual confounding. "
            f"These limitations temper causal interpretation."
        ),
        "anchors": []
    })

    # Knowledge gaps
    design_counts = Counter(row["design"] for row in evidence_rows)
    sections.append({
        "heading": "Knowledge Gaps",
        "content": (
            f"The inferred design distribution is {dict(design_counts.most_common())}. "
            "Gaps may include limited randomized evidence, under-reported sample sizes, and insufficient longitudinal or mechanistic data. "
            "Future primary studies should address these gaps with pre-registered protocols."
        ),
        "anchors": []
    })

    summary = (
        f"This synthesis summarizes {len(results)} retrieved records addressing '{research_question}'. "
        f"Key themes include {theme_text}. The evidence spans {y_min}-{y_max}, with notable citations "
        f"in the highly-cited and influential works sections. Interpretations are preliminary pending full-text review."
    )

    return {
        "research_question": research_question,
        "generated_at": datetime.now().isoformat(),
        "summary": summary,
        "sections": sections,
        "references": references,
        "statistics": {
            "total_records": len(results),
            "year_range": [y_min, y_max],
            "peak_year": {"year": y_peak, "count": y_peak_count},
            "source_distribution": sources,
            "top_themes": themes,
        },
        "notes": [
            "This synthesis is generated heuristically from titles and abstracts.",
            "Each numbered citation links to a source record below; verify DOIs before publication.",
            "Replace template statements with full-text thematic analysis for the final review.",
        ]
    }


def format_markdown(synthesis: Dict) -> str:
    """Render synthesis as a Markdown artifact with frontmatter."""
    md = "---\n"
    md += f"title: \"Literature Synthesis: {synthesis['research_question']}\"\n"
    md += f"research_question: \"{synthesis['research_question']}\"\n"
    md += "target_journal: \"\"\n"
    md += "stage: \"literature\"\n"
    md += "agent_skills_used:\n  - \"scientific-literature-review\"\n"
    md += "generated_by: \"scientific-literature-review\"\n"
    md += f"date: \"{datetime.now().strftime('%Y-%m-%d')}\"\n"
    md += "version: \"1.0\"\n"
    md += "status: \"draft\"\n"
    md += "---\n\n"

    md += f"# Literature Synthesis: {synthesis['research_question']}\n\n"
    md += f"**Generated**: {synthesis['generated_at']}\n\n"

    md += "## Summary\n\n"
    md += synthesis["summary"] + "\n\n"

    for section in synthesis["sections"]:
        md += f"## {section['heading']}\n\n"
        md += section["content"] + "\n"
        if section.get("anchors"):
            md += "\n**Sources**: " + ", ".join(filter(None, section["anchors"])) + "\n"
        md += "\n"

    md += "## Statistics\n\n"
    stats = synthesis.get("statistics", {})
    md += f"- **Total records**: {stats.get('total_records', 0)}\n"
    md += f"- **Year range**: {stats.get('year_range', ['N/A', 'N/A'])[0]} - {stats.get('year_range', ['N/A', 'N/A'])[1]}\n"
    peak = stats.get("peak_year", {})
    md += f"- **Peak year**: {peak.get('year', 'N/A')} (n={peak.get('count', 0)})\n"
    md += "- **Source distribution**:\n"
    for src, count in stats.get("source_distribution", {}).items():
        md += f"  - {src}: {count}\n"
    md += "\n"

    md += "## References\n\n"
    for ref in synthesis["references"]:
        md += f"{ref['id']}. {ref['label']}. *{ref['title']}* ({ref['source']}, {ref['year']})"
        if ref.get("doi"):
            md += f". https://doi.org/{ref['doi']}"
        elif ref.get("url"):
            md += f". {ref['url']}"
        md += "\n"

    md += "\n## Notes\n\n"
    for note in synthesis["notes"]:
        md += f"- {note}\n"

    return md


def main():
    """Command-line interface."""
    parser = argparse.ArgumentParser(
        description="Generate a source-anchored literature synthesis",
        epilog=(
            "Examples:\n"
            "  python synthesize.py search_results.json --question \"Role of microglia in AD\" --output synthesis.md\n"
            "  python synthesize.py search_results.json --format json\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("results_file", help="JSON file with search results")
    parser.add_argument("--question", required=True, help="Research question for synthesis")
    parser.add_argument("--output", "-o", help="Output file (default: stdout)")
    parser.add_argument("--format", choices=["json", "markdown"], default="markdown",
                        help="Output format (default: markdown)")
    args = parser.parse_args()

    try:
        with open(args.results_file, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError) as e:
        print(f"Error loading results file: {e}", file=sys.stderr)
        sys.exit(1)

    if isinstance(data, dict) and "results" in data:
        results = data["results"]
    elif isinstance(data, list):
        results = data
    else:
        print("JSON file must contain a list of results or an object with a 'results' key.",
              file=sys.stderr)
        sys.exit(1)

    synthesis = synthesize(results, args.question)

    if args.format == "json":
        output = json.dumps(synthesis, indent=2, ensure_ascii=False)
    else:
        output = format_markdown(synthesis)

    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(output)
            print(f"Synthesis saved to: {args.output}", file=sys.stderr)
        except OSError as e:
            print(f"Error writing output: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(output)


if __name__ == "__main__":
    main()
