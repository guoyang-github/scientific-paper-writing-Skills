#!/usr/bin/env python3
"""
Graphical Abstract Text Generator
Produce a textual description of a graphical abstract that can be handed to an
illustrator or external visualization skill.
"""

import argparse
import json
import re
import sys
from datetime import datetime
from typing import Dict, List, Optional


class GraphicalAbstractTextGenerator:
    """Generate a textual description of a graphical abstract."""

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

    def extract_summary(self, text: str) -> str:
        body = self.strip_frontmatter(text)
        abstract_match = re.search(
            r'(?:^|\n)#+\s*(?:Abstract|摘要)\s*\n(.*?)(?=\n#+\s|\Z)',
            body, re.DOTALL | re.IGNORECASE
        )
        if abstract_match:
            abstract = abstract_match.group(1).strip()
            sentences = re.split(r'(?<=[.!?])\s+', abstract)
            if sentences:
                return sentences[0].strip()
        return '[One-sentence summary of the study]'

    def generate(self, manuscript_path: Optional[str] = None, summary: Optional[str] = None,
                 panels: Optional[List[str]] = None) -> Dict:
        if manuscript_path:
            text = self.read_file(manuscript_path)
            frontmatter = self.parse_frontmatter(text)
            summary = summary or self.extract_summary(text)
            title = frontmatter.get('title', '[Study Title]')
            target_journal = frontmatter.get('target_journal', '')
        else:
            frontmatter = {}
            title = '[Study Title]'
            target_journal = ''
            summary = summary or '[One-sentence summary of the study]'

        default_panels = [
            'Panel A: Background / problem statement',
            'Panel B: Methods / model system',
            'Panel C: Key result / discovery',
            'Panel D: Implication / conclusion'
        ]
        panels = panels or default_panels

        return {
            'date': datetime.now().strftime('%Y-%m-%d'),
            'title': title,
            'target_journal': target_journal,
            'summary': summary,
            'panels': panels,
            'description': self._build_description(title, summary, panels)
        }

    def _build_description(self, title: str, summary: str, panels: List[str]) -> str:
        lines = [
            f'Graphical abstract for "{title}".',
            '',
            f'Central message: {summary}',
            '',
            'Visual layout: a single-page, landscape-oriented illustration with a clear reading flow from left to right.',
            '',
            'Panels:'
        ]
        for panel in panels:
            lines.append(f'- {panel}')
        lines.extend([
            '',
            'Style notes: use a clean, minimal color palette (2-3 main colors plus neutrals); label all arrows, cell types, and molecules; include a scale bar if applicable. Avoid jargon in panel labels.',
            '',
            'Output: deliver as vector PDF and high-resolution PNG (300 dpi minimum).'
        ])
        return '\n'.join(lines)

    def to_markdown(self, result: Dict) -> str:
        return '\n'.join([
            '---',
            f'title: "Graphical Abstract: {result["title"]}"',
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
            '# Graphical Abstract Brief',
            '',
            result['description']
        ])


def main():
    parser = argparse.ArgumentParser(
        description='Generate a textual brief for a graphical abstract.',
        epilog='Example: python graphical_abstract_text.py --manuscript manuscript.md --panel "Panel A: Setup" --panel "Panel B: Result" -o graphical_abstract.md'
    )
    parser.add_argument('--manuscript', help='Manuscript Markdown file')
    parser.add_argument('--summary', help='One-sentence summary of the study')
    parser.add_argument('--panel', action='append', help='Panel description (can be repeated)')
    parser.add_argument('-o', '--output', help='Output file (default: stdout)')
    parser.add_argument('--format', choices=['markdown', 'json'], default='markdown', help='Output format (default: markdown)')

    args = parser.parse_args()

    if not args.manuscript and not args.summary:
        print('Error: provide either --manuscript or --summary', file=sys.stderr)
        sys.exit(1)

    result = GraphicalAbstractTextGenerator().generate(
        manuscript_path=args.manuscript,
        summary=args.summary,
        panels=args.panel
    )

    if args.format == 'json':
        output = json.dumps(result, indent=2, ensure_ascii=False)
    else:
        output = GraphicalAbstractTextGenerator().to_markdown(result)

    if args.output:
        try:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(output)
            print(f'Wrote graphical abstract brief to {args.output}', file=sys.stderr)
        except Exception as exc:
            print(f'Error writing output: {exc}', file=sys.stderr)
            sys.exit(1)
    else:
        print(output)


if __name__ == '__main__':
    main()
