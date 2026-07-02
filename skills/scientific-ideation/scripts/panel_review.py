#!/usr/bin/env python3
"""
Simulated Panel Review
Simulate a panel of five reviewers (methodologist, theorist, domain expert,
skeptic, integrator) who evaluate a research idea across six dimensions and
produce structured scores and suggestions.
"""

import argparse
import json
import sys
import re
from datetime import datetime
from typing import Dict, List, Optional


PANEL_ROLES = {
    'methodologist': {
        'name': '方法学家',
        'name_en': 'Methodologist',
        'focus': '研究设计、方法可行性、测量效度、统计与分析路径',
        'typical_questions': [
            '方法是否足以回答研究问题？',
            '样本量 / 数据量是否足够？',
            '是否存在选择偏差或混杂因素？',
            '分析计划是否预先确定？'
        ]
    },
    'theorist': {
        'name': '理论家',
        'name_en': 'Theorist',
        'focus': '理论贡献、概念清晰度、逻辑一致性、与现有理论的连接',
        'typical_questions': [
            '核心概念是否被精确定义？',
            '该研究推进了哪个理论？',
            '假设是否可以从理论中导出？',
            '是否忽视了关键的理论视角？'
        ]
    },
    'domain_expert': {
        'name': '领域专家',
        'name_en': 'Domain Expert',
        'focus': '领域现状、实践相关性、关键文献、发表潜力',
        'typical_questions': [
            '该问题在领域内是否重要？',
            '是否有被忽略的标志性文献？',
            '结果对实践或政策有何意义？',
            '目标期刊是否合适？'
        ]
    },
    'skeptic': {
        'name': '怀疑者',
        'name_en': 'Skeptic',
        'focus': '假设强度、潜在失败模式、替代解释、资源风险',
        'typical_questions': [
            '最令人担忧的失败模式是什么？',
            '是否有更简单的解释？',
            '关键假设中哪一条最脆弱？',
            '如果核心实验失败，项目是否还能继续？'
        ]
    },
    'integrator': {
        'name': '整合者',
        'name_en': 'Integrator',
        'focus': '跨维度综合、优先级排序、可行性与影响力平衡',
        'typical_questions': [
            '各评审维度之间是否存在冲突？',
            '最关键的前 3 项修改是什么？',
            '如何在不牺牲影响力的前提下降低风险？',
            '下一步应聚焦什么？'
        ]
    }
}

DIMENSIONS = {
    'significance': {
        'name': '重要性 / 影响力',
        'name_en': 'Significance / Impact',
        'description': '成功之后对领域或实践的影响程度'
    },
    'feasibility': {
        'name': '可行性',
        'name_en': 'Feasibility',
        'description': '在现有资源与时间内完成的可能性'
    },
    'rigor': {
        'name': '严谨性 / 效度',
        'name_en': 'Rigor / Validity',
        'description': '方法、数据与分析能否支撑结论'
    },
    'novelty': {
        'name': '新颖性',
        'name_en': 'Novelty',
        'description': '与现有研究的区分度与原创性'
    },
    'alignment': {
        'name': '领域契合度',
        'name_en': 'Field Alignment',
        'description': '与目标期刊、会议或资助方向的匹配度'
    },
    'clarity': {
        'name': '表达清晰度',
        'name_en': 'Clarity',
        'description': '问题、假设与计划是否表达清楚'
    }
}


def simulate_role_evaluation(role_key: str, idea_text: str, field: str, target_venue: str) -> Dict:
    """Generate a deterministic but structured evaluation for a role."""
    role = PANEL_ROLES[role_key]

    # Seed scores based on simple heuristics over the idea text.
    # These are intentionally approximate and meant to be edited by the user.
    text_lower = idea_text.lower()
    word_count = len(idea_text.split())

    # Heuristic signals
    has_method = any(k in text_lower for k in ('method', 'experiment', 'analysis', 'model', 'approach', '统计', '实验', '方法'))
    has_hypothesis = any(k in text_lower for k in ('hypothes', '假设', 'predict', 'expect', 'will'))
    has_data = any(k in text_lower for k in ('data', 'dataset', 'sample', 'cohort', 'survey', '数据', '样本'))
    has_scope = any(k in text_lower for k in ('scope', 'boundary', 'exclude', 'limit', '范围', '边界'))
    has_alternative = any(k in text_lower for k in ('alternative', 'confound', '解释', 'alternative explanation'))

    dimension_scores = {}
    for dim_key, dim in DIMENSIONS.items():
        base = 5.0
        if dim_key == 'significance':
            base += 1.0 if word_count > 30 else 0.0
            base += 1.0 if 'impact' in text_lower or '贡献' in text_lower or 'importance' in text_lower else 0.0
        elif dim_key == 'feasibility':
            base += 1.5 if has_method else 0.0
            base += 1.0 if has_data else 0.0
        elif dim_key == 'rigor':
            base += 1.5 if has_hypothesis else 0.0
            base += 1.0 if has_alternative else 0.0
            base += 0.5 if has_scope else 0.0
        elif dim_key == 'novelty':
            base += 1.0 if 'novel' in text_lower or 'new' in text_lower or 'novelty' in text_lower or '首次' in text_lower else 0.0
            base += 0.5 if 'gap' in text_lower or '空白' in text_lower else 0.0
        elif dim_key == 'alignment':
            base += 1.0 if target_venue else 0.0
            base += 1.0 if field else 0.0
        elif dim_key == 'clarity':
            base += 1.0 if word_count > 20 else 0.0
            base += 1.0 if '?' in idea_text and has_hypothesis else 0.0

        # Role-specific adjustments
        if role_key == 'methodologist':
            if dim_key in ('feasibility', 'rigor'):
                base = min(9.0, base + 0.5)
            if dim_key == 'novelty':
                base = max(1.0, base - 0.5)
        elif role_key == 'theorist':
            if dim_key in ('significance', 'rigor'):
                base = min(9.0, base + 0.5)
        elif role_key == 'skeptic':
            base = max(1.0, base - 0.8)
        elif role_key == 'integrator':
            base = min(9.0, base + 0.2)

        dimension_scores[dim_key] = round(min(9.0, max(1.0, base)), 1)

    overall_score = round(sum(dimension_scores.values()) / len(dimension_scores), 1)

    suggestions = generate_role_suggestions(role_key, dimension_scores, has_method, has_hypothesis, has_data, has_scope, has_alternative)

    return {
        'role_key': role_key,
        'role': role['name'],
        'role_en': role['name_en'],
        'focus': role['focus'],
        'typical_questions': role['typical_questions'],
        'dimension_scores': dimension_scores,
        'overall_score': overall_score,
        'suggestions': suggestions
    }


def generate_role_suggestions(role_key: str, scores: Dict[str, float], has_method: bool, has_hypothesis: bool, has_data: bool, has_scope: bool, has_alternative: bool) -> List[str]:
    """Generate role-specific suggestions based on scores and heuristics."""
    suggestions = []

    if role_key == 'methodologist':
        if not has_method:
            suggestions.append('请明确实验或分析方法，包括主要步骤与统计策略。')
        if not has_data:
            suggestions.append('补充数据来源、样本量与获取计划。')
        if scores.get('rigor', 5) < 5:
            suggestions.append('增加对潜在混杂因素和效度威胁的讨论。')
    elif role_key == 'theorist':
        if not has_hypothesis:
            suggestions.append('将研究问题转化为可检验的假设，并说明其理论依据。')
        if scores.get('significance', 5) < 6:
            suggestions.append('更清晰地阐述该研究对理论的推进或挑战。')
    elif role_key == 'domain_expert':
        if scores.get('alignment', 5) < 6:
            suggestions.append('说明该研究与目标期刊/会议读者群的关联。')
        suggestions.append('建议补充 3-5 篇可直接对比的基准文献。')
    elif role_key == 'skeptic':
        if not has_alternative:
            suggestions.append('列出至少 3 个替代解释，并设计区分它们的实验。')
        if scores.get('feasibility', 5) < 5:
            suggestions.append('拆分研究为最小可行实验，先验证核心假设。')
    elif role_key == 'integrator':
        low_dims = [DIMENSIONS[k]['name'] for k, v in scores.items() if v < 5]
        if low_dims:
            suggestions.append(f'优先改进得分较低的维度：{", ".join(low_dims)}。')
        else:
            suggestions.append('整体方向良好，建议进入文献综述与详细设计阶段。')
        suggestions.append('用 red_team.py 做对抗性审查，进一步识别隐藏风险。')

    if not suggestions:
        suggestions.append('当前描述较完整，建议邀请更多专家审阅具体细节。')

    return suggestions


def compute_summary(reviews: List[Dict]) -> Dict:
    """Compute aggregate scores across all roles."""
    dim_totals = {k: 0.0 for k in DIMENSIONS}
    overall_total = 0.0

    for review in reviews:
        for dim_key in DIMENSIONS:
            dim_totals[dim_key] += review['dimension_scores'][dim_key]
        overall_total += review['overall_score']

    n = len(reviews)
    return {
        'average_dimension_scores': {k: round(v / n, 1) for k, v in dim_totals.items()},
        'average_overall_score': round(overall_total / n, 1),
        'highest_scored_dimension': max(dim_totals, key=dim_totals.get),
        'lowest_scored_dimension': min(dim_totals, key=dim_totals.get)
    }


def to_markdown(report: Dict) -> str:
    """Render panel review as Markdown with YAML frontmatter."""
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

# 模拟专家评审报告

**领域**：{report['field'] or '未指定'}

**目标期刊 / 会议**：{report['target_venue'] or '未指定'}

## 总体评分

| 维度 | 平均分 | 说明 |
|------|--------|------|
"""
    for dim_key, score in report['summary']['average_dimension_scores'].items():
        dim = DIMENSIONS[dim_key]
        md += f"| {dim['name']} ({dim['name_en']}) | {score} | {dim['description']} |\n"

    md += f"\n**综合平均分**：{report['summary']['average_overall_score']} / 9.0\n\n"
    md += f"**最高分维度**：{DIMENSIONS[report['summary']['highest_scored_dimension']]['name']}\n\n"
    md += f"**最低分维度**：{DIMENSIONS[report['summary']['lowest_scored_dimension']]['name']}\n\n"

    for review in report['reviews']:
        md += f"## {review['role']} ({review['role_en']})\n\n"
        md += f"**关注焦点**：{review['focus']}\n\n"
        md += f"**综合评分**：{review['overall_score']} / 9.0\n\n"
        md += "### 维度评分\n\n"
        md += "| 维度 | 得分 |\n|------|------|\n"
        for dim_key, score in review['dimension_scores'].items():
            md += f"| {DIMENSIONS[dim_key]['name']} | {score} |\n"
        md += "\n### 典型问题\n\n"
        for q in review['typical_questions']:
            md += f"- {q}\n"
        md += "\n### 建议\n\n"
        for s in review['suggestions']:
            md += f"- {s}\n"
        md += "\n"

    md += "## 整合建议\n\n"
    md += "1. 优先改进最低分维度，再逐步优化其他维度。\n"
    md += "2. 针对怀疑者提出的失败模式，准备 B 计划或最小可行实验。\n"
    md += "3. 将本报告与 idea_formalization.py 的工作表交叉使用，补全概念与数据计划。\n"
    md += "\n---\n\n"
    md += "*本报告为启发式模拟，评分与建议需由真实专家复核。*\n"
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
        description='Simulate a multi-role panel review for a research idea',
        epilog='Example: python panel_review.py --idea-file idea.md --field "psychiatry" --target-venue "JAMA Psychiatry"'
    )
    parser.add_argument(
        '--idea-file',
        help='Path to Markdown file describing the idea'
    )
    parser.add_argument(
        '--question',
        help='Research question or idea text (alternative to --idea-file)'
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
        '--roles',
        help='Comma-separated role keys to include (default: all)'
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

    role_keys = list(PANEL_ROLES.keys())
    if args.roles:
        requested = [r.strip() for r in args.roles.split(',')]
        invalid = [r for r in requested if r not in PANEL_ROLES]
        if invalid:
            print(f'Invalid role keys: {", ".join(invalid)}. Valid: {", ".join(role_keys)}', file=sys.stderr)
            sys.exit(1)
        role_keys = requested

    reviews = [
        simulate_role_evaluation(role_key, idea_text, args.field, args.target_venue)
        for role_key in role_keys
    ]

    summary = compute_summary(reviews)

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
        'reviews': reviews,
        'summary': summary
    }

    if args.format == 'json':
        output = json.dumps(report, indent=2, ensure_ascii=False)
    else:
        output = to_markdown(report)

    if args.output:
        try:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(output)
            print(f'Panel review saved to: {args.output}', file=sys.stderr)
        except Exception as e:
            print(f'Error writing output file: {e}', file=sys.stderr)
            sys.exit(1)
    else:
        print(output)


if __name__ == '__main__':
    main()
