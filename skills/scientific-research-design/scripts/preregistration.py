#!/usr/bin/env python3
"""Generate an OSF/AsPredicted-style preregistration template."""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


def parse_list(value: Optional[str]) -> List[str]:
    """Parse a comma-separated list."""
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def load_text(path: Optional[str]) -> str:
    """Load optional text from a file."""
    if not path:
        return ""
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        print(f"Warning: could not read file: {exc}", file=sys.stderr)
        return ""


def build_frontmatter(
    title: str, research_question: str, target_journal: str
) -> str:
    """Build YAML frontmatter for the Markdown artifact."""
    return (
        "---\n"
        f'title: "{title or "Study Preregistration"}"\n'
        f'research_question: "{research_question}"\n'
        f'target_journal: "{target_journal}"\n'
        "stage: design\n"
        "generated_by: scientific-research-design\n"
        f"date: {datetime.now().strftime('%Y-%m-%d')}\n"
        'version: "1.0"\n'
        "status: draft\n"
        "---\n\n"
    )


def build_payload(args) -> Dict:
    """Build the preregistration payload."""
    analysis_plan = args.analysis_plan or load_text(args.analysis_plan_file)
    secondary = parse_list(args.secondary_outcomes)
    return {
        "title": args.title or "Study Preregistration",
        "research_question": args.research_question,
        "target_journal": args.target_journal,
        "stage": "design",
        "generated_by": "scientific-research-design",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "version": "1.0",
        "status": "draft",
        "template": args.template,
        "study_info": {
            "title": args.title,
            "authors": parse_list(args.authors),
            "description": args.description,
            "hypothesis": args.hypothesis,
            "design": args.design,
        },
        "variables": {
            "primary_outcome": args.primary_outcome,
            "secondary_outcomes": secondary,
            "exposure": args.exposure,
            "covariates": parse_list(args.covariates),
        },
        "procedures": {
            "participants": args.participants,
            "sampling": args.sampling,
            "materials": args.materials,
            "timeline": args.timeline,
        },
        "analysis_plan": analysis_plan,
        "exclusions": args.exclusions,
        "sample_size": {
            "planned_n": args.planned_n,
            "power": args.power,
            "alpha": args.alpha,
            "effect_size": args.effect_size,
        },
        "other": {
            "exploratory_analyses": args.exploratory,
            "data_sharing": args.data_sharing,
            "code_sharing": args.code_sharing,
            "competing_interests": args.competing_interests,
        },
    }


def to_markdown(payload: Dict) -> str:
    """Convert the preregistration payload to Markdown."""
    md = build_frontmatter(
        payload["title"], payload["research_question"], payload["target_journal"]
    )
    md += f"# {payload['title']}\n\n"
    md += f"**Template style:** {payload['template']}\n\n"
    md += f"**Research question:** {payload['research_question']}\n\n"

    info = payload["study_info"]
    md += "## 1. Study Information\n\n"
    md += f"- **Title:** {info.get('title') or '(not provided)'}\n"
    md += f"- **Authors:** {', '.join(info.get('authors')) or '(not provided)'}\n"
    md += f"- **Description:** {info.get('description') or '(not provided)'}\n"
    md += f"- **Hypothesis:** {info.get('hypothesis') or '(not provided)'}\n"
    md += f"- **Study design:** {info.get('design') or '(not provided)'}\n\n"

    var = payload["variables"]
    md += "## 2. Variables\n\n"
    md += f"- **Primary outcome:** {var.get('primary_outcome') or '(not provided)'}\n"
    md += f"- **Secondary outcomes:** {', '.join(var.get('secondary_outcomes')) or '(none)'}\n"
    md += f"- **Exposure / intervention:** {var.get('exposure') or '(none)'}\n"
    md += f"- **Covariates:** {', '.join(var.get('covariates')) or '(none)'}\n\n"

    proc = payload["procedures"]
    md += "## 3. Procedures\n\n"
    md += f"- **Participants / eligibility:** {proc.get('participants') or '(not provided)'}\n"
    md += f"- **Sampling / recruitment:** {proc.get('sampling') or '(not provided)'}\n"
    md += f"- **Materials / instruments:** {proc.get('materials') or '(not provided)'}\n"
    md += f"- **Timeline:** {proc.get('timeline') or '(not provided)'}\n\n"

    md += "## 4. Sample Size and Power\n\n"
    ss = payload["sample_size"]
    md += f"- **Planned sample size:** {ss.get('planned_n') or '(not provided)'}\n"
    md += f"- **Statistical power (1-β):** {ss.get('power') or '(not provided)'}\n"
    md += f"- **Significance level (α):** {ss.get('alpha') or '(not provided)'}\n"
    md += f"- **Minimum effect size:** {ss.get('effect_size') or '(not provided)'}\n\n"

    md += "## 5. Analysis Plan\n\n"
    if payload["analysis_plan"]:
        md += payload["analysis_plan"]
    else:
        md += "*(No analysis plan provided. Add prespecified analyses here.)*\n"
    md += "\n\n"

    md += "## 6. Exclusion Criteria and Missing Data\n\n"
    md += f"{payload['exclusions'] or '(not provided)'}\n\n"

    other = payload["other"]
    md += "## 7. Other Prespecified Information\n\n"
    md += f"- **Exploratory analyses:** {other.get('exploratory_analyses') or '(none)'}\n"
    md += f"- **Data sharing plan:** {other.get('data_sharing') or '(not provided)'}\n"
    md += f"- **Code sharing plan:** {other.get('code_sharing') or '(not provided)'}\n"
    md += f"- **Competing interests:** {other.get('competing_interests') or '(not provided)'}\n\n"

    md += (
        "---\n\n"
        "*This is a preregistration draft. Before registering on OSF/AsPredicted, "
        "lock the analysis plan and upload a time-stamped PDF.*\n"
    )
    return md


def main():
    parser = argparse.ArgumentParser(
        description="Generate an OSF/AsPredicted-style preregistration template.",
        epilog=(
            "Example: python preregistration.py "
            '--research-question "Does X reduce Y?" --hypothesis "X reduces Y" '
            '--primary-outcome "Y score" --planned-n 200 --output preregistration.md'
        ),
    )
    parser.add_argument(
        "--research-question",
        required=True,
        help="Core research question",
    )
    parser.add_argument(
        "--title",
        default="",
        help="Study title",
    )
    parser.add_argument(
        "--target-journal",
        default="",
        help="Target journal",
    )
    parser.add_argument(
        "--template",
        choices=["osf", "aspredicted"],
        default="osf",
        help="Template style (default: osf)",
    )
    parser.add_argument(
        "--authors",
        default="",
        help="Comma-separated list of authors",
    )
    parser.add_argument(
        "--description",
        default="",
        help="Brief study description",
    )
    parser.add_argument(
        "--hypothesis",
        default="",
        help="Primary hypothesis",
    )
    parser.add_argument(
        "--design",
        default="",
        help="Study design",
    )
    parser.add_argument(
        "--primary-outcome",
        default="",
        help="Primary outcome variable",
    )
    parser.add_argument(
        "--secondary-outcomes",
        default="",
        help="Comma-separated secondary outcomes",
    )
    parser.add_argument(
        "--exposure",
        default="",
        help="Exposure or intervention",
    )
    parser.add_argument(
        "--covariates",
        default="",
        help="Comma-separated covariates",
    )
    parser.add_argument(
        "--participants",
        default="",
        help="Participant eligibility / population",
    )
    parser.add_argument(
        "--sampling",
        default="",
        help="Sampling / recruitment plan",
    )
    parser.add_argument(
        "--materials",
        default="",
        help="Materials / instruments",
    )
    parser.add_argument(
        "--timeline",
        default="",
        help="Study timeline",
    )
    parser.add_argument(
        "--analysis-plan",
        default="",
        help="Inline analysis plan text",
    )
    parser.add_argument(
        "--analysis-plan-file",
        default="",
        help="Path to a file containing the analysis plan",
    )
    parser.add_argument(
        "--exclusions",
        default="",
        help="Exclusion criteria and missing-data handling",
    )
    parser.add_argument(
        "--planned-n",
        default="",
        help="Planned sample size",
    )
    parser.add_argument(
        "--power",
        default="0.80",
        help="Target power (default: 0.80)",
    )
    parser.add_argument(
        "--alpha",
        default="0.05",
        help="Significance level (default: 0.05)",
    )
    parser.add_argument(
        "--effect-size",
        default="",
        help="Minimum effect size used for power analysis",
    )
    parser.add_argument(
        "--exploratory",
        default="",
        help="Exploratory analyses",
    )
    parser.add_argument(
        "--data-sharing",
        default="",
        help="Data sharing plan",
    )
    parser.add_argument(
        "--code-sharing",
        default="",
        help="Code sharing plan",
    )
    parser.add_argument(
        "--competing-interests",
        default="",
        help="Competing interests statement",
    )
    parser.add_argument(
        "--format",
        choices=["json", "markdown"],
        default="markdown",
        help="Output format (default: markdown)",
    )
    parser.add_argument(
        "--output",
        help="Output file path (default: stdout)",
    )
    args = parser.parse_args()

    payload = build_payload(args)

    if args.format == "json":
        output = json.dumps(payload, indent=2, ensure_ascii=False)
    else:
        output = to_markdown(payload)

    if args.output:
        try:
            Path(args.output).write_text(output, encoding="utf-8")
            print(f"Output saved to: {args.output}")
        except OSError as exc:
            print(f"Error writing output: {exc}", file=sys.stderr)
            sys.exit(1)
    else:
        print(output)


if __name__ == "__main__":
    main()
