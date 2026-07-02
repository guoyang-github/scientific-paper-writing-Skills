#!/usr/bin/env python3
"""
Cover Letter Generator
Generate a journal submission cover letter from manuscript metadata.
"""

import argparse
import json
import re
import sys
from datetime import datetime
from typing import Dict, Optional


class CoverLetterGenerator:
    """Generate a cover letter for manuscript submission."""

    def __init__(self):
        pass

    def read_file(self, path: str) -> str:
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as exc:
            print(f'Error reading manuscript: {exc}', file=sys.stderr)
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

    def extract_title(self, text: str, frontmatter: Dict) -> str:
        if 'title' in frontmatter:
            return frontmatter['title']
        match = re.search(r'^#\s+(.+)$', text, re.MULTILINE)
        if match:
            return match.group(1).strip()
        return '[Manuscript Title]'

    def extract_first_sentence(self, text: str) -> str:
        body = self.strip_frontmatter(text)
        # Look for Abstract section
        abstract_match = re.search(
            r'(?:^|\n)#+\s*(?:Abstract|摘要)\s*\n(.*?)(?=\n#+\s|\Z)',
            body, re.DOTALL | re.IGNORECASE
        )
        if abstract_match:
            abstract = abstract_match.group(1).strip()
            sentences = re.split(r'(?<=[.!?])\s+', abstract)
            if sentences:
                return sentences[0].strip()
        return '[One-sentence summary of the manuscript]'

    def strip_frontmatter(self, text: str) -> str:
        if text.startswith('---'):
            parts = text.split('---', 2)
            if len(parts) >= 3:
                return parts[2]
        return text

    def generate(self, manuscript_path: Optional[str] = None, title: Optional[str] = None,
                 target_journal: Optional[str] = None, corresponding_author: Optional[str] = None,
                 contribution_statement: Optional[str] = None) -> Dict:
        frontmatter = {}
        manuscript_title = title
        summary = contribution_statement

        if manuscript_path:
            text = self.read_file(manuscript_path)
            frontmatter = self.parse_frontmatter(text)
            if not manuscript_title:
                manuscript_title = self.extract_title(text, frontmatter)
            if not summary:
                summary = self.extract_first_sentence(text)
            if not target_journal:
                target_journal = frontmatter.get('target_journal', '')

        manuscript_title = manuscript_title or '[Manuscript Title]'
        target_journal = target_journal or '[Target Journal]'
        summary = summary or '[One-sentence summary of the manuscript]'
        author = corresponding_author or '[Corresponding Author Name]'

        return {
            'date': datetime.now().strftime('%Y-%m-%d'),
            'target_journal': target_journal,
            'manuscript_title': manuscript_title,
            'corresponding_author': author,
            'summary': summary
        }

    def to_markdown(self, letter: Dict) -> str:
        return '\n'.join([
            '---',
            f'title: "Cover Letter: {letter["manuscript_title"]}"',
            'research_question: ""',
            f'target_journal: "{letter["target_journal"]}"',
            'stage: "manuscript"',
            'agent_skills_used:',
            '  - "scientific-manuscript"',
            'generated_by: "scientific-manuscript"',
            f'date: "{letter["date"]}"',
            'version: "1.0"',
            'status: "draft"',
            '---',
            '',
            f'Dear Editor-in-Chief, {letter["target_journal"]},',
            '',
            f'We wish to submit our manuscript entitled "{letter["manuscript_title"]}" for consideration for publication in {letter["target_journal"]}.',
            '',
            '**Summary of findings.**',
            '',
            letter['summary'],
            '',
            '**Significance.**',
            '',
            '[Explain why the work is timely and important, and why the readers of the journal will be interested.]',
            '',
            '**Fit for the journal.**',
            '',
            '[Explain how the study aligns with the scope of the journal and cite related articles from the journal if appropriate.]',
            '',
            '**Disclosures.**',
            '',
            'All authors have approved the manuscript and agree with its submission. The authors declare no competing interests. [Update as needed.]',
            '',
            'We appreciate your consideration of our work.',
            '',
            'Sincerely,',
            '',
            letter['corresponding_author'],
            '',
            '[Institutional affiliation]',
            '[Email address]'
        ])


def main():
    parser = argparse.ArgumentParser(
        description='Generate a journal submission cover letter.',
        epilog='Example: python cover_letter.py --manuscript manuscript.md --target-journal "Nature Medicine" -o cover_letter.md'
    )
    parser.add_argument('--manuscript', help='Manuscript Markdown file')
    parser.add_argument('--title', help='Manuscript title (overrides manuscript extraction)')
    parser.add_argument('--target-journal', help='Target journal name')
    parser.add_argument('--corresponding-author', help='Corresponding author name')
    parser.add_argument('--contribution-statement', help='One-sentence summary of the contribution')
    parser.add_argument('-o', '--output', help='Output file (default: stdout)')
    parser.add_argument('--format', choices=['markdown', 'json'], default='markdown', help='Output format (default: markdown)')

    args = parser.parse_args()

    if not args.manuscript and not args.title:
        print('Error: provide either --manuscript or --title', file=sys.stderr)
        sys.exit(1)

    letter = CoverLetterGenerator().generate(
        manuscript_path=args.manuscript,
        title=args.title,
        target_journal=args.target_journal,
        corresponding_author=args.corresponding_author,
        contribution_statement=args.contribution_statement
    )

    if args.format == 'json':
        output = json.dumps(letter, indent=2, ensure_ascii=False)
    else:
        output = CoverLetterGenerator().to_markdown(letter)

    if args.output:
        try:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(output)
            print(f'Wrote cover letter to {args.output}', file=sys.stderr)
        except Exception as exc:
            print(f'Error writing output: {exc}', file=sys.stderr)
            sys.exit(1)
    else:
        print(output)


if __name__ == '__main__':
    main()
