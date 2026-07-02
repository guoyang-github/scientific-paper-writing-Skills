#!/usr/bin/env python3
"""
Citation Graph Builder
Builds forward (citing) and backward (referenced) paper recommendations from
OpenAlex citation relationships for a given DOI or OpenAlex work ID.
"""

import argparse
import json
import os
import re
import sys
from datetime import datetime
from typing import Dict, List, Optional
from urllib.parse import quote_plus

import requests


OPENALEX_BASE = "https://api.openalex.org"


def normalize_id(identifier: str) -> str:
    """Normalize a DOI or OpenAlex ID for querying."""
    identifier = identifier.strip()
    if identifier.lower().startswith("https://doi.org/"):
        identifier = identifier[16:]
    elif identifier.lower().startswith("http://doi.org/"):
        identifier = identifier[15:]
    elif identifier.lower().startswith("doi:"):
        identifier = identifier[4:]
    return identifier.strip()


def is_doi(identifier: str) -> bool:
    """Check if identifier looks like a DOI."""
    return identifier.lower().startswith("10.")


class OpenAlexCitationGraph:
    """Fetch citation relationships from OpenAlex."""

    def __init__(self, email: Optional[str] = None):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "ScientificLiteratureReview/1.0 (Citation Graph Tool)"
        })
        self.mailto = email or os.getenv("OPENALEX_MAILTO", "")

    def _get(self, url: str, params: Optional[Dict] = None) -> Optional[Dict]:
        params = params or {}
        if self.mailto:
            params["mailto"] = self.mailto
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"OpenAlex request error: {e}", file=sys.stderr)
            return None

    def fetch_work(self, identifier: str) -> Optional[Dict]:
        """Fetch the target work from OpenAlex."""
        if is_doi(identifier):
            url = f"{OPENALEX_BASE}/works/doi:{quote_plus(identifier)}"
        else:
            url = f"{OPENALEX_BASE}/works/{identifier}"
        return self._get(url)

    def fetch_references(self, work: Dict, max_results: int = 50) -> List[Dict]:
        """Fetch backward references (papers cited by the target work)."""
        refs = work.get("referenced_works", [])[:max_results]
        if not refs:
            return []

        results = []
        for ref_id in refs:
            # referenced_works entries are canonical URLs; map to API URLs
            work_id = ref_id.split("/")[-1]
            data = self._get(f"{OPENALEX_BASE}/works/{work_id}")
            if data:
                results.append(self._normalize_work(data))
        return results

    def fetch_citing(self, work: Dict, max_results: int = 50) -> List[Dict]:
        """Fetch forward citations (papers citing the target work)."""
        work_id = work.get("id", "").split("/")[-1]
        if not work_id:
            return []

        results = []
        cursor = "*"
        per_page = min(200, max_results)
        url = f"{OPENALEX_BASE}/works"
        while len(results) < max_results:
            params = {
                "filter": f"cites:{work_id}",
                "per_page": per_page,
                "cursor": cursor,
                "select": "id,doi,title,publication_year,authorships,cited_by_count,open_access",
            }
            data = self._get(url, params=params)
            if not data:
                break
            for item in data.get("results", []):
                item_id = item.get("id", "").split("/")[-1]
                if item_id == work_id:
                    continue
                results.append(self._normalize_work(item))
                if len(results) >= max_results:
                    break
            cursor = data.get("meta", {}).get("next_cursor")
            if not cursor:
                break
        return results[:max_results]

    def _normalize_work(self, work: Dict) -> Dict:
        """Normalize an OpenAlex work record."""
        authors = []
        for authorship in work.get("authorships", []):
            name = authorship.get("author", {}).get("display_name", "")
            if name:
                authors.append(name)

        doi = work.get("doi", "")
        if doi:
            doi = re.sub(r"^https?://doi\.org/", "", doi)

        return {
            "id": work.get("id"),
            "title": work.get("display_name") or work.get("title"),
            "authors": ", ".join(authors),
            "year": work.get("publication_year"),
            "doi": doi,
            "url": work.get("open_access", {}).get("oa_url") or (f"https://doi.org/{doi}" if doi else ""),
            "citations": work.get("cited_by_count", 0),
            "source": "openalex",
        }


def build_graph(identifier: str, max_refs: int = 50, max_citing: int = 50,
                email: Optional[str] = None) -> Dict:
    """Build a full citation graph around an identifier."""
    builder = OpenAlexCitationGraph(email=email)
    identifier = normalize_id(identifier)

    work = builder.fetch_work(identifier)
    if not work:
        return {
            "target": identifier,
            "error": "Could not retrieve work from OpenAlex.",
            "backward": [],
            "forward": [],
            "recommendations": []
        }

    target = builder._normalize_work(work)
    backward = builder.fetch_references(work, max_results=max_refs)
    forward = builder.fetch_citing(work, max_results=max_citing)

    # Recommendations: forward citations with highest citation counts
    recommendations = sorted(forward, key=lambda x: x.get("citations", 0), reverse=True)[:10]

    return {
        "target": target,
        "generated_at": datetime.now().isoformat(),
        "backward_count": len(backward),
        "forward_count": len(forward),
        "backward": backward,
        "forward": forward,
        "recommendations": recommendations,
    }


def format_markdown(graph: Dict) -> str:
    """Render citation graph as a Markdown artifact with frontmatter."""
    target = graph.get("target", {})
    if isinstance(target, str):
        target_title = target
        target_doi = ""
    else:
        target_title = target.get("title", "Unknown")
        target_doi = target.get("doi", "")

    md = "---\n"
    md += f"title: \"Citation Graph: {target_title}\"\n"
    md += f"research_question: \"Papers related to {target_title}\"\n"
    md += "target_journal: \"\"\n"
    md += "stage: \"literature\"\n"
    md += "agent_skills_used:\n  - \"scientific-literature-review\"\n"
    md += "generated_by: \"scientific-literature-review\"\n"
    md += f"date: \"{datetime.now().strftime('%Y-%m-%d')}\"\n"
    md += "version: \"1.0\"\n"
    md += "status: \"draft\"\n"
    md += "---\n\n"

    md += f"# Citation Graph: {target_title}\n\n"
    md += f"**Generated**: {graph.get('generated_at', '')}\n"
    if target_doi:
        md += f"**Target DOI**: [{target_doi}](https://doi.org/{target_doi})\n"
    md += f"**Backward references**: {graph.get('backward_count', 0)}\n"
    md += f"**Forward citations**: {graph.get('forward_count', 0)}\n\n"

    if graph.get("error"):
        md += f"## Error\n\n{graph['error']}\n\n"
        return md

    md += "## Backward References (Foundational Work)\n\n"
    md += "| Title | Authors | Year | DOI |\n"
    md += "|-------|---------|------|-----|\n"
    for paper in graph.get("backward", []):
        doi_link = f"[{paper.get('doi', '')}](https://doi.org/{paper.get('doi', '')})" if paper.get("doi") else ""
        md += f"| {paper.get('title', '')} | {paper.get('authors', '')} | {paper.get('year', '')} | {doi_link} |\n"

    md += "\n## Forward Citations (Recent Work Building on Target)\n\n"
    md += "| Title | Authors | Year | Citations | DOI |\n"
    md += "|-------|---------|------|-----------|-----|\n"
    for paper in graph.get("forward", []):
        doi_link = f"[{paper.get('doi', '')}](https://doi.org/{paper.get('doi', '')})" if paper.get("doi") else ""
        md += f"| {paper.get('title', '')} | {paper.get('authors', '')} | {paper.get('year', '')} | {paper.get('citations', 0)} | {doi_link} |\n"

    md += "\n## Recommended Next Reads\n\n"
    for i, paper in enumerate(graph.get("recommendations", []), 1):
        md += f"{i}. **{paper.get('title', '')}** — {paper.get('authors', '')} ({paper.get('year', '')})"
        if paper.get("doi"):
            md += f" [doi:{paper['doi']}](https://doi.org/{paper['doi']})"
        md += f" *(cited {paper.get('citations', 0)} times)*\n"

    md += "\n## Notes\n\n"
    md += "- Forward and backward links are sourced from OpenAlex and may be incomplete.\n"
    md += "- Verify relevance by reading abstracts before including in a review.\n"

    return md


def main():
    """Command-line interface."""
    parser = argparse.ArgumentParser(
        description="Build a citation graph from OpenAlex for a DOI or work ID",
        epilog=(
            "Examples:\n"
            "  python citation_graph.py 10.1038/s41586-021-03819-2 --output graph.md\n"
            "  python citation_graph.py W123456789 --max-forward 100 --format json\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("identifier", help="DOI or OpenAlex work ID")
    parser.add_argument("--max-backward", type=int, default=50,
                        help="Maximum backward references to retrieve (default: 50)")
    parser.add_argument("--max-forward", type=int, default=50,
                        help="Maximum forward citations to retrieve (default: 50)")
    parser.add_argument("--output", "-o", help="Output file (default: stdout)")
    parser.add_argument("--format", choices=["json", "markdown"], default="markdown",
                        help="Output format (default: markdown)")
    parser.add_argument("--email", help="Email for OpenAlex polite pool (optional)")
    args = parser.parse_args()

    graph = build_graph(
        args.identifier,
        max_refs=args.max_backward,
        max_citing=args.max_forward,
        email=args.email,
    )

    if args.format == "json":
        output = json.dumps(graph, indent=2, ensure_ascii=False)
    else:
        output = format_markdown(graph)

    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(output)
            print(f"Citation graph saved to: {args.output}", file=sys.stderr)
        except OSError as e:
            print(f"Error writing output: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(output)


if __name__ == "__main__":
    main()
