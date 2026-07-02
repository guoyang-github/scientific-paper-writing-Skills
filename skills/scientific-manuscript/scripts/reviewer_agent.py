#!/usr/bin/env python3
"""
Reviewer Agent
Simulate a structured peer review across five dimensions and produce scores,
strengths, weaknesses, and Major/Minor comments.
"""

import argparse
import json
import re
import sys
from datetime import datetime
from typing import Dict, List, Optional, Tuple


DEFAULT_DIMENSIONS = [
    {'id': 'significance', 'name': 'Significance', 'weight': 1.0},
    {'id': 'originality', 'name': 'Originality', 'weight': 1.0},
    {'id': 'methodology', 'name': 'Methodology', 'weight': 1.0},
    {'id': 'clarity', 'name': 'Clarity', 'weight': 1.0},
    {'id': 'reporting', 'name': 'Ethics / Reporting', 'weight': 1.0},
]


class ReviewerAgent:
    """Generate a structured peer review for a manuscript."""

    def __init__(self, dimensions: Optional[List[Dict]] = None):
        self.dimensions = dimensions or DEFAULT_DIMENSIONS

    def read_manuscript(self, path: str) -> Dict:
        """Read manuscript markdown and extract basic metadata."""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                text = f.read()
        except Exception as exc:
            print(f'Error reading manuscript: {exc}', file=sys.stderr)
            sys.exit(1)

        frontmatter = self._parse_frontmatter(text)
        body = self._strip_frontmatter(text)
        return {
            'path': path,
            'frontmatter': frontmatter,
            'body': body,
            'word_count': len(body.split()),
            'has_abstract': self._has_section(body, ['abstract', '摘要']),
            'has_methods': self._has_section(body, ['methods', 'materials and methods', '方法']),
            'has_results': self._has_section(body, ['results', '结果']),
            'has_discussion': self._has_section(body, ['discussion', '讨论']),
            'has_limitations': self._has_section(body, ['limitations', 'limitation', 'strengths and limitations']),
            'has_data_availability': 'data availability' in body.lower() or '数据可用性' in body,
            'has_ethics': 'irb' in body.lower() or 'ethics' in body.lower() or '伦理' in body,
            'figure_count': len(re.findall(r'\bFigure\s+\d+', body, re.IGNORECASE)),
            'table_count': len(re.findall(r'\bTable\s+\d+', body, re.IGNORECASE)),
            'citation_count': len(re.findall(r'\[\d+\]', body)),
            'stats_reported': bool(re.search(r'\bP\s*[<=>]\s*0\.\d+', body)),
            'effect_size_reported': bool(re.search(r'\b(OR|HR|RR| Cohen\'s d|MD|mean difference|95% CI)\b', body, re.IGNORECASE)),
        }

    def _parse_frontmatter(self, text: str) -> Dict:
        frontmatter = {}
        if text.startswith('---'):
            parts = text.split('---', 2)
            if len(parts) >= 3:
                for line in parts[1].splitlines():
                    if ':' in line:
                        key, value = line.split(':', 1)
                        frontmatter[key.strip()] = value.strip().strip('"')
        return frontmatter

    def _strip_frontmatter(self, text: str) -> str:
        if text.startswith('---'):
            parts = text.split('---', 2)
            if len(parts) >= 3:
                return parts[2]
        return text

    def _has_section(self, body: str, names: List[str]) -> bool:
        for name in names:
            if re.search(rf'^#+\s*{re.escape(name)}\s*$', body, re.IGNORECASE | re.MULTILINE):
                return True
        return False

    def review(self, manuscript: Dict, venue: Optional[str] = None) -> Dict:
        """Score each dimension and generate comments."""
        scores = {}
        comments = []
        strengths = []
        weaknesses = []

        # Significance
        significance_score = 6
        if manuscript['word_count'] > 3000:
            significance_score += 1
        if manuscript['has_discussion'] and manuscript['has_limitations']:
            significance_score += 1
        if manuscript['citation_count'] >= 15:
            significance_score += 1
        if not manuscript['has_abstract']:
            significance_score -= 1
            weaknesses.append('Abstract is missing or not detectable.')
        else:
            strengths.append('Abstract provides an overview of the study.')
        scores['significance'] = min(10, max(1, significance_score))

        # Originality
        originality_score = 6
        if manuscript['citation_count'] >= 25:
            originality_score += 1
        if manuscript['has_discussion']:
            originality_score += 1
        if manuscript['figure_count'] >= 3:
            originality_score += 1
        scores['originality'] = min(10, max(1, originality_score))

        # Methodology
        methodology_score = 5
        if manuscript['has_methods']:
            methodology_score += 2
            strengths.append('Methods section is present.')
        else:
            weaknesses.append('Methods section is missing or unclear.')
        if manuscript['stats_reported']:
            methodology_score += 1
            strengths.append('Statistical reporting is present.')
        else:
            weaknesses.append('Statistical details are sparse.')
        if manuscript['effect_size_reported']:
            methodology_score += 1
        if manuscript['has_data_availability']:
            methodology_score += 1
        scores['methodology'] = min(10, max(1, methodology_score))

        # Clarity
        clarity_score = 6
        if manuscript['word_count'] > 2000:
            clarity_score += 1
        if manuscript['has_results'] and manuscript['has_discussion']:
            clarity_score += 1
        if manuscript['table_count'] >= 1 or manuscript['figure_count'] >= 2:
            clarity_score += 1
        if manuscript['has_abstract']:
            clarity_score += 1
        scores['clarity'] = min(10, max(1, clarity_score))

        # Reporting / Ethics
        reporting_score = 5
        if manuscript['has_ethics']:
            reporting_score += 2
            strengths.append('Ethics/IRB statement is present.')
        else:
            weaknesses.append('Ethics/IRB statement is missing or not detectable.')
        if manuscript['has_data_availability']:
            reporting_score += 1
        if manuscript['has_limitations']:
            reporting_score += 1
        if manuscript['effect_size_reported']:
            reporting_score += 1
        scores['reporting'] = min(10, max(1, reporting_score))

        # Major / Minor comments
        major = []
        minor = []
        if not manuscript['has_methods']:
            major.append('Methods section must be added with enough detail for reproducibility.')
        if not manuscript['has_data_availability']:
            major.append('Add a Data Availability statement.')
        if not manuscript['has_limitations']:
            major.append('Add an explicit Limitations paragraph in the Discussion.')
        if manuscript['citation_count'] < 10:
            minor.append('Consider broadening the literature context with additional citations.')
        if manuscript['stats_reported'] and not manuscript['effect_size_reported']:
            minor.append('Report effect sizes and confidence intervals alongside P values.')
        if not manuscript['has_ethics']:
            minor.append('Confirm whether ethics approval / IRB information is required and include it.')

        # Dimension details
        dimension_details = []
        for dim in self.dimensions:
            score = scores.get(dim['id'], 5)
            dimension_details.append({
                'id': dim['id'],
                'name': dim['name'],
                'score': score,
                'weight': dim['weight'],
                'comment': self._dimension_comment(dim['id'], score)
            })

        weighted_sum = sum(d['score'] * d['weight'] for d in dimension_details)
        total_weight = sum(d['weight'] for d in dimension_details)
        overall = round(weighted_sum / total_weight, 1) if total_weight else 0

        return {
            'venue': venue or manuscript['frontmatter'].get('target_journal', ''),
            'manuscript': manuscript['path'],
            'date': datetime.now().strftime('%Y-%m-%d'),
            'overall_score': overall,
            'dimensions': dimension_details,
            'strengths': strengths,
            'weaknesses': weaknesses,
            'major_comments': major,
            'minor_comments': minor,
            'recommendation': self._recommendation(overall)
        }

    def _dimension_comment(self, dim_id: str, score: int) -> str:
        comments_map = {
            'significance': 'Relevance and impact of the research question and findings.',
            'originality': 'Novelty relative to existing literature.',
            'methodology': 'Rigor and appropriateness of methods and analysis.',
            'clarity': 'Organization, language, and readability.',
            'reporting': 'Ethics, transparency, and reporting guideline adherence.',
        }
        qualifier = 'Strong' if score >= 8 else 'Adequate' if score >= 5 else 'Needs improvement'
        return f'{qualifier}: {comments_map.get(dim_id, "")}'

    def _recommendation(self, overall: float) -> str:
        if overall >= 8:
            return 'Accept with minor revisions'
        if overall >= 6:
            return 'Major revisions'
        if overall >= 4:
            return 'Reject and resubmit'
        return 'Reject'

    def to_markdown(self, review: Dict) -> str:
        lines = [
            '---',
            f'title: "Peer Review: {review["venue"] or "Manuscript"}"',
            'research_question: ""',
            f'target_journal: "{review["venue"]}"',
            'stage: "review"',
            'agent_skills_used:',
            '  - "scientific-manuscript"',
            '  - "scientific-peer-review"',
            'generated_by: "scientific-manuscript"',
            f'date: "{review["date"]}"',
            'version: "1.0"',
            'status: "draft"',
            '---',
            '',
            f'# Peer Review Report',
            '',
            f'**Manuscript:** {review["manuscript"]}  ',
            f'**Overall Score:** {review["overall_score"]}/10  ',
            f'**Recommendation:** {review["recommendation"]}',
            '',
            '## Dimension Scores',
            '',
            '| Dimension | Score / 10 | Comment |',
            '|-----------|------------|---------|'
        ]
        for dim in review['dimensions']:
            lines.append(f'| {dim["name"]} | {dim["score"]} | {dim["comment"]} |')
        lines.extend([
            '',
            '## Strengths',
            ''
        ])
        for s in review['strengths']:
            lines.append(f'- {s}')
        lines.extend([
            '',
            '## Weaknesses',
            ''
        ])
        for w in review['weaknesses']:
            lines.append(f'- {w}')
        lines.extend([
            '',
            '## Major Comments',
            ''
        ])
        for i, comment in enumerate(review['major_comments'], start=1):
            lines.append(f'{i}. {comment}')
        lines.extend([
            '',
            '## Minor Comments',
            ''
        ])
        for i, comment in enumerate(review['minor_comments'], start=1):
            lines.append(f'{i}. {comment}')
        return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(
        description='Generate a structured peer review for a manuscript.',
        epilog='Example: python reviewer_agent.py manuscript.md -o review_report.md'
    )
    parser.add_argument('manuscript', help='Manuscript Markdown file')
    parser.add_argument('--venue', help='Target journal or venue')
    parser.add_argument('--criteria', help='JSON file with custom dimension list')
    parser.add_argument('-o', '--output', help='Output file (default: stdout)')
    parser.add_argument('--report', help='JSON report output file')
    parser.add_argument('--format', choices=['markdown', 'json'], default='markdown', help='Output format (default: markdown)')

    args = parser.parse_args()

    dimensions = None
    if args.criteria:
        try:
            with open(args.criteria, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, list):
                    dimensions = data
                elif isinstance(data, dict) and 'dimensions' in data:
                    dimensions = data['dimensions']
        except Exception as exc:
            print(f'Error reading criteria file: {exc}', file=sys.stderr)
            sys.exit(1)

    agent = ReviewerAgent(dimensions=dimensions)
    manuscript = agent.read_manuscript(args.manuscript)
    review = agent.review(manuscript, venue=args.venue)

    if args.format == 'json':
        output = json.dumps(review, indent=2, ensure_ascii=False)
    else:
        output = agent.to_markdown(review)

    if args.output:
        try:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(output)
            print(f'Wrote review to {args.output}', file=sys.stderr)
        except Exception as exc:
            print(f'Error writing output: {exc}', file=sys.stderr)
            sys.exit(1)
    else:
        print(output)

    if args.report:
        try:
            with open(args.report, 'w', encoding='utf-8') as f:
                json.dump(review, f, indent=2, ensure_ascii=False)
            print(f'Wrote JSON report to {args.report}', file=sys.stderr)
        except Exception as exc:
            print(f'Error writing report: {exc}', file=sys.stderr)


if __name__ == '__main__':
    main()
