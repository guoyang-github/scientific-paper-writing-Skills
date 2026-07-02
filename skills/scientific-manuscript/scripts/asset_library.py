#!/usr/bin/env python3
"""
Asset Library
Read example papers and the author's historical manuscripts, extract style
fragments and basic writing statistics to support imitation and consistency.
"""

import argparse
import json
import os
import re
import sys
from collections import Counter
from datetime import datetime
from typing import Dict, List, Optional


class AssetLibrary:
    """Extract style fragments and statistics from manuscript collections."""

    def __init__(self, exemplars_dir: Optional[str], author_dir: Optional[str]):
        self.exemplars_dir = exemplars_dir
        self.author_dir = author_dir

    def collect_files(self, directory: Optional[str]) -> List[str]:
        if not directory or not os.path.isdir(directory):
            return []
        files = []
        for root, _, filenames in os.walk(directory):
            for name in filenames:
                if name.lower().endswith(('.md', '.txt')):
                    files.append(os.path.join(root, name))
        return files

    def read_text(self, path: str) -> str:
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as exc:
            print(f'Warning: could not read {path}: {exc}', file=sys.stderr)
            return ''

    def strip_frontmatter(self, text: str) -> str:
        if text.startswith('---'):
            parts = text.split('---', 2)
            if len(parts) >= 3:
                return parts[2]
        return text

    def extract_sections(self, text: str) -> List[Dict]:
        """Extract sections by Markdown headings."""
        body = self.strip_frontmatter(text)
        pattern = re.compile(r'^(#{1,4})\s+(.*?)\s*$', re.MULTILINE)
        matches = list(pattern.finditer(body))
        sections = []
        for i, match in enumerate(matches):
            level = len(match.group(1))
            title = match.group(2).strip()
            start = match.end()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
            content = body[start:end].strip()
            sections.append({
                'level': level,
                'title': title,
                'content': content,
                'word_count': len(content.split())
            })
        return sections

    def extract_fragments(self, text: str, section_filter: Optional[str] = None) -> List[Dict]:
        """Extract opening sentences and transition phrases as style fragments."""
        sections = self.extract_sections(text)
        fragments = []
        for sec in sections:
            if section_filter and section_filter.lower() not in sec['title'].lower():
                continue
            content = sec['content']
            sentences = re.split(r'(?<=[.!?])\s+', content)
            for sentence in sentences[:3]:
                sentence = sentence.strip()
                if len(sentence.split()) >= 4:
                    fragments.append({
                        'section': sec['title'],
                        'type': 'opening' if sentence == sentences[0].strip() else 'transition',
                        'text': sentence
                    })
                    break
        return fragments

    def analyze_file(self, path: str, section_filter: Optional[str] = None) -> Dict:
        text = self.read_text(path)
        body = self.strip_frontmatter(text)
        words = body.split()
        sentences = re.split(r'(?<=[.!?])\s+', body)
        sentences = [s for s in sentences if s.strip()]

        avg_sentence_length = round(len(words) / max(len(sentences), 1), 1)
        common_words = Counter(w.lower() for w in words if len(w) > 5).most_common(10)

        return {
            'path': path,
            'word_count': len(words),
            'sentence_count': len(sentences),
            'average_sentence_length': avg_sentence_length,
            'top_words': common_words,
            'sections': [s['title'] for s in self.extract_sections(text)],
            'fragments': self.extract_fragments(text, section_filter=section_filter)
        }

    def build_library(self, section_filter: Optional[str] = None) -> Dict:
        exemplar_files = self.collect_files(self.exemplars_dir)
        author_files = self.collect_files(self.author_dir)

        exemplars = [self.analyze_file(p, section_filter) for p in exemplar_files]
        author_history = [self.analyze_file(p, section_filter) for p in author_files]

        all_files = exemplar_files + author_files
        if all_files:
            total_words = sum(self.analyze_file(p, section_filter)['word_count'] for p in all_files)
            avg_sentence = sum(self.analyze_file(p, section_filter)['average_sentence_length'] for p in all_files) / len(all_files)
        else:
            total_words = 0
            avg_sentence = 0

        return {
            'exemplars': exemplars,
            'author_history': author_history,
            'summary': {
                'exemplar_count': len(exemplars),
                'author_count': len(author_history),
                'total_word_count': total_words,
                'average_sentence_length': round(avg_sentence, 1)
            }
        }

    def to_markdown(self, library: Dict) -> str:
        today = datetime.now().strftime('%Y-%m-%d')
        lines = [
            '---',
            'title: "Manuscript Asset Library"',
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
            '# Manuscript Asset Library',
            '',
            '## Summary',
            '',
            f'- Exemplars indexed: {library["summary"]["exemplar_count"]}',
            f'- Author history indexed: {library["summary"]["author_count"]}',
            f'- Total words indexed: {library["summary"]["total_word_count"]}',
            f'- Average sentence length: {library["summary"]["average_sentence_length"]} words',
            '',
            '## Exemplar Style Fragments',
            ''
        ]
        for ex in library['exemplars']:
            lines.append(f'### {os.path.basename(ex["path"])}')
            lines.append(f'- Word count: {ex["word_count"]}, Avg sentence: {ex["average_sentence_length"]}')
            lines.append('- Sections: ' + ', '.join(ex['sections'][:6]) + ('...' if len(ex['sections']) > 6 else ''))
            for frag in ex['fragments'][:3]:
                lines.append(f'  - *{frag["section"]}* ({frag["type"]}): `{frag["text"]}`')
            lines.append('')

        lines.extend([
            '## Author History Style Fragments',
            ''
        ])
        for ah in library['author_history']:
            lines.append(f'### {os.path.basename(ah["path"])}')
            lines.append(f'- Word count: {ah["word_count"]}, Avg sentence: {ah["average_sentence_length"]}')
            for frag in ah['fragments'][:3]:
                lines.append(f'  - *{frag["section"]}* ({frag["type"]}): `{frag["text"]}`')
            lines.append('')

        if not library['exemplars'] and not library['author_history']:
            lines.append('_No exemplar or author-history files found. Add `.md` or `.txt` files to the configured directories._')
        return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(
        description='Build a library of style fragments from exemplar and author manuscripts.',
        epilog='Example: python asset_library.py --exemplars-dir assets/exemplars --author-dir assets/author_history -o asset_library.md'
    )
    parser.add_argument('--exemplars-dir', default='assets/exemplars',
                        help='Directory containing example papers (default: assets/exemplars)')
    parser.add_argument('--author-dir', default='assets/author_history',
                        help='Directory containing author historical manuscripts (default: assets/author_history)')
    parser.add_argument('--section', help='Filter fragments by section name (e.g., Introduction)')
    parser.add_argument('-o', '--output', help='Output file (default: stdout)')
    parser.add_argument('--format', choices=['markdown', 'json'], default='markdown', help='Output format (default: markdown)')

    args = parser.parse_args()

    library = AssetLibrary(args.exemplars_dir, args.author_dir).build_library(section_filter=args.section)

    if args.format == 'json':
        output = json.dumps(library, indent=2, ensure_ascii=False)
    else:
        output = AssetLibrary(args.exemplars_dir, args.author_dir).to_markdown(library)

    if args.output:
        try:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(output)
            print(f'Wrote asset library to {args.output}', file=sys.stderr)
        except Exception as exc:
            print(f'Error writing output: {exc}', file=sys.stderr)
            sys.exit(1)
    else:
        print(output)


if __name__ == '__main__':
    main()
