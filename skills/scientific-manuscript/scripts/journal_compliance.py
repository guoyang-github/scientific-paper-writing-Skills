#!/usr/bin/env python3
"""
Journal Compliance Checker
Check a manuscript against journal-specific constraints and generate a
pre-submission checklist.
"""

import argparse
import json
import os
import re
import sys
from datetime import datetime
from typing import Dict, List, Optional


JOURNAL_RULES = {
    'nature': {
        'word_limit': 3000,
        'max_figures': 8,
        'max_tables': 6,
        'max_references': 50,
        'abstract_words': 150,
        'citation_style': 'Author-Year (superscript in some journals)'
    },
    'cell': {
        'word_limit': 7000,
        'max_figures': 7,
        'max_tables': 6,
        'max_references': 60,
        'abstract_words': 150,
        'citation_style': 'Author-Year'
    },
    'blood': {
        'word_limit': 4000,
        'max_figures': 7,
        'max_tables': 4,
        'max_references': 60,
        'abstract_words': 250,
        'citation_style': 'Vancouver (numbered)'
    },
    'science_china': {
        'word_limit': None,
        'max_figures': 6,
        'max_tables': 6,
        'max_references': 40,
        'abstract_words': 300,
        'citation_style': 'GB/T 7714'
    },
    'chinese_science_bulletin': {
        'word_limit': None,
        'max_figures': 6,
        'max_tables': 6,
        'max_references': 40,
        'abstract_words': 300,
        'citation_style': 'GB/T 7714'
    }
}


class JournalComplianceChecker:
    """Check manuscript compliance and produce a checklist."""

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

    def strip_frontmatter(self, text: str) -> str:
        if text.startswith('---'):
            parts = text.split('---', 2)
            if len(parts) >= 3:
                return parts[2]
        return text

    def count_words(self, text: str) -> int:
        return len(text.split())

    def count_citations(self, text: str) -> int:
        return len(set(re.findall(r'\[(\d+)\]', text)))

    def count_figures(self, text: str) -> int:
        return len(set(re.findall(r'\bFigure\s+(\d+)', text, re.IGNORECASE)))

    def count_tables(self, text: str) -> int:
        return len(set(re.findall(r'\bTable\s+(\d+)', text, re.IGNORECASE)))

    def detect_citation_style(self, text: str) -> str:
        if re.search(r'\(\w+\s+et\s+al\.\,\s*\d{4}\)', text):
            return 'Author-Year'
        if re.search(r'\[\d+\]', text):
            return 'Numeric / Vancouver / GB-T-7714 numeric'
        return 'Unknown'

    def load_guidelines(self, path: str) -> Dict:
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as exc:
            print(f'Error reading guidelines file: {exc}', file=sys.stderr)
            sys.exit(1)

    def check(self, text: str, rules: Dict) -> Dict:
        body = self.strip_frontmatter(text)

        # Abstract word count
        abstract_match = re.search(
            r'(?:^|\n)#+\s*(?:Abstract|摘要)\s*\n(.*?)(?=\n#+\s|\Z)',
            body, re.DOTALL | re.IGNORECASE
        )
        abstract_text = abstract_match.group(1).strip() if abstract_match else ''
        abstract_words = self.count_words(abstract_text)

        # Main text word count (rough: body minus references section)
        main_text = re.split(r'(?:^|\n)#+\s*(?:References|Bibliography|参考文献)\s*\n', body, flags=re.IGNORECASE)[0]
        main_words = self.count_words(main_text)

        figure_count = self.count_figures(body)
        table_count = self.count_tables(body)
        citation_count = self.count_citations(body)
        detected_style = self.detect_citation_style(body)

        checks = []

        word_limit = rules.get('word_limit')
        if word_limit:
            checks.append({
                'item': 'Main text word count',
                'value': main_words,
                'limit': word_limit,
                'passed': main_words <= word_limit,
                'note': f'{main_words} / {word_limit}'
            })

        abs_limit = rules.get('abstract_words')
        if abs_limit:
            checks.append({
                'item': 'Abstract word count',
                'value': abstract_words,
                'limit': abs_limit,
                'passed': abstract_words <= abs_limit,
                'note': f'{abstract_words} / {abs_limit}'
            })

        max_figures = rules.get('max_figures')
        if max_figures:
            checks.append({
                'item': 'Figure count',
                'value': figure_count,
                'limit': max_figures,
                'passed': figure_count <= max_figures,
                'note': f'{figure_count} / {max_figures}'
            })

        max_tables = rules.get('max_tables')
        if max_tables:
            checks.append({
                'item': 'Table count',
                'value': table_count,
                'limit': max_tables,
                'passed': table_count <= max_tables,
                'note': f'{table_count} / {max_tables}'
            })

        max_refs = rules.get('max_references')
        if max_refs:
            checks.append({
                'item': 'Reference count',
                'value': citation_count,
                'limit': max_refs,
                'passed': citation_count <= max_refs,
                'note': f'{citation_count} / {max_refs}'
            })

        expected_style = rules.get('citation_style', '')
        detected_lower = detected_style.lower()
        expected_tokens = [t for t in re.split(r'[^a-z0-9]+', expected_style.lower()) if t]
        style_passed = not expected_style or any(token in detected_lower for token in expected_tokens)
        checks.append({
            'item': 'Citation style',
            'value': detected_style,
            'limit': expected_style,
            'passed': style_passed,
            'note': f'Detected: {detected_style}; Expected: {expected_style}'
        })

        return {
            'main_word_count': main_words,
            'abstract_word_count': abstract_words,
            'figure_count': figure_count,
            'table_count': table_count,
            'reference_count': citation_count,
            'detected_citation_style': detected_style,
            'checks': checks
        }

    def to_markdown(self, result: Dict, journal: str, manuscript: str) -> str:
        today = datetime.now().strftime('%Y-%m-%d')
        passed = sum(1 for c in result['checks'] if c['passed'])
        total = len(result['checks'])

        lines = [
            '---',
            f'title: "Pre-submission Checklist: {journal.title()}"',
            'research_question: ""',
            f'target_journal: "{journal}"',
            'stage: "manuscript"',
            'agent_skills_used:',
            '  - "scientific-manuscript"',
            'generated_by: "scientific-manuscript"',
            f'date: "{today}"',
            'version: "1.0"',
            'status: "draft"',
            '---',
            '',
            f'# Pre-submission Checklist: {journal.title()}',
            '',
            f'**Manuscript:** {manuscript}  ',
            f'**Checks passed:** {passed}/{total}',
            '',
            '## Automated Checks',
            '',
            '| Item | Value | Limit | Status |',
            '|------|-------|-------|--------|'
        ]
        for check in result['checks']:
            status = 'PASS' if check['passed'] else 'FAIL'
            lines.append(
                f'| {check["item"]} | {check["value"]} | {check["limit"]} | {status} |'
            )
        lines.extend([
            '',
            '## Manual Checklist',
            '',
            '- [ ] Author list and affiliations are correct and match the submission system.',
            '- [ ] Competing interests / disclosures are included.',
            '- [ ] Funding statement is included.',
            '- [ ] Data and code availability statements are included.',
            '- [ ] Ethics / IRB approval and consent are documented.',
            '- [ ] All figures are at least 300 dpi and readable in grayscale.',
            '- [ ] Figure legends and table captions are complete.',
            '- [ ] Supplementary materials are uploaded and referenced.',
            '- [ ] Cover letter, highlights, and graphical abstract are ready.',
            '- [ ] References follow the target journal style.'
        ])
        return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(
        description='Check manuscript compliance against journal rules.',
        epilog='Example: python journal_compliance.py manuscript.md --journal nature -o checklist.md'
    )
    parser.add_argument('manuscript', help='Manuscript Markdown file')
    parser.add_argument('--journal', choices=list(JOURNAL_RULES.keys()), help='Target journal preset')
    parser.add_argument('--guidelines', help='Custom JSON guidelines file (overrides --journal)')
    parser.add_argument('-o', '--output', help='Output file (default: stdout)')
    parser.add_argument('--format', choices=['markdown', 'json'], default='markdown', help='Output format (default: markdown)')

    args = parser.parse_args()

    text = JournalComplianceChecker().read_file(args.manuscript)
    frontmatter = JournalComplianceChecker().parse_frontmatter(text)

    if args.guidelines:
        rules = JournalComplianceChecker().load_guidelines(args.guidelines)
        journal = frontmatter.get('target_journal', 'custom')
    elif args.journal:
        rules = JOURNAL_RULES[args.journal]
        journal = args.journal
    else:
        print('Error: provide either --journal or --guidelines', file=sys.stderr)
        sys.exit(1)

    result = JournalComplianceChecker().check(text, rules)

    if args.format == 'json':
        output = json.dumps(result, indent=2, ensure_ascii=False)
    else:
        output = JournalComplianceChecker().to_markdown(result, journal, args.manuscript)

    if args.output:
        try:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(output)
            print(f'Wrote checklist to {args.output}', file=sys.stderr)
        except Exception as exc:
            print(f'Error writing output: {exc}', file=sys.stderr)
            sys.exit(1)
    else:
        print(output)


if __name__ == '__main__':
    main()
