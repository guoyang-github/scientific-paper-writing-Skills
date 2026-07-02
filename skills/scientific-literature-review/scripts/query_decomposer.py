#!/usr/bin/env python3
"""
Query Decomposer for Literature Review
Breaks a research question into 3-5 structured sub-queries for systematic searching.
"""

import argparse
import json
import re
import sys
from datetime import datetime
from typing import Dict, List


STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for", "of",
    "with", "by", "from", "as", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "could", "should",
    "may", "might", "can", "this", "that", "these", "those", "what", "which", "who",
    "how", "when", "where", "why", "does", "effect", "effects", "impact", "impacts",
    "role", "roles", "relationship", "relationships", "association", "associations"
}


def extract_key_terms(question: str) -> List[str]:
    """Extract candidate key terms from a research question."""
    terms = []
    # Protect quoted phrases
    quoted = re.findall(r'"([^"]+)"', question)
    for phrase in quoted:
        terms.append(phrase.strip())

    # Remove punctuation, keep alphanumeric and spaces
    cleaned = re.sub(r"[^\w\s]", " ", question)
    words = cleaned.split()

    # Prefer content words (nouns/adjectives) by length and stopword filtering
    for word in words:
        word = word.strip().lower()
        if len(word) < 3 or word in STOPWORDS:
            continue
        if word.isdigit():
            continue
        terms.append(word)

    # Deduplicate while preserving order
    seen = set()
    unique = []
    for t in terms:
        if t.lower() not in seen:
            seen.add(t.lower())
            unique.append(t)
    return unique


def build_sub_queries(question: str, terms: List[str]) -> List[Dict]:
    """Build 3-5 sub-queries covering core, evidence, debates, methods, and recent developments."""
    core_terms = " ".join(terms[:4]) if terms else question
    query_terms = " AND ".join(terms[:4]) if terms else question

    sub_queries = [
        {
            "id": 1,
            "objective": "Core definition, mechanism, or theoretical framing",
            "query": f"{core_terms} mechanism review",
            "keywords": terms[:4] + ["mechanism", "overview", "review"],
            "databases": ["openalex", "semantic_scholar", "pubmed"],
            "rationale": "Establish foundational concepts and definitions before reviewing evidence."
        },
        {
            "id": 2,
            "objective": "Current empirical evidence and state of the art",
            "query": f"{query_terms}",
            "keywords": terms[:4] + ["empirical", "evidence", "study"],
            "databases": ["openalex", "semantic_scholar", "pubmed", "biorxiv"],
            "rationale": "Map the primary evidence base directly addressing the research question."
        },
        {
            "id": 3,
            "objective": "Limitations, challenges, and contradictory findings",
            "query": f"{core_terms} limitations challenges contradictory",
            "keywords": terms[:4] + ["limitations", "challenges", "bias", "uncertainty"],
            "databases": ["openalex", "semantic_scholar", "pubmed"],
            "rationale": "Identify methodological weaknesses and areas of scientific disagreement."
        },
        {
            "id": 4,
            "objective": "Methods, tools, and analytical approaches",
            "query": f"{core_terms} methods methodology",
            "keywords": terms[:4] + ["methods", "methodology", "protocol", "framework"],
            "databases": ["openalex", "arxiv", "semantic_scholar"],
            "rationale": "Capture how the field studies the topic and what innovations are emerging."
        },
        {
            "id": 5,
            "objective": "Recent advances and future directions",
            "query": f"{core_terms} recent advances future directions",
            "keywords": terms[:4] + ["recent", "advances", "future", "perspective"],
            "databases": ["openalex", "biorxiv", "arxiv"],
            "rationale": "Surface the latest preprints and reviews that may reshape the field."
        },
    ]

    # Trim to 3-5 based on question complexity (number of key terms)
    count = min(5, max(3, len(terms) // 2 + 2))
    return sub_queries[:count]


def decompose(question: str) -> Dict:
    """Decompose a research question into sub-queries and a search strategy."""
    terms = extract_key_terms(question)
    sub_queries = build_sub_queries(question, terms)

    return {
        "research_question": question,
        "generated_at": datetime.now().isoformat(),
        "key_terms": terms,
        "sub_queries": sub_queries,
        "recommended_databases": list(dict.fromkeys(
            db for sq in sub_queries for db in sq["databases"]
        )),
        "notes": [
            "Sub-queries are heuristic and should be refined after pilot searches.",
            "Combine sub-queries with Boolean operators for sensitivity/specificity tuning.",
        ]
    }


def format_markdown(data: Dict) -> str:
    """Format the decomposition as a Markdown artifact with frontmatter."""
    md = "---\n"
    md += f"title: \"Search Strategy: {data['research_question']}\"\n"
    md += f"research_question: \"{data['research_question']}\"\n"
    md += "target_journal: \"\"\n"
    md += "stage: \"literature\"\n"
    md += "agent_skills_used:\n  - \"scientific-literature-review\"\n"
    md += "generated_by: \"scientific-literature-review\"\n"
    md += f"date: \"{datetime.now().strftime('%Y-%m-%d')}\"\n"
    md += "version: \"1.0\"\n"
    md += "status: \"draft\"\n"
    md += "---\n\n"

    md += f"# Query Decomposition: {data['research_question']}\n\n"
    md += f"**Generated**: {data['generated_at']}\n\n"

    md += "## Key Terms\n\n"
    for term in data["key_terms"]:
        md += f"- {term}\n"
    md += "\n"

    md += "## Sub-Queries\n\n"
    for sq in data["sub_queries"]:
        md += f"### Q{sq['id']}: {sq['objective']}\n\n"
        md += f"- **Search query**: `{sq['query']}`\n"
        md += f"- **Keywords**: {', '.join(sq['keywords'])}\n"
        md += f"- **Databases**: {', '.join(sq['databases'])}\n"
        md += f"- **Rationale**: {sq['rationale']}\n\n"

    md += "## Recommended Databases\n\n"
    for db in data["recommended_databases"]:
        md += f"- {db}\n"
    md += "\n"

    md += "## Notes\n\n"
    for note in data["notes"]:
        md += f"- {note}\n"

    return md


def main():
    """Command-line interface."""
    parser = argparse.ArgumentParser(
        description="Decompose a research question into structured sub-queries",
        epilog=(
            "Examples:\n"
            "  python query_decomposer.py \"What is the role of microglia in Alzheimer's disease?\"\n"
            "  python query_decomposer.py question.txt --output search_strategy.md\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("question", nargs="?", help="Research question text or file path")
    parser.add_argument("--output", "-o", help="Output file (default: stdout)")
    parser.add_argument("--format", choices=["json", "markdown"], default="markdown",
                        help="Output format (default: markdown)")
    args = parser.parse_args()

    if not args.question:
        parser.print_help()
        sys.exit(1)

    # Load from file if the argument points to an existing file
    question_text = args.question
    if question_text.endswith(".txt") or question_text.endswith(".md"):
        try:
            with open(question_text, "r", encoding="utf-8") as f:
                question_text = f.read().strip()
        except OSError as e:
            print(f"Error reading question file: {e}", file=sys.stderr)
            sys.exit(1)

    data = decompose(question_text)

    if args.format == "json":
        output = json.dumps(data, indent=2, ensure_ascii=False)
    else:
        output = format_markdown(data)

    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(output)
            print(f"Search strategy saved to: {args.output}", file=sys.stderr)
        except OSError as e:
            print(f"Error writing output: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(output)


if __name__ == "__main__":
    main()
