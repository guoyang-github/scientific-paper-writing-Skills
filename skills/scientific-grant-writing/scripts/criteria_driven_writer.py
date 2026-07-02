#!/usr/bin/env python3
"""
Criteria-Driven Grant Writer

Generate review-criterion-aligned paragraphs for NSF, NIH, NSFC, and NKRD
proposals. The script reads a short project summary (from a file or command-line)
and produces a Markdown document with one section per official review criterion.

Optionally queries OpenAlex for related work to strengthen significance and
innovation claims; if the network is unavailable, it degrades to a well-structured
template with placeholders.
"""

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import quote_plus

# Optional dependency for literature enrichment.
try:
    import requests
except ImportError:  # pragma: no cover
    requests = None  # type: ignore


CRITERIA = {
    "nsf": [
        ("intellectual_merit", "Intellectual Merit", [
            "What is the potential for the proposed activity to advance knowledge?",
            "How well-conceived and organized is the proposed activity?",
            "How well-qualified is the individual, team, or institution?",
        ]),
        ("broader_impacts", "Broader Impacts", [
            "What is the potential for the proposed activity to benefit society?",
            "To what extent does the proposal address broader impacts in meaningful ways?",
        ]),
    ],
    "nih": [
        ("significance", "Significance", [
            "Addresses an important problem or critical barrier to progress.",
            "Improves scientific knowledge, technical capability, or clinical practice.",
            "Aligns with NIH mission and institute priorities.",
        ]),
        ("investigators", "Investigators", [
            "Well-suited to the project.",
            "Track record of accomplishments.",
            "Adequate training and expertise.",
        ]),
        ("innovation", "Innovation", [
            "Novel concepts, approaches, methodologies, or interventions.",
            "Challenges existing paradigms.",
            "Addresses important problem in creative ways.",
        ]),
        ("approach", "Approach", [
            "Well-reasoned and appropriate research design.",
            "Rigorous and reproducible methods.",
            "Adequately accounts for potential problems and limitations.",
        ]),
        ("environment", "Environment", [
            "Institutional support and resources.",
            "Scientific environment contributes to probability of success.",
        ]),
    ],
    "nsfc": [
        ("scientific_value", "科学价值 (Scientific Value, ~30%)", [
            "研究问题的科学意义。",
            "预期成果对学科发展的推动作用。",
            "对国家需求或社会发展的贡献。",
        ]),
        ("innovation", "创新性 (Innovation, ~30%)", [
            "研究思路的新颖程度。",
            "理论或方法的原创性。",
            "对现有认知的突破潜力。",
        ]),
        ("approach", "研究方案 (Research Approach, ~25%)", [
            "技术路线的合理性和可行性。",
            "研究方法的先进性和适用性。",
            "研究计划的周密性和可操作性。",
        ]),
        ("foundation", "研究基础 (Research Foundation, ~15%)", [
            "申请人及团队的研究能力。",
            "前期工作积累与项目的相关性。",
            "工作条件的保障程度。",
        ]),
    ],
    "nkrd": [
        ("alignment", "目标与指南符合度 (~20%)", [
            "是否紧密对应指南方向。",
            "是否解决指南提出的关键问题。",
            "是否体现全链条设计。",
        ]),
        ("approach", "研究方案先进性与可行性 (~25%)", [
            "技术路线是否先进、合理。",
            "研究方法是否科学、可行。",
            "研究计划是否周密、可操作。",
        ]),
        ("deliverables", "预期成果与考核指标 (~20%)", [
            "预期成果是否明确、具体。",
            "考核指标是否可量化、可考核。",
            "成果对专项总体目标的贡献。",
        ]),
        ("team", "团队能力与组织管理 (~20%)", [
            "团队结构是否合理、互补。",
            "牵头单位是否有足够的能力和平台。",
            "组织管理机制是否健全。",
        ]),
        ("budget", "经费预算合理性 (~15%)", [
            "预算与研究任务的匹配度。",
            "预算测算的依据是否充分。",
            "预算结构是否合理。",
        ]),
    ],
}


class OpenAlexClient:
    """Minimal OpenAlex client for free literature enrichment."""

    BASE_URL = "https://api.openalex.org/works"

    def __init__(self, timeout: int = 15):
        self.timeout = timeout
        if requests is None:
            raise RuntimeError("OpenAlex lookup requires the 'requests' package.")

    def search(self, query: str, max_results: int = 5) -> List[Dict]:
        url = f"{self.BASE_URL}?search={quote_plus(query)}&per-page={max_results}"
        try:
            resp = requests.get(url, timeout=self.timeout)
            resp.raise_for_status()
            data = resp.json()
        except requests.RequestException as exc:
            raise RuntimeError(f"OpenAlex request failed: {exc}") from exc

        works = []
        for result in data.get("results", [])[:max_results]:
            title = result.get("display_name", "")
            authors = result.get("authorships", [])
            author_names = [
                a.get("author", {}).get("display_name", "") for a in authors[:3]
            ]
            year = result.get("publication_year")
            cited_by = result.get("cited_by_count", 0)
            ids = result.get("ids", {})
            doi = ids.get("doi", "") if ids else ""
            works.append({
                "title": title,
                "authors": ", ".join(author_names) + (" et al." if len(authors) > 3 else ""),
                "year": year,
                "citations": cited_by,
                "doi": doi.replace("https://doi.org/", "") if doi else None,
            })
        return works


def load_summary(path: Path) -> str:
    if not path.exists():
        raise FileNotFoundError(f"Summary file not found: {path}")
    return path.read_text(encoding="utf-8").strip()


def fetch_literature(query: str, max_results: int = 5) -> List[Dict]:
    if not query or requests is None:
        return []
    try:
        client = OpenAlexClient()
        return client.search(query, max_results=max_results)
    except RuntimeError:
        return []


def build_prompt_paragraph(topic: str, literature: List[Dict]) -> str:
    if not literature:
        return (
            f"Recent literature in {topic} has established [key finding 1] and "
            f"[key finding 2], yet [critical gap] remains unresolved. "
        )
    lines = [f"Recent literature in {topic} provides essential context for this proposal. "]
    for paper in literature[:3]:
        citation = paper.get("authors", "")
        if paper.get("year"):
            citation += f" ({paper['year']})"
        lines.append(
            f"{citation} reported that {paper.get('title', '')}; "
        )
    lines.append(
        "Together, these studies reveal [pattern/trend], but [critical gap] remains unresolved. "
    )
    return "".join(lines)


def write_criterion_section(
    key: str,
    heading: str,
    bullets: List[str],
    topic: str,
    summary: str,
    literature: List[Dict],
) -> str:
    """Generate one review-criterion section with prompts and anchor text."""
    md = f"## {heading}\n\n"
    md += "**Review questions to address**:\n\n"
    for b in bullets:
        md += f"- {b}\n"

    md += "\n**Draft response**:\n\n"

    # Provide tailored starter text per criterion.
    if key in ("intellectual_merit", "significance", "scientific_value"):
        md += build_prompt_paragraph(topic, literature)
        md += (
            f"The proposed work directly addresses this gap by [specific contribution]. "
            f"Success will advance {topic} through [mechanistic insight / new method / validated intervention]. "
            f"The significance extends beyond the immediate field because [broader implication].\n\n"
        )
    elif key == "broader_impacts":
        md += (
            f"Beyond advancing {topic}, this project will [concrete broader-impact activity]. "
            f"Specifically, we will [activity 1], [activity 2], and [activity 3]. "
            f"These activities will be evaluated by [metric], ensuring that broader impacts are "
            f"meaningful, measurable, and aligned with institutional capacity.\n\n"
        )
    elif key == "innovation":
        md += (
            f"The innovation of this proposal lies in [conceptual/methodological/integrative advance]. "
            f"Existing approaches in {topic} are limited by [limitation]. "
            f"Our approach overcomes this by [novel element], offering a paradigm shift because "
            f"[why it changes current practice]. Preliminary data/feasibility evidence includes "
            f"[supporting observation].\n\n"
        )
    elif key == "approach":
        md += (
            f"We will test [hypothesis/research question] using a rigorous, multi-step approach. "
            f"Aim 1 will [method + expected result]; Aim 2 will [method + expected result]; "
            f"Aim 3 will [method + expected result]. We have built in [controls / replicates / "
            f"alternative strategies] to mitigate risks such as [potential problem].\n\n"
        )
    elif key == "investigators":
        md += (
            "The PI and team are uniquely qualified to execute this project. "
            "[PI expertise] provides [capability]; [co-I/collaborator expertise] adds [capability]. "
            "Our prior work [relevant publication / dataset / method] demonstrates a track record "
            "directly relevant to the proposed aims.\n\n"
        )
    elif key == "environment":
        md += (
            "The research will be conducted at [institution], which provides [core facility / "
            "instrumentation / computing infrastructure / patient population]. Institutional support "
            "includes [specific resource], ensuring that the proposed work can be completed on schedule.\n\n"
        )
    elif key == "foundation":
        md += (
            "申请人及团队长期从事[相关领域]研究，已取得[代表性成果]。前期工作表明[直接相关发现]，"
            "为项目实施奠定了坚实的理论与实验基础。现有[平台/设备/数据资源]可充分保障研究按计划推进。\n\n"
        )
    elif key == "alignment":
        md += (
            f"本项目紧密对应国家重点研发计划[指南方向/任务]，聚焦{topic}，旨在解决指南提出的"
            f"[关键问题]。研究内容、考核指标与指南要求逐条对应，体现全链条设计与目标导向。\n\n"
        )
    elif key == "deliverables":
        md += (
            "| 考核维度 | 量化指标 | 完成时间 | 证明材料 |\n"
            "|---|---|---|---|\n"
            "| 科学成果 | [论文/专著数量] | [年度] | [期刊/出版社] |\n"
            "| 技术成果 | [专利/标准/软件] | [年度] | [授权/登记号] |\n"
            "| 应用成果 | [示范/原型/数据集] | [年度] | [验收报告] |\n\n"
        )
    elif key == "team":
        md += (
            "团队由[牵头单位]联合[参与单位]组成，涵盖[学科/技术方向]。项目负责人负责[总体设计]；"
            "课题/任务负责人分别承担[分工]。建立[例会/数据共享/质量审查]机制，确保协同高效。\n\n"
        )
    elif key == "budget":
        md += (
            "经费预算按照[科目]编制，与研究任务和进度安排相匹配。直接费用包括[设备/材料/测试/差旅/劳务]；"
            "间接费用按[规定比例]计提。各科目测算依据充分，无重复列支或与研究无关的支出。\n\n"
        )
    else:
        md += f"[Draft response for {heading} addressing {topic}.]\n\n"

    return md


def generate_criteria_doc(
    topic: str,
    agency: str,
    summary: str,
    literature: List[Dict],
) -> str:
    agency = agency.lower()
    if agency not in CRITERIA:
        raise ValueError(
            f"Unsupported agency: {agency}. Choose from {', '.join(CRITERIA)}."
        )

    today = datetime.now().strftime("%Y-%m-%d")
    md = f"""---
title: "Review-Criteria Response: {topic}"
research_question: ""
target_journal: ""
stage: grant
agent_skills_used:
  - "scientific-grant-writing"
generated_by: "scientific-grant-writing"
date: "{today}"
version: "1.0"
status: draft
funding_agency: "{agency}"
---

# Criteria-Driven Narrative: {agency.upper()}

**Project Topic**: {topic}

**Source Summary**:

> {summary[:500].replace(chr(10), ' ')}{'...' if len(summary) > 500 else ''}

**Instructions for the author**: Replace bracketed placeholders with project-specific content.
Each section below maps to an official {agency.upper()} review criterion. Keep paragraphs concise,
evidence-based, and aligned with the solicitation.

"""

    for key, heading, bullets in CRITERIA[agency]:
        md += write_criterion_section(key, heading, bullets, topic, summary, literature)

    md += """\n---

**Next steps**:
1. Replace all `[placeholder]` text with specific project details.
2. Cross-check each section against the official agency review criteria.
3. Share the draft with collaborators for a mock-panel review.
"""
    return md


def extract_topic(summary: str) -> str:
    """Heuristic to pull a topic phrase from the summary."""
    # Use the first sentence if it is reasonably short.
    first_sentence = re.split(r"[.!?。]", summary)[0].strip()
    if len(first_sentence) <= 120:
        return first_sentence
    # Fallback: first line.
    line = summary.splitlines()[0].strip("#- ")
    return line[:120]


def main():
    parser = argparse.ArgumentParser(
        description="Generate review-criterion-aligned grant narrative"
    )
    parser.add_argument(
        "--summary",
        required=True,
        help="Path to project summary file (.md or .txt) or raw summary text",
    )
    parser.add_argument(
        "--agency",
        required=True,
        choices=["nsf", "nih", "nsfc", "nkrd"],
        help="Target funding agency review criteria",
    )
    parser.add_argument(
        "--topic",
        default="",
        help="Project topic/title (auto-extracted from summary if omitted)",
    )
    parser.add_argument(
        "--search-openalex",
        action="store_true",
        help="Query OpenAlex for related papers to strengthen significance/innovation",
    )
    parser.add_argument(
        "--openalex-results",
        type=int,
        default=5,
        help="Number of OpenAlex results to fetch (default: 5)",
    )
    parser.add_argument(
        "--output",
        "-o",
        required=True,
        help="Output Markdown file",
    )
    args = parser.parse_args()

    summary_path = Path(args.summary)
    if summary_path.exists():
        try:
            summary_text = load_summary(summary_path)
        except OSError as exc:
            print(f"Error reading summary: {exc}", file=sys.stderr)
            sys.exit(1)
    else:
        summary_text = args.summary

    if not summary_text.strip():
        print("Error: Empty project summary.", file=sys.stderr)
        sys.exit(1)

    topic = args.topic.strip() or extract_topic(summary_text)

    literature: List[Dict] = []
    if args.search_openalex:
        literature = fetch_literature(topic, max_results=args.openalex_results)
        if literature:
            print(f"Enriched narrative with {len(literature)} OpenAlex result(s).", file=sys.stderr)
        else:
            print("OpenAlex enrichment skipped; generating template.", file=sys.stderr)

    try:
        doc = generate_criteria_doc(topic, args.agency, summary_text, literature)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    output_path = Path(args.output)
    try:
        output_path.write_text(doc, encoding="utf-8")
        print(f"Criteria-driven narrative saved to {output_path}")
    except OSError as exc:
        print(f"Error writing output: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
