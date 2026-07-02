#!/usr/bin/env python3
"""
Reverse Planning Tool
Generate a reverse timeline from a target submission date back to today,
with milestones for experiments, analysis, drafting, review, and submission.
Optionally queries CrossRef for the target journal's recent volume/issue dates
to suggest realistic submission windows.
"""

import argparse
import json
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Optional

import requests


# Default milestone durations (days before submission)
DEFAULT_MILESTONES = [
    {
        'key': 'submit',
        'name': '投稿',
        'name_en': 'Submit manuscript',
        'lead_days': 0,
        'duration_days': 1,
        'deliverables': ['manuscript.md', 'cover_letter.md', 'highlights.md', 'references.bib'],
        'depends_on': ['final_revision']
    },
    {
        'key': 'final_revision',
        'name': '最终修订与格式审查',
        'name_en': 'Final revision and compliance check',
        'lead_days': 14,
        'duration_days': 7,
        'deliverables': ['journal_compliance_checklist.md'],
        'depends_on': ['internal_review']
    },
    {
        'key': 'internal_review',
        'name': '内部审阅与作者讨论',
        'name_en': 'Internal review and author discussion',
        'lead_days': 35,
        'duration_days': 14,
        'deliverables': ['review_notes.md', 'revision_plan.md'],
        'depends_on': ['draft_complete']
    },
    {
        'key': 'draft_complete',
        'name': '初稿完成',
        'name_en': 'Complete first draft',
        'lead_days': 70,
        'duration_days': 21,
        'deliverables': ['manuscript_draft.md', 'figures/*.png', 'tables/*.csv'],
        'depends_on': ['analysis_complete']
    },
    {
        'key': 'analysis_complete',
        'name': '数据分析完成',
        'name_en': 'Complete data analysis',
        'lead_days': 112,
        'duration_days': 28,
        'deliverables': ['analysis_manifest.json', 'results/*.csv', 'analysis_log.md'],
        'depends_on': ['data_collection']
    },
    {
        'key': 'data_collection',
        'name': '数据收集 / 实验执行',
        'name_en': 'Data collection or experiments',
        'lead_days': 182,
        'duration_days': 42,
        'deliverables': ['raw_data_manifest.json', 'experimental_design.md', 'data_management_plan.md'],
        'depends_on': ['preregistration']
    },
    {
        'key': 'preregistration',
        'name': '预注册 / 方案锁定',
        'name_en': 'Preregistration and protocol lock',
        'lead_days': 210,
        'duration_days': 7,
        'deliverables': ['preregistration.md', 'statistical_plan.md'],
        'depends_on': ['pilot']
    },
    {
        'key': 'pilot',
        'name': '预实验 / 试点验证',
        'name_en': 'Pilot experiment or validation',
        'lead_days': 252,
        'duration_days': 21,
        'deliverables': ['pilot_report.md'],
        'depends_on': []
    }
]


class CrossRefJournalChecker:
    """Check CrossRef for journal information (best-effort, no API key)."""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'ScientificIdeation/1.0 (mailto:support@example.com)'
        })

    def get_issn(self, journal_name: str) -> Optional[str]:
        """Search CrossRef for a journal ISSN by name."""
        url = 'https://api.crossref.org/journals'
        params = {
            'query': journal_name,
            'rows': 1
        }
        try:
            response = self.session.get(url, params=params, timeout=15)
            response.raise_for_status()
            data = response.json()
            items = data.get('message', {}).get('items', [])
            if items:
                issns = items[0].get('issn', [])
                return issns[0] if issns else None
        except Exception as e:
            print(f'CrossRef journal lookup skipped: {e}', file=sys.stderr)
        return None

    def get_recent_info(self, journal_name: str) -> Dict:
        """Return best-effort journal info from CrossRef."""
        info = {
            'journal_name': journal_name,
            'issn': None,
            'recent_works': []
        }
        issn = self.get_issn(journal_name)
        if not issn:
            return info

        info['issn'] = issn
        works_url = 'https://api.crossref.org/works'
        params = {
            'filter': f'issn:{issn}',
            'rows': 3,
            'sort': 'published-print',
            'order': 'desc'
        }
        try:
            response = self.session.get(works_url, params=params, timeout=15)
            response.raise_for_status()
            data = response.json()
            for item in data.get('message', {}).get('items', []):
                date_parts = item.get('published-print', {}).get('date-parts', [[]])[0]
                if not date_parts:
                    date_parts = item.get('published-online', {}).get('date-parts', [[]])[0]
                year = date_parts[0] if date_parts else None
                info['recent_works'].append({
                    'title': item.get('title', [''])[0],
                    'doi': item.get('DOI', ''),
                    'year': year
                })
        except Exception as e:
            print(f'CrossRef recent works lookup skipped: {e}', file=sys.stderr)
        return info


def parse_date(date_str: str) -> datetime:
    """Parse YYYY-MM-DD date string."""
    try:
        return datetime.strptime(date_str, '%Y-%m-%d')
    except ValueError:
        print(f'Invalid date format: {date_str}. Expected YYYY-MM-DD.', file=sys.stderr)
        sys.exit(1)


def build_timeline(submission_date: datetime, milestones: List[Dict], start_date: Optional[datetime] = None) -> List[Dict]:
    """Build reverse timeline from submission date."""
    timeline = []
    for ms in milestones:
        # Deadline is lead_days before submission
        deadline = submission_date - timedelta(days=ms['lead_days'])
        begin = deadline - timedelta(days=ms['duration_days'])
        if start_date and begin < start_date:
            status = 'overdue' if deadline < start_date else 'at_risk'
        else:
            status = 'planned'

        timeline.append({
            'key': ms['key'],
            'name': ms['name'],
            'name_en': ms['name_en'],
            'begin_date': begin.strftime('%Y-%m-%d'),
            'deadline': deadline.strftime('%Y-%m-%d'),
            'duration_days': ms['duration_days'],
            'deliverables': ms['deliverables'],
            'depends_on': ms['depends_on'],
            'status': status
        })
    return timeline


def compute_gaps(timeline: List[Dict], start_date: datetime) -> List[Dict]:
    """Identify gaps between today and the first milestone."""
    gaps = []
    # timeline is ordered from submit -> pilot; first item is submit, last is pilot
    earliest_begin = min(t['begin_date'] for t in timeline)
    earliest_begin_dt = datetime.strptime(earliest_begin, '%Y-%m-%d')
    if start_date > earliest_begin_dt:
        gaps.append({
            'type': 'start_after_first_milestone',
            'message': f'开始日期 {start_date.strftime("%Y-%m-%d")} 晚于最早里程碑开始日期 {earliest_begin}，建议推迟投稿日期或压缩早期里程碑。',
            'severity': 'high'
        })
    return gaps


def to_markdown(plan: Dict) -> str:
    """Render reverse plan as Markdown with YAML frontmatter."""
    meta = plan['meta']
    md = f"""---
title: "{plan['target_venue']} 投稿逆向规划"
research_question: "{plan['research_question']}"
target_journal: "{plan['target_venue']}"
stage: "{meta['stage']}"
agent_skills_used:
  - "{meta['agent_skills_used'][0]}"
generated_by: "{meta['generated_by']}"
date: "{meta['date']}"
version: "{meta['version']}"
status: "{meta['status']}"
---

# 逆向投稿规划

**目标期刊 / 会议**：{plan['target_venue'] or '未指定'}

**目标投稿日期**：{plan['submission_date']}

**规划起始日期**：{plan['start_date']}

"""

    if plan['journal_info'] and plan['journal_info'].get('issn'):
        md += "## 期刊信息（CrossRef）\n\n"
        md += f"**ISSN**：{plan['journal_info']['issn']}\n\n"
        if plan['journal_info'].get('recent_works'):
            md += "**近期发表**：\n\n"
            for work in plan['journal_info']['recent_works']:
                md += f"- {work.get('year', 'N/A')}: {work['title']}"
                if work.get('doi'):
                    md += f" ([DOI](https://doi.org/{work['doi']}))"
                md += "\n"
            md += "\n"

    md += "## 逆向里程碑\n\n"
    md += "| 里程碑 | 英文 | 开始日期 | 截止日期 | 持续天数 | 状态 | 产物 |\n"
    md += "|--------|------|----------|----------|----------|------|------|\n"
    for ms in plan['timeline']:
        deliverables = ', '.join(ms['deliverables'])
        md += f"| {ms['name']} | {ms['name_en']} | {ms['begin_date']} | {ms['deadline']} | {ms['duration_days']} | {ms['status']} | {deliverables} |\n"

    md += "\n## 依赖关系\n\n"
    for ms in plan['timeline']:
        if ms['depends_on']:
            dep_names = []
            for dep_key in ms['depends_on']:
                dep = next((t for t in plan['timeline'] if t['key'] == dep_key), None)
                dep_names.append(dep['name'] if dep else dep_key)
            md += f"- **{ms['name']}** 依赖：{', '.join(dep_names)}\n"

    if plan['gaps']:
        md += "\n## 风险与Gap\n\n"
        for gap in plan['gaps']:
            md += f"- **{gap['severity'].upper()}**: {gap['message']}\n"
    else:
        md += "\n## 风险与Gap\n\n"
        md += "_未发现明显时间冲突。请定期更新实际进度。_\n"

    md += "\n## 使用建议\n\n"
    md += "1. 将本文件作为项目根目录的参考计划，每月回顾一次。\n"
    md += "2. 使用 scientific-orchestrator 的状态管理器注册产物与截止日期。\n"
    md += "3. 当实际进度偏离超过 1 周时，重新运行本脚本生成修订版。\n"
    md += "\n---\n\n"
    md += "*本规划为模板化逆向推算，实际时间需根据团队资源与伦理审批周期调整。*\n"
    return md


def main():
    """Command-line interface."""
    parser = argparse.ArgumentParser(
        description='Generate a reverse timeline from target submission date',
        epilog='Example: python reverse_planning.py "Nature Human Behaviour" --submission-date 2026-12-01 --question "Microbiome and depression treatment response"'
    )
    parser.add_argument(
        'target_venue',
        nargs='?',
        help='Target journal or conference name'
    )
    parser.add_argument(
        '--target-venue',
        dest='target_venue_arg',
        help='Target journal or conference (alternative to positional argument)'
    )
    parser.add_argument(
        '--submission-date',
        required=True,
        help='Target submission date (YYYY-MM-DD)'
    )
    parser.add_argument(
        '--start-date',
        default=datetime.now().strftime('%Y-%m-%d'),
        help='Project start date (YYYY-MM-DD, default: today)'
    )
    parser.add_argument(
        '--question',
        default='',
        help='Research question'
    )
    parser.add_argument(
        '--check-journal',
        action='store_true',
        help='Query CrossRef for journal ISSN and recent works (free, optional)'
    )
    parser.add_argument(
        '--format',
        choices=['markdown', 'json'],
        default='markdown',
        help='Output format (default: markdown)'
    )
    parser.add_argument(
        '-o', '--output',
        help='Output file (default: stdout)'
    )
    args = parser.parse_args()

    target_venue = args.target_venue or args.target_venue_arg
    if not target_venue:
        parser.print_help()
        sys.exit(1)

    submission_date = parse_date(args.submission_date)
    start_date = parse_date(args.start_date)

    if submission_date <= start_date:
        print('Error: submission-date must be after start-date.', file=sys.stderr)
        sys.exit(1)

    journal_info = {}
    if args.check_journal:
        checker = CrossRefJournalChecker()
        print(f'Looking up journal info for: {target_venue}', file=sys.stderr)
        journal_info = checker.get_recent_info(target_venue)
        print(f"ISSN: {journal_info.get('issn') or 'not found'}", file=sys.stderr)

    timeline = build_timeline(submission_date, DEFAULT_MILESTONES, start_date)
    gaps = compute_gaps(timeline, start_date)

    plan = {
        'meta': {
            'generated_by': 'scientific-ideation',
            'agent_skills_used': ['scientific-ideation'],
            'stage': 'ideation',
            'date': datetime.now().strftime('%Y-%m-%d'),
            'version': '1.0',
            'status': 'draft'
        },
        'target_venue': target_venue,
        'research_question': args.question,
        'submission_date': submission_date.strftime('%Y-%m-%d'),
        'start_date': start_date.strftime('%Y-%m-%d'),
        'journal_info': journal_info,
        'timeline': timeline,
        'gaps': gaps
    }

    if args.format == 'json':
        output = json.dumps(plan, indent=2, ensure_ascii=False)
    else:
        output = to_markdown(plan)

    if args.output:
        try:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(output)
            print(f'Reverse plan saved to: {args.output}', file=sys.stderr)
        except Exception as e:
            print(f'Error writing output file: {e}', file=sys.stderr)
            sys.exit(1)
    else:
        print(output)


if __name__ == '__main__':
    main()
