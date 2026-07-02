#!/usr/bin/env python3
"""
Red Team Review
Conduct an adversarial challenge of a research question or idea.
Outputs a structured list of risks, hidden assumptions, and mitigation tactics.
Optionally queries Semantic Scholar for papers that might contradict the idea.
"""

import argparse
import json
import sys
import re
from datetime import datetime
from typing import Dict, List, Optional

import requests


CHALLENGE_CATEGORIES = {
    'assumption': {
        'name': '隐藏假设',
        'name_en': 'Hidden Assumptions',
        'description': '研究依赖但尚未明确说明的前提'
    },
    'methodology': {
        'name': '方法漏洞',
        'name_en': 'Methodological Weaknesses',
        'description': '方法设计、测量、样本或分析中的潜在缺陷'
    },
    'alternative': {
        'name': '替代解释',
        'name_en': 'Alternative Explanations',
        'description': '可以解释同样现象的更简单或竞争性理论'
    },
    'external': {
        'name': '外部威胁',
        'name_en': 'External Threats',
        'description': '领域进展、技术变化或发表环境对研究价值的削弱'
    },
    'feasibility': {
        'name': '可行性风险',
        'name_en': 'Feasibility Risks',
        'description': '时间、经费、数据或合作上的实际障碍'
    },
    'ethics': {
        'name': '伦理与合规',
        'name_en': 'Ethics and Compliance',
        'description': '可能涉及的伦理审批、数据隐私或知识产权问题'
    }
}

INTENSITY_LEVELS = {
    'mild': 2,
    'moderate': 3,
    'aggressive': 5
}


class SemanticScholarChecker:
    """Lightweight Semantic Scholar lookup for potentially contradictory work."""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'ScientificIdeation/1.0 (mailto:support@example.com)'
        })
        self.base_url = 'https://api.semanticscholar.org/graph/v1/paper/search'

    def search(self, query: str, max_results: int = 5) -> List[Dict]:
        """Search Semantic Scholar and return a short list of works."""
        params = {
            'query': query,
            'limit': max_results,
            'fields': 'title,authors,year,doi,citationCount'
        }
        try:
            response = self.session.get(self.base_url, params=params, timeout=20)
            response.raise_for_status()
            data = response.json()
            results = []
            for item in data.get('data', []):
                authors = [a.get('name', '') for a in item.get('authors', [])[:3]]
                results.append({
                    'title': item.get('title', ''),
                    'year': item.get('year'),
                    'authors': ', '.join(authors) + (' et al.' if len(item.get('authors', [])) > 3 else '') if authors else 'Unknown',
                    'doi': item.get('doi', ''),
                    'cited_by_count': item.get('citationCount', 0)
                })
            return results
        except Exception as e:
            print(f'Semantic Scholar search skipped: {e}', file=sys.stderr)
            return []


def generate_challenges(idea_text: str, intensity: str, field: str) -> List[Dict]:
    """Generate adversarial challenges based on heuristics and intensity."""
    text_lower = idea_text.lower()
    word_count = len(idea_text.split())
    challenges: List[Dict] = []

    has_causal = any(k in text_lower for k in ('causal', 'cause', 'effect', '影响', '导致', '因果'))
    has_correlation = any(k in text_lower for k in ('correlat', 'associate', '相关', '关联'))
    has_sample = any(k in text_lower for k in ('sample', 'n=', 'n =', 'participants', '样本', '被试'))
    has_control = any(k in text_lower for k in ('control', 'random', '对照', '随机'))
    has_replication = any(k in text_lower for k in ('replicate', 'reproduc', '重复', '再现'))
    has_power = any(k in text_lower for k in ('power', 'power analysis', '功效', '样本量'))

    # Assumption challenges
    if has_causal and not has_control:
        challenges.append({
            'category': 'assumption',
            'challenge': '推断因果关系时缺乏对照组或随机化设计。',
            'rationale': '观察性数据中的因果推断需要排除混杂因素，否则只能得出相关结论。',
            'mitigation': '引入自然实验、工具变量、倾向得分匹配或随机对照设计。'
        })
    if not has_sample:
        challenges.append({
            'category': 'assumption',
            'challenge': '未说明样本量与统计功效。',
            'rationale': '小样本可能导致假阴性或不可重复的结果。',
            'mitigation': '进行先验功效分析，并在预算内预留重复实验资源。'
        })
    if word_count < 30:
        challenges.append({
            'category': 'assumption',
            'challenge': '研究问题描述过于简短，关键假设未显式列出。',
            'rationale': '简短的描述往往掩盖了未经验证的前提。',
            'mitigation': '使用 idea_formalization.py 填写完整工作表，明确列出关键假设。'
        })

    # Methodology challenges
    if has_correlation and has_causal:
        challenges.append({
            'category': 'methodology',
            'challenge': '在表述相关关系与因果关系之间游移。',
            'rationale': '方法词汇（correlate/associate）与因果词汇混用会导致结论过度解读。',
            'mitigation': '为每个分析预先声明推断层级，并匹配相应的统计方法。'
        })
    if not has_replication:
        challenges.append({
            'category': 'methodology',
            'challenge': '未说明内部重复或外部可重复性计划。',
            'rationale': '不可重复的发现难以在领域内建立信任。',
            'mitigation': '设计至少一次独立重复，并公开数据与代码。'
        })

    # Alternative explanations
    challenges.append({
        'category': 'alternative',
        'challenge': '是否存在反向因果（Y 导致 X）？',
        'rationale': '很多跨学科研究默认 X 影响 Y，却未检验 Y 是否也影响 X。',
        'mitigation': '使用纵向数据、交叉滞后面板模型或实验干预区分因果方向。'
    })
    challenges.append({
        'category': 'alternative',
        'challenge': '是否存在一个未被考虑的第三变量同时影响 X 与 Y？',
        'rationale': '混杂因素是观察性研究最常见的替代解释。',
        'mitigation': '列出已知混杂变量，并在设计与分析中加以测量和控制。'
    })

    # External threats
    challenges.append({
        'category': 'external',
        'challenge': '如果大型团队或预印本在近期发表了类似结果，你的贡献会被稀释。',
        'rationale': '竞争性进展可能让你的“新颖性”快速失效。',
        'mitigation': '定期检索 arXiv/bioRxiv 与会议论文集，并准备强调独特的理论视角或数据。'
    })

    # Feasibility risks
    if not has_power:
        challenges.append({
            'category': 'feasibility',
            'challenge': '未进行统计功效分析，可能导致样本不足或资源浪费。',
            'rationale': '没有功效分析就无法判断所需样本量。',
            'mitigation': '使用 G*Power 或 Python statsmodels 计算效应量与样本量。'
        })

    # Ethics
    challenges.append({
        'category': 'ethics',
        'challenge': '是否涉及人类/动物数据、隐私信息或潜在双重用途风险？',
        'rationale': '伦理审批与数据合规可能显著延迟项目。',
        'mitigation': '提前咨询机构审查委员会（IRB/IACUC），并在数据管理计划中说明脱敏与共享策略。'
    })

    # Trim by intensity
    count = INTENSITY_LEVELS.get(intensity, 3)
    selected = challenges[:count]

    # Ensure at least one challenge per requested intensity
    while len(selected) < count and challenges:
        extra = challenges[len(selected) % len(challenges)]
        if extra not in selected:
            selected.append(extra)

    return selected


def to_markdown(report: Dict) -> str:
    """Render red team report as Markdown with YAML frontmatter."""
    meta = report['meta']
    md = f"""---
title: "{report['topic']}"
research_question: "{report['research_question']}"
target_journal: "{report['target_venue']}"
stage: "{meta['stage']}"
agent_skills_used:
  - "{meta['agent_skills_used'][0]}"
generated_by: "{meta['generated_by']}"
date: "{meta['date']}"
version: "{meta['version']}"
status: "{meta['status']}"
---

# 对抗性审查报告（Red Team）

**领域**：{report['field'] or '未指定'}

**目标期刊 / 会议**：{report['target_venue'] or '未指定'}

**审查强度**：{report['intensity']}

"""
    current_category = None
    for challenge in report['challenges']:
        cat = CHALLENGE_CATEGORIES[challenge['category']]
        if challenge['category'] != current_category:
            md += f"## {cat['name']} ({cat['name_en']})\n\n"
            md += f"_{cat['description']}_\n\n"
            current_category = challenge['category']
        md += f"### 挑战：{challenge['challenge']}\n\n"
        md += f"**理由**：{challenge['rationale']}\n\n"
        md += f"**缓解策略**：{challenge['mitigation']}\n\n"

    if report['contradictory_work']:
        md += "## 可能相关或矛盾的文献（Semantic Scholar）\n\n"
        md += "| 年份 | 标题 | 作者 | 被引 | DOI |\n"
        md += "|------|------|------|------|-----|\n"
        for work in report['contradictory_work']:
            doi_link = f"[{work['doi']}](https://doi.org/{work['doi']})" if work['doi'] else '—'
            md += f"| {work.get('year') or 'N/A'} | {work['title']} | {work['authors']} | {work.get('cited_by_count', 0)} | {doi_link} |\n"
        md += "\n"

    md += "## 审查清单\n\n"
    md += "- [ ] 已识别最关键的前 3 个隐藏假设\n"
    md += "- [ ] 已为每个替代解释设计区分实验\n"
    md += "- [ ] 已评估统计功效与样本量\n"
    md += "- [ ] 已制定失败时的 B 计划\n"
    md += "- [ ] 已确认伦理与数据合规要求\n"
    md += "\n---\n\n"
    md += "*本报告为启发式对抗性审查，需与真实专家讨论后更新。*\n"
    return md


def read_idea_file(path: str) -> str:
    """Read idea text from a file."""
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return f.read().strip()
    except Exception as e:
        print(f'Error reading idea file: {e}', file=sys.stderr)
        sys.exit(1)


def main():
    """Command-line interface."""
    parser = argparse.ArgumentParser(
        description='Conduct an adversarial red-team review of a research idea',
        epilog='Example: python red_team.py --question "Does X cause Y in human cohorts?" --intensity moderate --field epidemiology'
    )
    parser.add_argument(
        '--idea-file',
        help='Path to Markdown file describing the idea'
    )
    parser.add_argument(
        '--question',
        help='Research question or idea text'
    )
    parser.add_argument(
        '--topic',
        default='',
        help='Short topic title'
    )
    parser.add_argument(
        '--field',
        default='',
        help='Research field'
    )
    parser.add_argument(
        '--target-venue',
        default='',
        help='Target journal or conference'
    )
    parser.add_argument(
        '--intensity',
        choices=['mild', 'moderate', 'aggressive'],
        default='moderate',
        help='Number and depth of challenges (default: moderate)'
    )
    parser.add_argument(
        '--check-contradictions',
        action='store_true',
        help='Query Semantic Scholar for potentially contradictory work (free, optional)'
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

    if args.idea_file:
        idea_text = read_idea_file(args.idea_file)
    elif args.question:
        idea_text = args.question
    else:
        parser.print_help()
        sys.exit(1)

    contradictory_work: List[Dict] = []
    if args.check_contradictions:
        checker = SemanticScholarChecker()
        print('Searching Semantic Scholar for related/contradictory work...', file=sys.stderr)
        contradictory_work = checker.search(idea_text, max_results=5)
        print(f'Found {len(contradictory_work)} records', file=sys.stderr)

    challenges = generate_challenges(idea_text, args.intensity, args.field)

    report = {
        'meta': {
            'generated_by': 'scientific-ideation',
            'agent_skills_used': ['scientific-ideation'],
            'stage': 'ideation',
            'date': datetime.now().strftime('%Y-%m-%d'),
            'version': '1.0',
            'status': 'draft'
        },
        'topic': args.topic or '未命名研究主题',
        'research_question': idea_text,
        'field': args.field,
        'target_venue': args.target_venue,
        'intensity': args.intensity,
        'challenges': challenges,
        'contradictory_work': contradictory_work
    }

    if args.format == 'json':
        output = json.dumps(report, indent=2, ensure_ascii=False)
    else:
        output = to_markdown(report)

    if args.output:
        try:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(output)
            print(f'Red team review saved to: {args.output}', file=sys.stderr)
        except Exception as e:
            print(f'Error writing output file: {e}', file=sys.stderr)
            sys.exit(1)
    else:
        print(output)


if __name__ == '__main__':
    main()
