#!/usr/bin/env python3
"""
Response Letter Generator
Parse reviewer/editor comments and produce an itemized response letter with
page/line placeholders and a change summary.
"""

import argparse
import json
import re
import sys
from datetime import datetime
from typing import Dict, List, Optional


class ResponseLetterGenerator:
    """Generate itemized response letters."""

    def __init__(self):
        pass

    def read_file(self, path: str) -> str:
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as exc:
            print(f'Error reading file {path}: {exc}', file=sys.stderr)
            sys.exit(1)

    def parse_comments(self, text: str) -> List[Dict]:
        """
        Split review text into comments.

        Supports patterns like:
        Reviewer 1:
        Comment 1: ...
        1. ...
        """
        comments = []

        # Pattern A: "Reviewer N:" followed by numbered comments
        reviewer_blocks = re.split(r'\n(?=Reviewer\s+\d+\s*:|R\d+\s*:|Editor\s*:|Comments?)', text, flags=re.IGNORECASE)
        for block in reviewer_blocks:
            if not block.strip():
                continue
            reviewer_match = re.match(r'(Reviewer\s+\d+|R\d+|Editor)\s*:', block, re.IGNORECASE)
            reviewer = reviewer_match.group(1) if reviewer_match else 'Reviewer'

            # Find numbered comments within block
            numbered = re.findall(
                r'(?:^|\n)\s*(?:Comment\s*)?(\d+)[\.:\)]\s*(.*?)(?=\n\s*(?:Comment\s*)?\d+[\.:\)]|\Z)',
                block, re.DOTALL | re.IGNORECASE
            )
            if numbered:
                for num, body in numbered:
                    comments.append({
                        'reviewer': reviewer,
                        'number': int(num),
                        'text': ' '.join(body.split())
                    })
            else:
                # Treat entire block as one comment if it contains substantive text
                body = re.sub(r'^Reviewer\s+\d+\s*:', '', block, flags=re.IGNORECASE).strip()
                if len(body.split()) > 5:
                    comments.append({
                        'reviewer': reviewer,
                        'number': 1,
                        'text': ' '.join(body.split())
                    })

        # Fallback: split by standalone numbered lines
        if not comments:
            for match in re.finditer(r'(?:^|\n)\s*(\d+)[\.:\)]\s*(.*?)(?=\n\s*\d+[\.:\)]|\Z)', text, re.DOTALL):
                comments.append({
                    'reviewer': 'Reviewer',
                    'number': int(match.group(1)),
                    'text': ' '.join(match.group(2).split())
                })

        # Deduplicate and sort
        seen = set()
        unique = []
        for c in comments:
            key = (c['reviewer'], c['number'], c['text'])
            if key not in seen:
                seen.add(key)
                unique.append(c)
        return sorted(unique, key=lambda x: (x['reviewer'], x['number']))

    def draft_response(self, comment: Dict) -> Dict:
        text = comment['text']
        lower = text.lower()

        if 'methods' in lower:
            change = 'Added details in the Methods section (page X, lines Y-Z).'
        elif 'data availability' in lower:
            change = 'Added a Data Availability statement (page X).'
        elif 'limitation' in lower:
            change = 'Expanded the Limitations paragraph in the Discussion (page X, lines Y-Z).'
        elif 'ethics' in lower or 'irb' in lower:
            change = 'Inserted the ethics/IRB approval statement in Methods (page X, lines Y-Z).'
        elif 'citation' in lower or 'reference' in lower:
            change = 'Added relevant citations and updated the reference list (page X).'
        elif 'figure' in lower:
            change = 'Revised Figure X and updated the legend (page X).'
        elif 'table' in lower:
            change = 'Revised Table X and updated the caption (page X).'
        else:
            change = 'Revised the relevant text (page X, lines Y-Z).'

        return {
            'reviewer': comment['reviewer'],
            'number': comment['number'],
            'comment': text,
            'response': 'Thank you for this comment. We have addressed it as described below.',
            'changes': change,
            'page_line_placeholder': 'page X, lines Y-Z'
        }

    def generate(self, review_text: str, manuscript_path: Optional[str] = None) -> Dict:
        comments = self.parse_comments(review_text)
        if not comments:
            print('Warning: no comments detected; outputting a template letter.', file=sys.stderr)
            comments = [{
                'reviewer': 'Reviewer',
                'number': 1,
                'text': '[Paste reviewer comment here.]'
            }]

        responses = [self.draft_response(c) for c in comments]
        return {
            'date': datetime.now().strftime('%Y-%m-%d'),
            'manuscript': manuscript_path or '',
            'comment_count': len(responses),
            'responses': responses
        }

    def to_markdown(self, letter: Dict) -> str:
        lines = [
            '---',
            'title: "Response to Reviewers"',
            'research_question: ""',
            'target_journal: ""',
            'stage: "manuscript"',
            'agent_skills_used:',
            '  - "scientific-manuscript"',
            '  - "scientific-peer-review"',
            'generated_by: "scientific-manuscript"',
            f'date: "{letter["date"]}"',
            'version: "1.0"',
            'status: "draft"',
            '---',
            '',
            '# Response to Reviewers',
            '',
            f'Dear Editor,',
            '',
            'We thank the reviewers for their constructive comments. Below we provide point-by-point responses and describe the corresponding changes in the manuscript.',
            ''
        ]

        current_reviewer = None
        for item in letter['responses']:
            if item['reviewer'] != current_reviewer:
                lines.extend(['', f'## {item["reviewer"]}', ''])
                current_reviewer = item['reviewer']
            lines.extend([
                f"### Comment {item['number']}",
                '',
                item['comment'],
                '',
                '**Response:**',
                '',
                item['response'],
                '',
                '**Changes:**',
                '',
                f"{item['changes']} ({item['page_line_placeholder']}).",
                ''
            ])

        lines.extend([
            '',
            '---',
            '',
            'We hope these revisions satisfactorily address the comments and improve the manuscript.',
            '',
            'Sincerely,',
            '',
            '[Corresponding author signature]'
        ])
        return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(
        description='Generate an itemized response letter from reviewer comments.',
        epilog='Example: python response_letter.py reviews.txt --manuscript manuscript.md -o response_letter.md'
    )
    parser.add_argument('reviews', help='Text file with reviewer/editor comments')
    parser.add_argument('--manuscript', help='Original manuscript file (for context)')
    parser.add_argument('-o', '--output', help='Output file (default: stdout)')
    parser.add_argument('--format', choices=['markdown', 'json'], default='markdown', help='Output format (default: markdown)')

    args = parser.parse_args()

    review_text = ResponseLetterGenerator().read_file(args.reviews)
    letter = ResponseLetterGenerator().generate(review_text, manuscript_path=args.manuscript)

    if args.format == 'json':
        output = json.dumps(letter, indent=2, ensure_ascii=False)
    else:
        output = ResponseLetterGenerator().to_markdown(letter)

    if args.output:
        try:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(output)
            print(f'Wrote response letter to {args.output}', file=sys.stderr)
        except Exception as exc:
            print(f'Error writing output: {exc}', file=sys.stderr)
            sys.exit(1)
    else:
        print(output)


if __name__ == '__main__':
    main()
