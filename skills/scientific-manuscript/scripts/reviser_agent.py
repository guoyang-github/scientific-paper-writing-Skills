#!/usr/bin/env python3
"""
Reviser Agent
Take a manuscript and a structured review (from reviewer_agent.py) and produce
a revision plan plus a revised manuscript draft with inline placeholders.
"""

import argparse
import json
import re
import sys
from datetime import datetime
from typing import Dict, List, Optional


class ReviserAgent:
    """Generate a revision plan and revised manuscript draft."""

    def __init__(self):
        pass

    def read_file(self, path: str) -> str:
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as exc:
            print(f'Error reading file {path}: {exc}', file=sys.stderr)
            sys.exit(1)

    def parse_review(self, path: str) -> Dict:
        """Load review from JSON or extract structure from Markdown."""
        if path.endswith('.json'):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as exc:
                print(f'Error parsing JSON review: {exc}', file=sys.stderr)
                sys.exit(1)

        text = self.read_file(path)
        review = {
            'overall_score': 0,
            'recommendation': 'Major revisions',
            'major_comments': self._extract_list(text, 'Major Comments'),
            'minor_comments': self._extract_list(text, 'Minor Comments'),
            'strengths': self._extract_list(text, 'Strengths'),
            'weaknesses': self._extract_list(text, 'Weaknesses'),
            'dimensions': []
        }
        return review

    def _extract_list(self, text: str, heading: str) -> List[str]:
        pattern = rf'^##\s*{re.escape(heading)}\s*\n(.*?)(?=^##|\Z)'
        match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE | re.DOTALL)
        if not match:
            return []
        section = match.group(1)
        items = []
        for line in section.splitlines():
            line = line.strip()
            if not line:
                continue
            # Numbered or bullet list
            cleaned = re.sub(r'^(\d+\.|[\-\*])\s+', '', line)
            if cleaned:
                items.append(cleaned)
        return items

    def build_revision_plan(self, review: Dict) -> List[Dict]:
        """Map comments to concrete revision actions."""
        plan = []
        for i, comment in enumerate(review.get('major_comments', []), start=1):
            plan.append({
                'priority': 'major',
                'id': f'M{i}',
                'comment': comment,
                'action': self._suggest_action(comment),
                'target_section': self._guess_section(comment)
            })
        for i, comment in enumerate(review.get('minor_comments', []), start=1):
            plan.append({
                'priority': 'minor',
                'id': f'm{i}',
                'comment': comment,
                'action': self._suggest_action(comment),
                'target_section': self._guess_section(comment)
            })
        return plan

    def _suggest_action(self, comment: str) -> str:
        lower = comment.lower()
        if 'methods' in lower or 'reproducib' in lower:
            return 'Expand Methods with protocols, parameters, and code/data availability.'
        if 'data availability' in lower:
            return 'Add a Data Availability statement after the Methods or at the end of the manuscript.'
        if 'limitation' in lower:
            return 'Add or strengthen the Limitations section in the Discussion.'
        if 'ethics' in lower or 'irb' in lower:
            return 'Insert ethics/IRB approval and consent statement in Methods.'
        if 'effect size' in lower or 'confidence interval' in lower:
            return 'Report effect sizes and 95% CIs for all key analyses.'
        if 'citation' in lower or 'literature' in lower:
            return 'Cite additional primary literature in Introduction and Discussion.'
        return 'Address the comment with a targeted revision and note the page/line.'

    def _guess_section(self, comment: str) -> str:
        lower = comment.lower()
        if 'methods' in lower or 'protocol' in lower or 'reproducib' in lower:
            return 'Methods'
        if 'result' in lower:
            return 'Results'
        if 'discussion' in lower or 'limitation' in lower:
            return 'Discussion'
        if 'introduction' in lower or 'citation' in lower or 'literature' in lower:
            return 'Introduction'
        if 'abstract' in lower:
            return 'Abstract'
        if 'ethics' in lower or 'irb' in lower:
            return 'Methods'
        return 'TBD'

    def revise(self, manuscript_text: str, review: Dict) -> Dict:
        """Create a revised manuscript with inline revision notes."""
        plan = self.build_revision_plan(review)
        revision_notes = []
        for item in plan:
            revision_notes.append(
                f"<!-- REVISION NOTE [{item['id']}] ({item['priority'].upper()}): {item['comment']} "
                f"-> Action: {item['action']} (target: {item['target_section']}) -->"
            )

        # Insert a revision notes block after the frontmatter if present
        if manuscript_text.startswith('---'):
            parts = manuscript_text.split('---', 2)
            if len(parts) >= 3:
                revised = (
                    f"{parts[0]}---{parts[1]}---\n"
                    f"\n## Revision Notes\n\n"
                    + '\n\n'.join(f'- {note}' for note in revision_notes) + '\n'
                    + parts[2]
                )
            else:
                revised = manuscript_text
        else:
            revised = '\n\n'.join(revision_notes) + '\n\n' + manuscript_text

        return {
            'plan': plan,
            'revised_manuscript': revised,
            'recommendation': review.get('recommendation', 'Revise'),
            'comment_count': len(plan),
            'major_count': len([p for p in plan if p['priority'] == 'major']),
            'minor_count': len([p for p in plan if p['priority'] == 'minor'])
        }

    def to_markdown(self, revision: Dict, original_path: str) -> str:
        today = datetime.now().strftime('%Y-%m-%d')
        lines = [
            '---',
            f'title: "Revised Draft: {original_path}"',
            'research_question: ""',
            'target_journal: ""',
            'stage: "manuscript"',
            'agent_skills_used:',
            '  - "scientific-manuscript"',
            '  - "scientific-peer-review"',
            'generated_by: "scientific-manuscript"',
            f'date: "{today}"',
            'version: "1.1"',
            'status: "draft"',
            '---',
            '',
            f'# Revision Plan for {original_path}',
            '',
            f'**Recommendation:** {revision["recommendation"]}  ',
            f'**Major comments:** {revision["major_count"]}  ',
            f'**Minor comments:** {revision["minor_count"]}',
            '',
            '## Action Items',
            ''
        ]
        for item in revision['plan']:
            lines.append(
                f'- **[{item["id"]}]** ({item["priority"].upper()}) {item["action"]} '
                f'(target: {item["target_section"]})'
            )
        lines.extend([
            '',
            '## Revised Manuscript',
            '',
            revision['revised_manuscript']
        ])
        return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(
        description='Generate a revision plan and revised manuscript draft from a review.',
        epilog='Example: python reviser_agent.py manuscript.md --review review_report.json -o revised.md'
    )
    parser.add_argument('manuscript', help='Original manuscript Markdown file')
    parser.add_argument('--review', required=True, help='Review report (Markdown or JSON)')
    parser.add_argument('-o', '--output', help='Output file (default: stdout)')
    parser.add_argument('--format', choices=['markdown', 'json'], default='markdown', help='Output format (default: markdown)')

    args = parser.parse_args()

    agent = ReviserAgent()
    manuscript_text = agent.read_file(args.manuscript)
    review = agent.parse_review(args.review)
    revision = agent.revise(manuscript_text, review)

    if args.format == 'json':
        output = json.dumps(revision, indent=2, ensure_ascii=False)
    else:
        output = agent.to_markdown(revision, args.manuscript)

    if args.output:
        try:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(output)
            print(f'Wrote revised draft to {args.output}', file=sys.stderr)
        except Exception as exc:
            print(f'Error writing output: {exc}', file=sys.stderr)
            sys.exit(1)
    else:
        print(output)


if __name__ == '__main__':
    main()
