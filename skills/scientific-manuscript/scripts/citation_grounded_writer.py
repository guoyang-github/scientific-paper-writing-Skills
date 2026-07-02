#!/usr/bin/env python3
"""
Citation-Grounded Paragraph Writer
Write a source-anchored paragraph from a set of papers, validating each DOI
against CrossRef. Can also search OpenAlex when no paper list is provided.
"""

import argparse
import json
import os
import re
import sys
import time
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import requests


class CitationGroundedWriter:
    """Write paragraphs grounded in validated citations."""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'CitationGroundedWriter/1.0 (Academic Writing Tool; mailto:support@example.com)'
        })

    def load_papers(self, path: str) -> List[Dict]:
        """Load paper list from JSON file."""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except Exception as exc:
            print(f'Error reading papers file: {exc}', file=sys.stderr)
            return []

        if isinstance(data, dict) and 'results' in data:
            return data['results']
        if isinstance(data, list):
            return data
        print('Warning: unexpected JSON structure in papers file', file=sys.stderr)
        return []

    def search_openalex(self, query: str, limit: int = 10) -> List[Dict]:
        """Search OpenAlex and return a list of paper dictionaries."""
        url = 'https://api.openalex.org/works'
        params = {
            'search': query,
            'per-page': min(limit, 25),
            'select': 'id,display_name,authorships,publication_year,doi,host_venue,abstract_inverted_index'
        }
        papers = []
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()
            for work in data.get('results', []):
                authors = []
                for auth in work.get('authorships', []):
                    name = auth.get('author', {}).get('display_name', '')
                    if name:
                        authors.append(name)
                papers.append({
                    'doi': self._clean_doi(work.get('doi')),
                    'title': work.get('display_name', ''),
                    'authors': authors,
                    'year': work.get('publication_year'),
                    'journal': work.get('host_venue', {}).get('display_name', ''),
                    'summary': ''
                })
        except Exception as exc:
            print(f'OpenAlex search failed: {exc}', file=sys.stderr)
        return papers

    def _clean_doi(self, doi: Optional[str]) -> Optional[str]:
        if not doi:
            return None
        doi = doi.strip()
        for prefix in ('https://doi.org/', 'http://doi.org/', 'doi:'):
            if doi.lower().startswith(prefix):
                doi = doi[len(prefix):]
        return doi

    def validate_dois(self, papers: List[Dict]) -> Tuple[List[Dict], List[Dict]]:
        """
        Validate DOIs via CrossRef.

        Returns:
            Tuple of (validated papers, validation log).
        """
        validated = []
        log = []
        for i, paper in enumerate(papers):
            doi = self._clean_doi(paper.get('doi'))
            entry = {
                'title': paper.get('title', ''),
                'doi': doi,
                'valid': False,
                'crossref_metadata': None
            }
            if doi:
                print(f'Validating DOI {i+1}/{len(papers)}: {doi}', file=sys.stderr)
                is_valid, metadata = self._check_crossref(doi)
                entry['valid'] = is_valid
                entry['crossref_metadata'] = metadata
                if not is_valid:
                    print(f'  Warning: DOI does not resolve: {doi}', file=sys.stderr)
                if i < len(papers) - 1:
                    time.sleep(0.2)
            else:
                print(f'Warning: paper {i+1} has no DOI; skipping validation', file=sys.stderr)
            validated.append({**paper, 'doi_valid': entry['valid'], 'crossref_metadata': entry['crossref_metadata']})
            log.append(entry)
        return validated, log

    def _check_crossref(self, doi: str) -> Tuple[bool, Optional[Dict]]:
        url = f'https://api.crossref.org/works/{doi}'
        try:
            response = self.session.get(url, timeout=15)
            if response.status_code == 200:
                message = response.json().get('message', {})
                return True, {
                    'title': message.get('title', [''])[0],
                    'year': self._extract_year(message),
                    'authors': self._format_authors(message.get('author', []))
                }
            return False, None
        except Exception as exc:
            print(f'CrossRef error for {doi}: {exc}', file=sys.stderr)
            return False, None

    def _extract_year(self, message: Dict) -> str:
        for key in ('published-print', 'published-online'):
            date_parts = message.get(key, {}).get('date-parts', [[]])
            if date_parts and date_parts[0]:
                return str(date_parts[0][0])
        return ''

    def _format_authors(self, authors: List[Dict]) -> str:
        if not authors:
            return ''
        parts = []
        for author in authors[:3]:
            family = author.get('family', '')
            given = author.get('given', '')
            if family:
                parts.append(f'{family}, {given}' if given else family)
        if len(authors) > 3:
            parts.append('et al.')
        return ', '.join(parts)

    def _first_author(self, paper: Dict) -> str:
        authors = paper.get('authors') or []
        if isinstance(authors, str):
            authors = [a.strip() for a in authors.replace(' and ', ',').split(',')]
        if authors:
            name = authors[0]
            if ' ' in name:
                return name.split()[-1]
            return name
        return 'Author'

    def _cite(self, paper: Dict, index: int, style: str) -> str:
        author = self._first_author(paper)
        year = paper.get('year') or 'n.d.'
        if style in ('apa', 'author-year'):
            return f'({author} et al., {year})'
        return f'[{index}]'

    def write_paragraph(self, topic: str, papers: List[Dict], style: str = 'numeric', max_words: int = 250) -> Dict:
        """Generate a source-anchored paragraph and supporting metadata."""
        valid_papers = [p for p in papers if p.get('doi_valid') or not p.get('doi')]
        if not valid_papers:
            valid_papers = papers

        sentences = []
        for idx, paper in enumerate(valid_papers[:8], start=1):
            finding = paper.get('finding') or paper.get('summary') or paper.get('abstract', '')
            if not finding:
                finding = f"reported findings related to {topic}."
            citation = self._cite(paper, idx, style)
            author = self._first_author(paper)
            year = paper.get('year') or 'n.d.'
            sentences.append(
                f"{author} et al. {citation} {finding.strip()}"
            )

        if sentences:
            paragraph = f"{topic}. " + ' '.join(sentences)
        else:
            paragraph = f"{topic}. [No papers provided; add source-anchored sentences here.]"

        words = paragraph.split()
        if len(words) > max_words:
            paragraph = ' '.join(words[:max_words]) + ' ...'

        return {
            'topic': topic,
            'paragraph': paragraph,
            'sources': valid_papers,
            'style': style,
            'word_count': len(paragraph.split())
        }

    def to_markdown(self, result: Dict, validation_log: List[Dict]) -> str:
        today = datetime.now().strftime('%Y-%m-%d')
        lines = [
            '---',
            f'title: "{result["topic"]}"',
            'research_question: ""',
            'target_journal: ""',
            'stage: "manuscript"',
            'agent_skills_used:',
            '  - "scientific-manuscript"',
            'generated_by: "scientific-manuscript"',
            f'date: "{today}"',
            'version: "1.0"',
            'status: "draft"',
            '---',
            '',
            f'# {result["topic"]}',
            '',
            result['paragraph'],
            '',
            '## Sources',
            ''
        ]
        for idx, paper in enumerate(result['sources'], start=1):
            doi = paper.get('doi')
            doi_text = f', DOI: {doi}' if doi else ''
            valid_text = 'validated' if paper.get('doi_valid') else 'not validated'
            lines.append(
                f'{idx}. {paper.get("title", "Untitled")} ({paper.get("year", "n.d.")}){doi_text} [{valid_text}]'
            )
        lines.extend([
            '',
            '## Validation Log',
            ''
        ])
        for entry in validation_log:
            status = 'valid' if entry['valid'] else 'invalid/missing'
            lines.append(f'- {entry.get("doi") or "no DOI"}: {status}')
        return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(
        description='Write a citation-grounded paragraph from retrieved papers.',
        epilog='Example: python citation_grounded_writer.py "CRISPR therapies for sickle cell disease" --papers papers.json -o paragraph.md'
    )
    parser.add_argument('topic', help='Topic or section prompt')
    parser.add_argument('--papers', help='JSON file with a list of paper objects')
    parser.add_argument('--query', help='Search query (uses OpenAlex if --papers not given)')
    parser.add_argument('--limit', type=int, default=10, help='Maximum papers to retrieve from OpenAlex (default: 10)')
    parser.add_argument('--style', choices=['numeric', 'apa', 'author-year'], default='numeric',
                        help='In-text citation style (default: numeric)')
    parser.add_argument('--max-words', type=int, default=250, help='Maximum paragraph length (default: 250)')
    parser.add_argument('-o', '--output', help='Output file (default: stdout)')
    parser.add_argument('--format', choices=['markdown', 'json'], default='markdown', help='Output format (default: markdown)')

    args = parser.parse_args()

    writer = CitationGroundedWriter()

    if args.papers:
        papers = writer.load_papers(args.papers)
    elif args.query:
        papers = writer.search_openalex(args.query, limit=args.limit)
    else:
        print('Error: provide either --papers or --query', file=sys.stderr)
        sys.exit(1)

    if not papers:
        print('Error: no papers available', file=sys.stderr)
        sys.exit(1)

    validated, log = writer.validate_dois(papers)
    result = writer.write_paragraph(args.topic, validated, style=args.style, max_words=args.max_words)

    if args.format == 'json':
        output = json.dumps({
            'result': result,
            'validation_log': log
        }, indent=2, ensure_ascii=False)
    else:
        output = writer.to_markdown(result, log)

    if args.output:
        try:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(output)
            print(f'Wrote output to {args.output}', file=sys.stderr)
        except Exception as exc:
            print(f'Error writing output: {exc}', file=sys.stderr)
            sys.exit(1)
    else:
        print(output)


if __name__ == '__main__':
    main()
