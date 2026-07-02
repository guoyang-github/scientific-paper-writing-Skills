#!/usr/bin/env python3
"""
Resubmission Strategy Generator

Parse a file containing previous-round reviewer comments (plain text or Markdown)
and generate a structured resubmission strategy: classify comments by severity,
map them to proposal sections, and produce a prioritized revision outline.

Supports NIH A1, NSF revised submission, NSFC 修改后重报, and NKRD 答辩后修改.
Output is a Markdown document with YAML frontmatter following the artifact schema.
"""

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple


SEVERITY_LABELS = {
    "major": ["major", "major comment", "concern", "weakness", "serious", "significant",
              "insufficient", "inadequate", "overly ambitious", "not feasible", "flaw",
              "重大意见", "主要问题", "严重不足", "创新性不足", "基础薄弱", "方案不合理"],
    "minor": ["minor", "minor comment", "clarify", "typo", "wording", "formatting",
              "suggestion", "consider", "please clarify", "minor concern",
              "小意见", "表述不清", "格式问题", "建议补充"],
}

SECTION_KEYWORDS = {
    "specific_aims": ["aim", "objective", "hypothesis", "specific aim", "研究内容", "研究目标", "关键科学问题"],
    "significance": ["significance", "broader impacts", "importance", "意义", "科学价值", "应用前景"],
    "innovation": ["innovation", "novelty", "originality", "创新", "创新性", "特色"],
    "approach": ["approach", "methods", "design", "feasibility", "研究方案", "技术路线", "可行性"],
    "preliminary_data": ["preliminary data", "feasibility", "pilot", "研究基础", "前期工作", "预实验"],
    "team": ["investigator", "team", "expertise", "environment", "团队", "申请人", "研究条件"],
    "budget": ["budget", "cost", "budget justification", "经费", "预算"],
}


class ReviewComment:
    """Single parsed reviewer comment."""

    def __init__(self, text: str, reviewer: str = "", comment_id: str = "", severity: Optional[str] = None):
        self.text = text.strip()
        self.reviewer = reviewer.strip()
        self.comment_id = comment_id.strip()
        self.severity = (severity or "").lower() if severity else self._classify_severity()
        self.sections = self._map_sections()

    def _classify_severity(self) -> str:
        lower = self.text.lower()
        major_score = sum(lower.count(k) for k in SEVERITY_LABELS["major"])
        minor_score = sum(lower.count(k) for k in SEVERITY_LABELS["minor"])
        if major_score > minor_score:
            return "major"
        if minor_score > 0:
            return "minor"
        # Default to major if the comment asks a direct question or is long.
        if "?" in self.text or len(self.text) > 150:
            return "major"
        return "minor"

    def _map_sections(self) -> List[str]:
        lower = self.text.lower()
        matched = []
        for section, keywords in SECTION_KEYWORDS.items():
            if any(kw in lower for kw in keywords):
                matched.append(section)
        if not matched:
            matched.append("general")
        return matched


class ResubmissionStrategy:
    """Parse review comments and generate a revision strategy."""

    def __init__(self, text: str, agency: str = "nih"):
        self.text = text
        self.agency = agency.lower()
        self.comments: List[ReviewComment] = []
        self.parse_comments()

    def parse_comments(self) -> None:
        """Split review text into individual comments."""
        comments_found: List[ReviewComment] = []

        # English headers like "Major comment 1:", "Minor Comment 2.".
        header_pattern = re.compile(
            r"(?:Reviewer\s*[#]?\s*\d+[\s:：\-]*)?(?P<severity>Major|Minor)?\s*[Cc]omment\s*(?P<id>\d+)[\s:：.)]+"
            r"(?P<body>.+?)(?=\n(?:Reviewer\s*[#]?\s*\d+[\s:：\-]*)?(?:Major|Minor)?\s*[Cc]omment\s*\d+[\s:：.)]|$)",
            re.DOTALL | re.IGNORECASE,
        )
        for m in header_pattern.finditer(self.text):
            body = m.group("body").strip().replace("\n", " ")
            if len(body) >= 5:
                severity = m.group("severity")
                cid = m.group("id")
                comments_found.append(ReviewComment(body, comment_id=cid, severity=severity))

        # Chinese headers like "意见1：..." or "问题2：...".
        if not comments_found:
            cn_pattern = re.compile(
                r"(?P<severity>主要|重大|大|次要|小)?\s*(?:意见|问题|评审意见)\s*(?P<id>\d+)[\s:：.)]+"
                r"(?P<body>.+?)(?=\n\s*(?:主要|重大|大|次要|小)?\s*(?:意见|问题|评审意见)\s*\d+[\s:：.)]|$)",
                re.DOTALL | re.IGNORECASE,
            )
            for m in cn_pattern.finditer(self.text):
                body = m.group("body").strip().replace("\n", " ")
                if len(body) >= 5:
                    sev_map = {"主要": "major", "重大": "major", "大": "major", "次要": "minor", "小": "minor"}
                    severity = sev_map.get(m.group("severity")) if m.group("severity") else None
                    cid = m.group("id")
                    comments_found.append(ReviewComment(body, comment_id=cid, severity=severity))

        if not comments_found:
            # Fallback: split by blank lines / sentences.
            chunks = [c.strip() for c in re.split(r"\n\s*\n", self.text) if len(c.strip()) >= 5]
            for idx, chunk in enumerate(chunks, 1):
                comments_found.append(ReviewComment(chunk, comment_id=str(idx)))

        self.comments = comments_found

    def summarize(self) -> Dict:
        major = [c for c in self.comments if c.severity == "major"]
        minor = [c for c in self.comments if c.severity == "minor"]
        section_counts: Dict[str, int] = {}
        for c in self.comments:
            for s in c.sections:
                section_counts[s] = section_counts.get(s, 0) + 1
        return {
            "total_comments": len(self.comments),
            "major_comments": len(major),
            "minor_comments": len(minor),
            "section_counts": section_counts,
            "agency": self.agency,
        }

    def build_strategy(self) -> List[Dict]:
        """Generate prioritized revision actions."""
        # Sort comments: major first, then by section frequency.
        sorted_comments = sorted(
            self.comments,
            key=lambda c: (0 if c.severity == "major" else 1, -len(c.sections)),
        )
        actions = []
        for idx, comment in enumerate(sorted_comments, 1):
            action = self._suggest_action(comment)
            actions.append({
                "priority": idx,
                "comment_id": comment.comment_id or str(idx),
                "severity": comment.severity,
                "sections": comment.sections,
                "comment": comment.text,
                "recommended_action": action,
            })
        return actions

    def _suggest_action(self, comment: ReviewComment) -> str:
        section = comment.sections[0] if comment.sections else "general"
        severity = comment.severity

        action_map = {
            "specific_aims": {
                "major": "Reframe or narrow the aims; ensure each aim is testable and independent.",
                "minor": "Clarify aim statements and add explicit hypotheses or deliverables.",
            },
            "significance": {
                "major": "Strengthen the significance argument with disease burden, gap analysis, or societal need.",
                "minor": "Add a stronger opening sentence or explicit statement of importance.",
            },
            "innovation": {
                "major": "Differentiate from prior work more clearly; add preliminary evidence supporting novelty.",
                "minor": "Refine innovation claims and cite relevant prior work.",
            },
            "approach": {
                "major": "Revise methods, add controls/alternatives, justify sample sizes, or address feasibility concerns.",
                "minor": "Add methodological details, timelines, or risk mitigation sentences.",
            },
            "preliminary_data": {
                "major": "Add new preliminary data, pilot results, or feasibility evidence.",
                "minor": "Reorganize existing data or add figure references to support claims.",
            },
            "team": {
                "major": "Add missing expertise, collaborators, or letters of support.",
                "minor": "Clarify roles and contributions of team members.",
            },
            "budget": {
                "major": "Rejustify costs and align budget with revised aims.",
                "minor": "Correct budget calculations or add missing justifications.",
            },
            "general": {
                "major": "Address this high-level concern explicitly in the introduction or resubmission letter.",
                "minor": "Incorporate this clarification where most relevant in the narrative.",
            },
        }
        return action_map.get(section, action_map["general"]).get(severity, action_map["general"]["minor"])

    def to_markdown(self, proposal_title: str = "", topic: str = "") -> str:
        today = datetime.now().strftime("%Y-%m-%d")
        title = proposal_title or "Resubmission Strategy"
        summary = self.summarize()
        actions = self.build_strategy()

        md = f"""---
title: "{title}"
research_question: "{topic}"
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

# Resubmission Strategy

**Agency**: {self.agency.upper()}

**Proposal Title**: {proposal_title or 'Not provided'}

**Core Topic**: {topic or 'Not provided'}

## Review Summary

- **Total comments parsed**: {summary['total_comments']}
- **Major comments**: {summary['major_comments']}
- **Minor comments**: {summary['minor_comments']}

### Comments by Section

| Section | Count |
|---|---|
"""
        for section, count in sorted(summary["section_counts"].items(), key=lambda x: -x[1]):
            md += f"| {section.replace('_', ' ').title()} | {count} |\n"

        md += """
## Agency-Specific Resubmission Notes

"""
        if self.agency == "nih":
            md += (
                "For an NIH A1 resubmission, prepare a 1-page Introduction to the Revised Application. "
                "Address every major criticism with a bullet-point response, cite new data, and indicate "
                "where changes appear (page/paragraph). Be respectful but confident.\n\n"
            )
        elif self.agency == "nsf":
            md += (
                "NSF does not require a formal introduction to resubmission, but the revised proposal "
                "should visibly incorporate reviewer feedback. Consider adding a brief response document "
                "for the program officer if panel comments were provided.\n\n"
            )
        elif self.agency == "nsfc":
            md += (
                "NSFC allows resubmission after revision without a formal A1 mechanism. Focus on: "
                "(1) strengthening innovation claims, (2) adding preliminary data if基础研究 was criticized, "
                "(3) refining技术路线 if可行性 was questioned, and (4) ensuring the abstract stays within 400 characters.\n\n"
            )
        elif self.agency == "nkrd":
            md += (
                "For NKRD, ensure every revision tightens alignment with the指南方向 and strengthens "
                "quantitative考核指标. If答辩 feedback is available, prepare point-by-point responses and "
                "update the project-task breakdown accordingly.\n\n"
            )
        else:
            md += "Follow the agency's resubmission guidance and address every comment explicitly.\n\n"

        md += "## Prioritized Revision Actions\n\n"
        for action in actions:
            severity_icon = "🔴" if action["severity"] == "major" else "🟡"
            md += (
                f"### {severity_icon} Priority {action['priority']} "
                f"(Comment {action['comment_id']}) — {action['severity'].upper()}\n\n"
            )
            md += f"**Affected sections**: {', '.join(action['sections'])}\n\n"
            md += f"**Reviewer comment**: {action['comment']}\n\n"
            md += f"**Recommended action**: {action['recommended_action']}\n\n"
            md += "**Response draft** (edit for tone and accuracy):\n\n"
            md += f"> We thank the reviewer for this comment. We have [revised/clarified/added] "
            md += f"the [section] to address this concern. Specifically, [specific change]. "
            md += f"See revised [page/line/section] for details.\n\n"

        md += """## Revision Checklist

- [ ] Address every major comment in the narrative or resubmission letter.
- [ ] Add new preliminary data, citations, or analyses where requested.
- [ ] Reconcile aims, methods, budget, and timeline after changes.
- [ ] Run compliance checker (page limits, font, margins, required sections).
- [ ] Obtain fresh letters of support if team/collaboration changed.
- [ ] Have a colleague perform a mock-panel review before resubmission.

## Submission Timing

Aim to resubmit only after substantive improvements are evident. For NIH, you may use the full
37-month resubmission window to acquire new data if needed; for NSFC/NKRD, treat the revision as
a new application and ensure it respects current限项 rules.
"""
        return md


def main():
    parser = argparse.ArgumentParser(
        description="Generate a resubmission strategy from reviewer comments"
    )
    parser.add_argument(
        "comments",
        help="Path to file containing reviewer comments (.md or .txt)",
    )
    parser.add_argument(
        "--agency",
        choices=["nih", "nsf", "nsfc", "nkrd"],
        default="nih",
        help="Funding agency (default: nih)",
    )
    parser.add_argument(
        "--title",
        default="",
        help="Proposal title",
    )
    parser.add_argument(
        "--topic",
        default="",
        help="Core research topic/question",
    )
    parser.add_argument(
        "--output",
        "-o",
        required=True,
        help="Output Markdown file",
    )
    args = parser.parse_args()

    comments_path = Path(args.comments)
    if not comments_path.exists():
        print(f"Error: Comments file not found: {args.comments}", file=sys.stderr)
        sys.exit(1)

    try:
        text = comments_path.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"Error reading comments file: {exc}", file=sys.stderr)
        sys.exit(1)

    if not text.strip():
        print("Error: Empty comments file.", file=sys.stderr)
        sys.exit(1)

    strategy = ResubmissionStrategy(text, agency=args.agency)
    md = strategy.to_markdown(proposal_title=args.title, topic=args.topic)

    output_path = Path(args.output)
    try:
        output_path.write_text(md, encoding="utf-8")
        print(f"Resubmission strategy saved to {output_path}")
    except OSError as exc:
        print(f"Error writing output: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
