#!/usr/bin/env python3
"""
Specific Aims Generator

Generate a structured Specific Aims / research objectives page for NIH, NSF,
NSFC, or NKRD proposals. Supports an optional OpenAlex literature search to
anchor the background and significance statements.

Output is a Markdown file with YAML frontmatter following the project artifact
schema. For NIH, the default structure follows the classic 1-page / 4-paragraph
format:
  1. Gap + significance
  2. Long-term goal, hypothesis/central question, and 2-4 aims
  3. Expected outcomes
  4. Payoff / impact paragraph
"""

import argparse
import json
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


# Agency-specific page guidance.
AGENCY_GUIDANCE = {
    "nih": {
        "title": "Specific Aims",
        "max_pages": 1,
        "sections": ["Gap & Significance", "Aims & Hypothesis", "Expected Outcomes", "Impact"],
    },
    "nsf": {
        "title": "Project Objectives / Specific Aims",
        "max_pages": 1,
        "sections": ["Intellectual Merit", "Research Objectives", "Broader Impacts"],
    },
    "nsfc": {
        "title": "研究内容、研究目标及拟解决的关键科学问题",
        "max_pages": None,
        "sections": ["立项依据摘要", "研究内容", "研究目标", "关键科学问题"],
    },
    "nkrd": {
        "title": "研究目标与内容",
        "max_pages": None,
        "sections": ["背景与目标", "研究内容", "考核指标关联"],
    },
}


class OpenAlexClient:
    """Minimal OpenAlex client for free, keyless literature enrichment."""

    BASE_URL = "https://api.openalex.org/works"

    def __init__(self, timeout: int = 15):
        self.timeout = timeout
        if requests is None:
            raise RuntimeError("OpenAlex lookup requires the 'requests' package.")

    def search(self, query: str, max_results: int = 5) -> List[Dict]:
        """Return a list of work summaries for the query."""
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
                f"{a.get('author', {}).get('display_name', '')}"
                for a in authors[:3]
            ]
            year = result.get("publication_year")
            cited_by = result.get("cited_by_count", 0)
            doi = None
            ids = result.get("ids", {})
            if ids:
                doi = ids.get("doi", "")
            works.append({
                "title": title,
                "authors": ", ".join(author_names) + (" et al." if len(authors) > 3 else ""),
                "year": year,
                "citations": cited_by,
                "doi": doi.replace("https://doi.org/", "") if doi else None,
            })
        return works


class SpecificAimsGenerator:
    """Generate a structured specific aims page."""

    def __init__(
        self,
        topic: str,
        agency: str = "nih",
        research_question: str = "",
        hypothesis: str = "",
        aims: Optional[List[str]] = None,
        significance: str = "",
        expected_outcomes: str = "",
        literature: Optional[List[Dict]] = None,
    ):
        self.topic = topic.strip()
        self.agency = agency.lower()
        if self.agency not in AGENCY_GUIDANCE:
            raise ValueError(
                f"Unsupported agency: {agency}. Choose from {', '.join(AGENCY_GUIDANCE)}."
            )
        self.research_question = research_question.strip() or topic.strip()
        self.hypothesis = hypothesis.strip()
        self.aims = [a.strip() for a in (aims or []) if a.strip()]
        self.significance = significance.strip()
        self.expected_outcomes = expected_outcomes.strip()
        self.literature = literature or []
        self.guidance = AGENCY_GUIDANCE[self.agency]

    def generate(self) -> str:
        """Return the Markdown content for the aims page."""
        if self.agency == "nih":
            return self._generate_nih()
        if self.agency == "nsf":
            return self._generate_nsf()
        if self.agency == "nsfc":
            return self._generate_nsfc()
        return self._generate_nkrd()

    def _frontmatter(self, title: str) -> str:
        today = datetime.now().strftime("%Y-%m-%d")
        return f"""---
title: "{title}"
research_question: "{self.research_question}"
target_journal: ""
stage: grant
agent_skills_used:
  - "scientific-grant-writing"
generated_by: "scientific-grant-writing"
date: "{today}"
version: "1.0"
status: draft
funding_agency: "{self.agency}"
---
"""

    def _question_clause(self) -> str:
        """Return the research question as a clause suitable for embedding."""
        q = self.research_question.strip()
        if q.endswith("?"):
            q = q[:-1].strip()
        if q:
            q = q[0].lower() + q[1:]
        return q

    def _literature_paragraph(self) -> str:
        if not self.literature:
            return ""
        lines = ["Recent work has established critical foundations for this project. "]
        for paper in self.literature[:3]:
            citation = paper.get("authors", "")
            if paper.get("year"):
                citation += f" ({paper['year']})"
            title = paper.get("title", "")
            lines.append(
                f"{citation} showed that {title}; "
                f"however, the mechanism linking these findings to {self.topic} remains unresolved. "
            )
        return "".join(lines).strip()

    def _generate_nih(self) -> str:
        title = f"Specific Aims: {self.topic}"
        md = self._frontmatter(title)
        md += f"\n# {self.guidance['title']}: {self.topic}\n\n"

        # Paragraph 1: gap and significance
        md += "## 1. Gap and Significance\n\n"
        if self.significance:
            md += f"{self.significance}\n\n"
        lit_para = self._literature_paragraph()
        if lit_para:
            md += f"{lit_para}\n\n"
        md += (
            f"Despite these advances, a critical gap remains: we do not yet know the answer to "
            f"{self._question_clause()} in the context of {self.topic}. "
            f"Closing this gap is essential because it will enable "
            f"[mechanistic insight / therapeutic target / predictive model / intervention] "
            f"that directly addresses [disease burden / scientific barrier / clinical need].\n\n"
        )

        # Paragraph 2: long-term goal, hypothesis, aims
        md += "## 2. Long-Term Goal, Hypothesis, and Aims\n\n"
        md += (
            f"The long-term goal of this research is to establish a comprehensive "
            f"understanding of {self.topic} that can be translated into [clinical practice / policy / technology]. "
        )
        if self.hypothesis:
            hypo = self.hypothesis
            if not hypo.endswith((".", "!", "?")):
                hypo += "."
            md += f"We hypothesize that {hypo}\n\n"
        else:
            md += (
                f"We hypothesize that [predicted relationship / mechanism] drives "
                f"[observed phenomenon] in {self.topic}.\n\n"
            )

        md += "**Specific Aims**\n\n"
        if self.aims:
            for idx, aim in enumerate(self.aims, 1):
                md += f"**Aim {idx}.** {aim}\n\n"
        else:
            md += (
                "**Aim 1.** Characterize [key variable/endpoint] in [model/system] "
                "and identify [determinants/correlates].\n\n"
                "**Aim 2.** Determine the mechanism by which [factor] influences [outcome].\n\n"
                "**Aim 3.** Validate the [model/intervention] in [relevant context] "
                "and assess [translational metric].\n\n"
            )

        # Paragraph 3: expected outcomes
        md += "## 3. Expected Outcomes\n\n"
        if self.expected_outcomes:
            md += f"{self.expected_outcomes}\n\n"
        md += (
            f"Upon completion, we will have [quantifiable deliverables, e.g., a validated "
            f"computational model, a biomarker panel, a causal mechanism] for {self.topic}. "
            f"These outcomes will be disseminated through [publications / data release / open-source tools] "
            f"and will serve as the foundation for [next phase of research / clinical translation].\n\n"
        )

        # Paragraph 4: payoff
        md += "## 4. Impact\n\n"
        md += (
            f"This project will transform our understanding of {self.topic} by "
            f"[specific contribution]. The knowledge, tools, and resources generated here "
            f"will benefit [patients / researchers / society] and position the field to "
            f"[next major advance].\n"
        )

        return md

    def _generate_nsf(self) -> str:
        title = f"Project Objectives: {self.topic}"
        md = self._frontmatter(title)
        md += f"\n# {self.guidance['title']}: {self.topic}\n\n"

        md += "## Intellectual Merit\n\n"
        lit_para = self._literature_paragraph()
        if lit_para:
            md += f"{lit_para}\n\n"
        md += (
            f"This project addresses the fundamental question: {self.research_question} "
            f"By advancing knowledge in {self.topic}, the work will [specific intellectual contribution].\n\n"
        )

        md += "## Research Objectives\n\n"
        if self.aims:
            for idx, aim in enumerate(self.aims, 1):
                md += f"**Objective {idx}.** {aim}\n\n"
        else:
            md += (
                "**Objective 1.** Develop [theory/model/algorithm] for [target problem].\n\n"
                "**Objective 2.** Test predictions through [experiments/simulations/data analysis].\n\n"
                "**Objective 3.** Translate findings into [tool/dataset/educational resource].\n\n"
            )

        md += "## Broader Impacts\n\n"
        md += (
            "The broader impacts of this work include [education and training / broadening participation / "
            "open infrastructure / societal benefit]. Specifically, we will [concrete activity], "
            "thereby [measurable outcome].\n"
        )
        return md

    def _generate_nsfc(self) -> str:
        title = f"研究内容、研究目标及拟解决的关键科学问题：{self.topic}"
        md = self._frontmatter(title)
        md += f"\n# {self.guidance['title']}\n\n"

        md += "## 立项依据摘要\n\n"
        if self.significance:
            md += f"{self.significance}\n\n"
        lit_para = self._literature_paragraph()
        if lit_para:
            md += f"{lit_para}\n\n"
        md += (
            f"围绕{self.topic}，现有研究在[关键方面]存在明显不足。本项目拟以{self.research_question}为核心，"
            f"揭示[科学机制/规律/关系]，为[学科发展/应用需求]提供理论与方法支撑。\n\n"
        )

        md += "## 研究内容\n\n"
        if self.aims:
            for idx, aim in enumerate(self.aims, 1):
                md += f"**研究内容{idx}：** {aim}\n\n"
        else:
            md += (
                "**研究内容一：** 构建[理论模型/实验体系/分析框架]，刻画[核心变量]的[动态/分布/关联]。\n\n"
                "**研究内容二：** 揭示[因素A]对[结果B]的影响机制。\n\n"
                "**研究内容三：** 在[典型场景/样本]中验证上述机制，并评估[应用潜力]。\n\n"
            )

        md += "## 研究目标\n\n"
        md += (
            f"1. 建立{self.topic}的[理论/方法/数据]基础；\n"
            "2. 阐明[关键科学问题]的内在机制；\n"
            "3. 形成可推广至[应用领域]的[模型/技术/策略]。\n\n"
        )

        md += "## 拟解决的关键科学问题\n\n"
        md += (
            f"1. {self.research_question}的[因果/演化/调控]机制是什么？\n"
            "2. [关键变量]如何影响[系统行为]？\n"
            "3. 研究结论在[目标场景]中的适用边界在哪里？\n"
        )
        return md

    def _generate_nkrd(self) -> str:
        title = f"研究目标与内容：{self.topic}"
        md = self._frontmatter(title)
        md += f"\n# {self.guidance['title']}\n\n"

        md += "## 背景与目标\n\n"
        if self.significance:
            md += f"{self.significance}\n\n"
        md += (
            f"面向国家重大需求，本项目聚焦{self.topic}，以{self.research_question}为牵引，"
            f"突破[关键技术/科学问题]，形成[可考核成果]。\n\n"
        )

        md += "## 研究内容\n\n"
        if self.aims:
            for idx, aim in enumerate(self.aims, 1):
                md += f"**内容{idx}：** {aim}\n\n"
        else:
            md += (
                "**内容一：** [需求分析/基础理论/关键技术研发]。\n\n"
                "**内容二：** [系统集成/验证实验/示范应用]。\n\n"
                "**内容三：** [成果转化/标准制定/人才培养]。\n\n"
            )

        md += "## 考核指标关联\n\n"
        md += (
            "| 研究内容 | 考核指标 | 产出形式 |\n"
            "|---|---|---|\n"
            "| 内容一 | [量化指标1] | [论文/专利/软件/标准] |\n"
            "| 内容二 | [量化指标2] | [样机/平台/数据集] |\n"
            "| 内容三 | [量化指标3] | [应用示范/政策建议] |\n"
        )
        return md


def load_literature(query: str, max_results: int = 5) -> List[Dict]:
    """Optionally enrich aims with OpenAlex results; never fail hard."""
    if not query or requests is None:
        return []
    try:
        client = OpenAlexClient()
        return client.search(query, max_results=max_results)
    except RuntimeError:
        return []


def main():
    parser = argparse.ArgumentParser(
        description="Generate a structured Specific Aims / objectives page"
    )
    parser.add_argument(
        "--topic",
        required=True,
        help="Research topic or project title",
    )
    parser.add_argument(
        "--agency",
        choices=["nih", "nsf", "nsfc", "nkrd"],
        default="nih",
        help="Target funding agency (default: nih)",
    )
    parser.add_argument(
        "--question",
        default="",
        help="Core research question",
    )
    parser.add_argument(
        "--hypothesis",
        default="",
        help="Central hypothesis (NIH/NSF style)",
    )
    parser.add_argument(
        "--aims",
        help="Comma-separated list of specific aims/objectives",
    )
    parser.add_argument(
        "--significance",
        default="",
        help="Significance / background paragraph",
    )
    parser.add_argument(
        "--expected-outcomes",
        default="",
        help="Expected outcomes paragraph",
    )
    parser.add_argument(
        "--search-openalex",
        action="store_true",
        help="Use OpenAlex to enrich background with related papers",
    )
    parser.add_argument(
        "--openalex-results",
        type=int,
        default=5,
        help="Number of OpenAlex papers to fetch (default: 5)",
    )
    parser.add_argument(
        "--output",
        "-o",
        required=True,
        help="Output Markdown file",
    )
    args = parser.parse_args()

    aims_list = []
    if args.aims:
        aims_list = [a.strip() for a in args.aims.split(";") if a.strip()]

    literature: List[Dict] = []
    if args.search_openalex:
        literature = load_literature(args.topic, max_results=args.openalex_results)
        if literature:
            print(f"Enriched aims with {len(literature)} OpenAlex result(s).", file=sys.stderr)
        else:
            print("OpenAlex enrichment skipped (offline or no results); generating template.", file=sys.stderr)

    try:
        generator = SpecificAimsGenerator(
            topic=args.topic,
            agency=args.agency,
            research_question=args.question,
            hypothesis=args.hypothesis,
            aims=aims_list,
            significance=args.significance,
            expected_outcomes=args.expected_outcomes,
            literature=literature,
        )
        md = generator.generate()
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    output_path = Path(args.output)
    try:
        output_path.write_text(md, encoding="utf-8")
        print(f"Specific Aims saved to {output_path}")
    except OSError as exc:
        print(f"Error writing output: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
