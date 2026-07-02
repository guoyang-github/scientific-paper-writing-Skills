#!/usr/bin/env python3
"""
Highlights Generator
Generate 3-5 bullet-point highlights from a manuscript or a list of findings.
"""

import argparse
import json
import re
import sys
from datetime import datetime
from typing import Dict, List, Optional


class HighlightsGenerator:
    """Generate concise manuscript highlights."""

    def __init__(self):
        pass

    def read_file(self, path: str) -> str:
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as exc:
            print(f'Error reading file: {exc}', file=sys.stderr)
            sys.exit(1)

    def parse_frontmatter(self, text: str) -> Dict:
        frontmatter = {}
        if text.startswith('---'):
            parts = text.split('---', 2)
            if len(parts) >= 3:
                for line in parts[1].splitlines():
                    if ':' in line:
                        key, value = line.split(':', 1)
                        frontmatter[key.strip()] = value.strip().strip('"')
        return frontmatter

    def strip_frontmatter(self, text: str) -> str:
        if text.startswith('---'):
            parts = text.split('---', 2)
            if len(parts) >= 3:
                return parts[2]
        return text

    def extract_findings(self, text: str) -> List[str]:
        body = self.strip_frontmatter(text)
        findings = []

        # Try to pull key findings from Results section
        results_match = re.search(
            r'(?:^|\n)#+\s*(?:Results|结果)\s*\n(.*?)(?=\n#+\s|\Z)',
            body, re.DOTALL | re.IGNORECASE
        )
        if results_match:
            section = results_match.group(1)
            # Split into paragraphs
            paragraphs = [p.strip() for p in section.split('\n\n') if p.strip()]
            for p in paragraphs[:5]:
                # First sentence of each paragraph
                sentences = re.split(r'(?<=[.!?])\s+', p)
                if sentences:
                    first = sentences[0].strip()
                    if len(first.split()) >= 5:
                        findings.append(first)

        # Fallback: abstract sentences
        if not findings:
            abstract_match = re.search(
                r'(?:^|\n)#+\s*(?:Abstract|摘要)\s*\n(.*?)(?=\n#+\s|\Z)',
                body, re.DOTALL | re.IGNORECASE
            )
            if abstract_match:
                abstract = abstract_match.group(1).strip()
                sentences = re.split(r'(?<=[.!?])\s+', abstract)
                findings = [s.strip() for s in sentences if len(s.strip().split()) >= 5]

        return findings

    def generate(self, manuscript_path: Optional[str] = None, bullets: Optional[List[str]] = None,
                 count: int = 3) -> Dict:
        if manuscript_path:
            text = self.read_file(manuscript_path)
            frontmatter = self.parse_frontmatter(text)
            findings = self.extract_findings(text)
        elif bullets:
            text = ''
            frontmatter = {}
            findings = bullets
        else:
            print('Error: provide either --manuscript or --bullet', file=sys.stderr)
            sys.exit(1)

        highlights = []
        for finding in findings[:max(count, 3)]:
            # Truncate to ~25 words
            words = finding.split()
            if len(words) > 25:
                finding = ' '.join(words[:25]) + '...'
            highlights.append(finding)

        while len(highlights) < count:
            highlights.append('[Add a concise highlight here]')

        return {
            'date': datetime.now().strftime('%Y-%m-%d'),
            'manuscript': manuscript_path or '',
            'count': count,
            'highlights': highlights,
            'target_journal': frontmatter.get('target_journal', '')
        }

    def to_markdown(self, result: Dict) -> str:
        lines = [
            '---',
            'title: "Highlights"',
            'research_question: ""',
            f'target_journal: "{result["target_journal"]}"',
            'stage: "manuscript"',
            'agent_skills_used:',
            '  - "scientific-manuscript"',
            'generated_by: "scientific-manuscript"',
            f'date: "{result["date"]}"',
            'version: "1.0"',
            'status: "draft"',
            '---',
            '',
            '# Highlights',
            ''
        ]
        for item in result['highlights']:
            lines.append(f'- {item}')
        return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(
        description='Generate manuscript highlights.',
        epilog='Example: python highlights.py --manuscript manuscript.md --count 4 -o highlights.md'
    )
    parser.add_argument('--manuscript', help='Manuscript Markdown file')
    parser.add_argument('--bullet', action='append', help='Key finding bullet (can be repeated)')
    parser.add_argument('--count', type=int, default=3, help='Number of highlights (default: 3)')
    parser.add_argument('-o', '--output', help='Output file (default: stdout)')
    parser.add_argument('--format', choices=['markdown', 'json'], default='markdown', help='Output format (default: markdown)')

    args = parser.parse_args()

    result = HighlightsGenerator().generate(
        manuscript_path=args.manuscript,
        bullets=args.bullet,
        count=args.count
    )

    if args.format == 'json':
        output = json.dumps(result, indent=2, ensure_ascii=False)
    else:
        output = HighlightsGenerator().to_markdown(result)

    if args.output:
        try:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(output)
            print(f'Wrote highlights to {args.output}', file=sys.stderr)
        except Exception as exc:
            print(f'Error writing output: {exc}', file=sys.stderr)
            sys.exit(1)
    else:
        print(output)


if __name__ == '__main__':
    main()
