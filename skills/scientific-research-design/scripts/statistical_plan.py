#!/usr/bin/env python3
"""Generate a statistical analysis plan and power-analysis parameter table."""

import argparse
import json
import math
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple


def parse_list(value: Optional[str]) -> List[str]:
    """Parse a comma-separated list."""
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def normal_cdf(z: float) -> float:
    """Standard normal cumulative distribution function."""
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def normal_ppf(p: float) -> float:
    """Standard normal quantile function using statistics.NormalDist."""
    from statistics import NormalDist

    if p <= 0.0:
        return -float("inf")
    if p >= 1.0:
        return float("inf")
    return NormalDist().inv_cdf(p)


def power_two_sample_t(
    n_per_group: float, effect_size_d: Optional[float] = None, sd: Optional[float] = None, delta: Optional[float] = None
) -> float:
    """Approximate power for a two-sample t-test with equal group sizes."""
    if effect_size_d is not None:
        # Cohen's d: delta/sigma = d
        sigma_ratio = 1.0 / abs(effect_size_d)
    elif sd is not None and delta is not None and delta != 0:
        sigma_ratio = abs(sd / delta)
    else:
        return float("nan")
    ncp = math.sqrt(n_per_group / 2.0) / sigma_ratio
    # Two-sided alpha = 0.05 by default for this quick check
    z_alpha = normal_ppf(0.975)
    return normal_cdf(ncp - z_alpha)


def required_n_per_group(
    target_power: float, alpha: float, effect_size_d: Optional[float] = None, sd: Optional[float] = None, delta: Optional[float] = None
) -> Optional[int]:
    """Required sample size per group for a two-sided two-sample t-test."""
    z_alpha = normal_ppf(1.0 - alpha / 2.0)
    z_beta = normal_ppf(target_power)
    if z_beta < 0:
        z_beta = 0
    if effect_size_d is not None:
        if effect_size_d == 0:
            return None
        n = 2.0 * ((z_alpha + z_beta) ** 2) / (effect_size_d ** 2)
    elif sd is not None and delta is not None and delta != 0:
        n = 2.0 * ((z_alpha + z_beta) ** 2) * (sd ** 2) / (delta ** 2)
    else:
        return None
    return math.ceil(n)


def build_frontmatter(
    title: str, research_question: str, target_journal: str
) -> str:
    """Build YAML frontmatter for the Markdown artifact."""
    return (
        "---\n"
        f'title: "{title or "Statistical Analysis Plan"}"\n'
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
    """Build the statistical plan payload."""
    alpha = float(args.alpha)
    power = float(args.power)
    effect_d = float(args.effect_size) if args.effect_size else None
    sd = float(args.sd) if args.sd else None
    raw_delta = float(args.raw_effect) if args.raw_effect else None
    planned_total = int(args.planned_n) if args.planned_n else None

    n_per_group = required_n_per_group(power, alpha, effect_d, sd, raw_delta)
    total_required = n_per_group * 2 if n_per_group else None
    achieved_power = None
    if planned_total and planned_total > 0:
        achieved_power = power_two_sample_t(
            planned_total / 2.0, effect_d, sd, raw_delta
        )

    return {
        "title": args.title or "Statistical Analysis Plan",
        "research_question": args.research_question,
        "target_journal": args.target_journal,
        "stage": "design",
        "generated_by": "scientific-research-design",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "version": "1.0",
        "status": "draft",
        "design": args.design,
        "primary_outcome": args.primary_outcome,
        "secondary_outcomes": parse_list(args.secondary_outcomes),
        "exposure": args.exposure,
        "covariates": parse_list(args.covariates),
        "planned_test": args.test,
        "alpha": alpha,
        "target_power": power,
        "effect_size_d": effect_d,
        "sd": sd,
        "raw_effect": raw_delta,
        "planned_total_n": planned_total,
        "required_n_per_group": n_per_group,
        "required_total_n": total_required,
        "achieved_power": achieved_power,
        "multiple_comparisons": args.multiple_comparisons,
        "missing_data": args.missing_data,
        "subgroup_analyses": args.subgroup_analyses,
        "software": args.software,
        "reporting_guideline": args.reporting_guideline,
    }


def to_markdown(payload: Dict) -> str:
    """Convert the statistical plan payload to Markdown."""
    md = build_frontmatter(
        payload["title"], payload["research_question"], payload["target_journal"]
    )
    md += f"# {payload['title']}\n\n"
    md += f"**Research question:** {payload['research_question']}\n\n"
    md += f"**Study design:** {payload['design'] or '(not provided)'}\n\n"

    md += "## 1. Objectives and Endpoints\n\n"
    md += f"- **Primary outcome:** {payload['primary_outcome'] or '(not provided)'}\n"
    sec = payload["secondary_outcomes"]
    md += f"- **Secondary outcomes:** {', '.join(sec) or '(none)'}\n"
    md += f"- **Exposure / intervention:** {payload['exposure'] or '(none)'}\n"
    md += f"- **Covariates:** {', '.join(payload['covariates']) or '(none)'}\n\n"

    md += "## 2. Power and Sample Size\n\n"
    md += "| Parameter | Value | Notes |\n"
    md += "|-----------|-------|-------|\n"
    md += f"| Significance level (α) | {payload['alpha']} | two-sided |\n"
    md += f"| Target power (1-β) | {payload['target_power']} | |\n"
    md += f"| Planned test | {payload['planned_test'] or '(not specified)'} | |\n"
    md += f"| Effect size (Cohen's d) | {payload['effect_size_d'] if payload['effect_size_d'] is not None else '(not provided)'} | |\n"
    md += f"| Standard deviation | {payload['sd'] if payload['sd'] is not None else '(not provided)'} | |\n"
    md += f"| Raw effect size (Δ) | {payload['raw_effect'] if payload['raw_effect'] is not None else '(not provided)'} | |\n"
    md += (
        f"| Required n per group | "
        f"{payload['required_n_per_group'] if payload['required_n_per_group'] is not None else '(insufficient info)'}"
        f" | based on normal approximation |\n"
    )
    md += (
        f"| Required total N | "
        f"{payload['required_total_n'] if payload['required_total_n'] is not None else '(insufficient info)'}"
        f" | equal allocation |\n"
    )
    md += (
        f"| Planned total N | "
        f"{payload['planned_total_n'] if payload['planned_total_n'] is not None else '(not provided)'}"
        f" | |\n"
    )
    md += (
        f"| Achieved power at planned N | "
        f"{f'{payload['achieved_power']:.3f}' if payload['achieved_power'] is not None else '(insufficient info)'}"
        f" | two-sample t approximation |\n"
    )
    md += "\n"

    md += "## 3. Statistical Tests and Models\n\n"
    md += (
        f"**Primary analysis:** {payload['planned_test'] or '(not specified)'}\n\n"
    )
    md += (
        "- State assumptions (normality, homoscedasticity, independence) and "
        "diagnostic checks.\n"
        "- Specify the exact regression equation or contrast.\n"
        "- Prespecify transformations, link functions, and variance structures.\n\n"
    )

    md += "## 4. Multiplicity and Error Control\n\n"
    md += f"**Multiple-comparisons strategy:** {payload['multiple_comparisons'] or 'none'}\n\n"
    md += (
        "- Primary outcome is tested at α without correction unless secondary "
        "outcomes are formally part of the confirmatory family.\n"
        "- Report all tests, effect sizes, and confidence intervals.\n\n"
    )

    md += "## 5. Missing Data and Sensitivity\n\n"
    md += f"{payload['missing_data'] or '(not provided — add missing-data handling strategy)'}\n\n"

    md += "## 6. Subgroup and Exploratory Analyses\n\n"
    md += f"{payload['subgroup_analyses'] or '(none prespecified)'}\n\n"

    md += "## 7. Software and Reproducibility\n\n"
    md += f"**Planned software:** {payload['software'] or '(not specified)'}\n\n"
    md += (
        "- Analysis code will be version-controlled and shared alongside "
        "de-identified data where permitted.\n\n"
    )

    md += "## 8. Reporting Standards\n\n"
    md += (
        f"**Reporting guideline:** {payload['reporting_guideline'] or '(not specified)'}\n\n"
    )
    md += (
        "- Report effect sizes with confidence intervals, exact p-values, and "
        "diagnostic results.\n"
        "- Distinguish confirmatory from exploratory analyses.\n\n"
    )

    md += (
        "---\n\n"
        "*Use this plan as a draft. Validate sample-size calculations with a "
        "dedicated power-analysis package (e.g., G*Power, statsmodels, simr) "
        "before preregistration.*\n"
    )
    return md


def main():
    parser = argparse.ArgumentParser(
        description="Generate a statistical analysis plan and power table.",
        epilog=(
            "Example: python statistical_plan.py "
            '--research-question "Does X reduce Y?" --design "two-arm RCT" '
            '--primary-outcome "Y score" --effect-size 0.5 --planned-n 128 '
            '--output statistical_plan.md'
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
        help="Project title",
    )
    parser.add_argument(
        "--target-journal",
        default="",
        help="Target journal",
    )
    parser.add_argument(
        "--design",
        default="",
        help="Study design (e.g., two-arm RCT, cohort, crossover)",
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
        "--test",
        default="two-sample t-test",
        help="Planned statistical test",
    )
    parser.add_argument(
        "--alpha",
        default="0.05",
        help="Significance level (default: 0.05)",
    )
    parser.add_argument(
        "--power",
        default="0.80",
        help="Target power (default: 0.80)",
    )
    parser.add_argument(
        "--effect-size",
        default="",
        help="Expected Cohen's d (standardized effect)",
    )
    parser.add_argument(
        "--sd",
        default="",
        help="Outcome standard deviation (for raw-effect calculation)",
    )
    parser.add_argument(
        "--raw-effect",
        default="",
        help="Expected raw effect size (Δ)",
    )
    parser.add_argument(
        "--planned-n",
        default="",
        help="Planned total sample size",
    )
    parser.add_argument(
        "--multiple-comparisons",
        default="",
        help="Multiplicity adjustment (e.g., Bonferroni, FDR, hierarchical)",
    )
    parser.add_argument(
        "--missing-data",
        default="",
        help="Missing-data handling strategy",
    )
    parser.add_argument(
        "--subgroup-analyses",
        default="",
        help="Prespecified subgroup analyses",
    )
    parser.add_argument(
        "--software",
        default="",
        help="Statistical software",
    )
    parser.add_argument(
        "--reporting-guideline",
        default="",
        help="Reporting guideline (e.g., CONSORT, STROBE, PRISMA)",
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
