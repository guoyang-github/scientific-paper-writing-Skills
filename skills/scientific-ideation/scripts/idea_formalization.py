#!/usr/bin/env python3
"""
Idea Formalization Worksheet
Generate a 10-step research problem formalization worksheet.
Optionally checks OpenAlex for similar work and enriches the worksheet.
"""

import argparse
import json
import sys
import os
import re
from datetime import datetime
from typing import Dict, List, Optional

import requests


class OpenAlexChecker:
    """Lightweight OpenAlex lookup to validate similar work exists."""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'ScientificIdeation/1.0 (mailto:support@example.com)'
        })
        self.base_url = 'https://api.openalex.org/works'

    def search(self, query: str, max_results: int = 5) -> List[Dict]:
        """Search OpenAlex and return a short list of relevant works."""
        params = {
            'search': query,
            'per_page': max_results,
            'sort': 'cited_by_count:desc'
        }
        try:
            response = self.session.get(self.base_url, params=params, timeout=20)
            response.raise_for_status()
            data = response.json()
            results = []
            for item in data.get('results', []):
                authors = []
                for auth in item.get('authorships', [])[:3]:
                    name = auth.get('author', {}).get('display_name', '')
                    if name:
                        authors.append(name)
                results.append({
                    'title': item.get('display_name', ''),
                    'doi': item.get('doi', ''),
                    'year': item.get('publication_year'),
                    'authors': ', '.join(authors) + (' et al.' if len(item.get('authorships', [])) > 3 else '') if authors else 'Unknown',
                    'cited_by_count': item.get('cited_by_count', 0),
                    'openalex_id': item.get('id', '')
                })
            return results
        except Exception as e:
            print(f'OpenAlex search skipped: {e}', file=sys.stderr)
            return []


def sanitize_filename(name: str) -> str:
    """Create a safe filename stem from a title."""
    return re.sub(r'[^\w\-_.]', '_', name.strip())[:60]


def build_worksheet(
    topic: str,
    research_question: str,
    field: str,
    target_journal: str,
    similar_work: List[Dict],
    literature_checked: bool
) -> Dict:
    """Build the 10-step worksheet data structure."""
    worksheet = {
        'meta': {
            'generated_by': 'scientific-ideation',
            'agent_skills_used': ['scientific-ideation'],
            'stage': 'ideation',
            'date': datetime.now().strftime('%Y-%m-%d'),
            'version': '1.0',
            'status': 'draft',
            'literature_checked': literature_checked
        },
        'topic': topic,
        'research_question': research_question,
        'field': field,
        'target_journal': target_journal,
        'steps': [
            {
                'step': 1,
                'title': '核心观察 / 现象',
                'prompt': '用 1-2 句话描述触发本研究的核心观察或现象。它为什么值得解释？',
                'response': ''
            },
            {
                'step': 2,
                'title': '具体研究问题',
                'prompt': '将现象转化为一个可回答的具体问题。避免过宽，也避免无法验证。',
                'response': research_question
            },
            {
                'step': 3,
                'title': '假设 / 核心主张',
                'prompt': '你的主要假设或核心主张是什么？它需要被哪些证据支持或反驳？',
                'response': ''
            },
            {
                'step': 4,
                'title': '关键概念与定义',
                'prompt': '列出 3-5 个关键概念，并给出操作性定义。哪些概念可能存在歧义？',
                'response': ''
            },
            {
                'step': 5,
                'title': '预期贡献',
                'prompt': '如果研究成功，它对理论、方法或实践的贡献是什么？与现有工作有何不同？',
                'response': ''
            },
            {
                'step': 6,
                'title': '研究边界',
                'prompt': '明确研究范围：包含什么？刻意排除什么？为什么？',
                'response': ''
            },
            {
                'step': 7,
                'title': '方法 / 分析路径',
                'prompt': '你计划使用什么方法、模型或实验设计来回答问题？',
                'response': ''
            },
            {
                'step': 8,
                'title': '数据与证据',
                'prompt': '需要哪些数据或证据？来源、规模、获取途径是什么？',
                'response': ''
            },
            {
                'step': 9,
                'title': '替代解释',
                'prompt': '列出至少 3 个可能的替代解释，并说明如何区分它们。',
                'response': ''
            },
            {
                'step': 10,
                'title': '成功标准',
                'prompt': '什么结果会让你认为研究成功？什么是可接受的最低成果？',
                'response': ''
            }
        ],
        'similar_work': similar_work,
        'prompts': {
            'next_actions': [
                '用文献综述技能（scientific-literature-review）验证关键假设的已有证据。',
                '用专家评审脚本（panel_review.py）收集多角色反馈。',
                '用对抗性审查脚本（red_team.py）识别隐藏风险。',
                '用逆向规划脚本（reverse_planning.py）制定投稿前里程碑。'
            ]
        }
    }
    return worksheet


def to_markdown(worksheet: Dict) -> str:
    """Render worksheet as Markdown with YAML frontmatter."""
    meta = worksheet['meta']
    md = f"""---
title: "{worksheet['topic']}"
research_question: "{worksheet['research_question']}"
target_journal: "{worksheet['target_journal']}"
stage: "{meta['stage']}"
agent_skills_used:
  - "{meta['agent_skills_used'][0]}"
generated_by: "{meta['generated_by']}"
date: "{meta['date']}"
version: "{meta['version']}"
status: "{meta['status']}"
---

# 研究问题形式化工作表

**领域**：{worksheet['field'] or '未指定'}

**目标期刊 / 会议**：{worksheet['target_journal'] or '未指定'}

**检索类似工作**：{'是' if meta['literature_checked'] else '否'}

"""
    for step in worksheet['steps']:
        md += f"## 步骤 {step['step']}: {step['title']}\n\n"
        md += f"**提示**：{step['prompt']}\n\n"
        if step['response']:
            md += f"**填写**：\n\n{step['response']}\n\n"
        else:
            md += "_（待填写）_\n\n"

    if worksheet['similar_work']:
        md += "## 类似工作（OpenAlex 检索）\n\n"
        md += "| 年份 | 标题 | 作者 | 被引 | DOI |\n"
        md += "|------|------|------|------|-----|\n"
        for work in worksheet['similar_work']:
            doi_link = f"[{work['doi']}]({work['doi']})" if work['doi'] else '—'
            md += f"| {work.get('year') or 'N/A'} | {work['title']} | {work['authors']} | {work.get('cited_by_count', 0)} | {doi_link} |\n"
        md += "\n"
    else:
        md += "## 类似工作\n\n"
        md += "_未进行 OpenAlex 检索或未发现相关记录。建议后续用 scientific-literature-review 技能补充。_\n\n"

    md += "## 建议下一步\n\n"
    for action in worksheet['prompts']['next_actions']:
        md += f"- {action}\n"

    md += "\n---\n\n"
    md += "*本工作表由 scientific-ideation/scripts/idea_formalization.py 生成，需人工填写与审阅。*\n"
    return md


def main():
    """Command-line interface."""
    parser = argparse.ArgumentParser(
        description='Generate a 10-step research problem formalization worksheet',
        epilog='Example: python idea_formalization.py "microbiome and depression" --question "Does gut microbiome composition predict treatment response?" --target-journal "Nature Microbiology"'
    )
    parser.add_argument(
        'topic',
        nargs='?',
        help='Short research topic or idea'
    )
    parser.add_argument(
        '--topic',
        dest='topic_arg',
        help='Research topic (alternative to positional argument)'
    )
    parser.add_argument(
        '--question',
        help='Draft research question'
    )
    parser.add_argument(
        '--field',
        default='',
        help='Research field or discipline'
    )
    parser.add_argument(
        '--target-journal',
        default='',
        help='Target journal or conference'
    )
    parser.add_argument(
        '--check-literature',
        action='store_true',
        help='Query OpenAlex for similar work (free, no API key required)'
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

    topic = args.topic or args.topic_arg
    if not topic:
        parser.print_help()
        sys.exit(1)

    research_question = args.question or ''

    similar_work: List[Dict] = []
    literature_checked = False

    if args.check_literature:
        checker = OpenAlexChecker()
        query = f"{topic} {research_question}".strip()
        print(f'Checking OpenAlex for similar work: {query}', file=sys.stderr)
        similar_work = checker.search(query, max_results=5)
        literature_checked = True
        print(f'Found {len(similar_work)} similar work records', file=sys.stderr)

    worksheet = build_worksheet(
        topic=topic,
        research_question=research_question,
        field=args.field,
        target_journal=args.target_journal,
        similar_work=similar_work,
        literature_checked=literature_checked
    )

    if args.format == 'json':
        output = json.dumps(worksheet, indent=2, ensure_ascii=False)
    else:
        output = to_markdown(worksheet)

    if args.output:
        try:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(output)
            print(f'Worksheet saved to: {args.output}', file=sys.stderr)
        except Exception as e:
            print(f'Error writing output file: {e}', file=sys.stderr)
            sys.exit(1)
    else:
        print(output)


if __name__ == '__main__':
    main()
