#!/usr/bin/env python3
"""Generate a causal DAG (Mermaid/Graphviz) and identification strategy."""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


def parse_list(value: Optional[str]) -> List[str]:
    """Parse a comma-separated list, ignoring empty items."""
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def build_mermaid(
    exposure: str,
    outcome: str,
    confounders: List[str],
    mediators: List[str],
    moderators: List[str],
    instrument: Optional[str],
    colliders: List[str],
) -> str:
    """Build a Mermaid flowchart string."""
    x_id = "X"
    y_id = "Y"
    lines = ["graph TD"]
    lines.append(f'    {x_id}["Exposure: {exposure}"]')
    lines.append(f'    {y_id}["Outcome: {outcome}"]')
    lines.append(f"    {x_id} --> {y_id}")

    for i, c in enumerate(confounders, 1):
        cid = f"C{i}"
        lines.append(f'    {cid}["Confounder: {c}"]')
        lines.append(f"    {cid} --> {x_id}")
        lines.append(f"    {cid} --> {y_id}")

    for i, m in enumerate(mediators, 1):
        mid = f"M{i}"
        lines.append(f'    {mid}["Mediator: {m}"]')
        lines.append(f"    {x_id} --> {mid}")
        lines.append(f"    {mid} --> {y_id}")

    for i, mod in enumerate(moderators, 1):
        w_id = f"W{i}"
        lines.append(f'    {w_id}["Moderator: {mod}"]')
        lines.append(f"    {w_id} -. moderates .-> {x_id}")
        lines.append(f"    {w_id} -. moderates .-> {y_id}")

    for i, col in enumerate(colliders, 1):
        col_id = f"Col{i}"
        lines.append(f'    {col_id}["Collider: {col}"]')
        lines.append(f"    {x_id} --> {col_id}")
        lines.append(f"    {y_id} --> {col_id}")

    if instrument:
        z_id = "Z"
        lines.append(f'    {z_id}["Instrument: {instrument}"]')
        lines.append(f"    {z_id} --> {x_id}")

    # Unobserved confounding placeholder
    if not instrument:
        lines.append('    U["Unobserved confounders"]')
        lines.append(f"    U -.-> {x_id}")
        lines.append(f"    U -.-> {y_id}")

    return "\n".join(lines)


def build_graphviz(
    exposure: str,
    outcome: str,
    confounders: List[str],
    mediators: List[str],
    moderators: List[str],
    instrument: Optional[str],
    colliders: List[str],
) -> str:
    """Build a Graphviz DOT string."""
    x_id = "X"
    y_id = "Y"
    lines = ["digraph CausalDAG {"]
    lines.append('    rankdir=LR;')
    lines.append(f'    X [label="{exposure}"];')
    lines.append(f'    Y [label="{outcome}"];')
    lines.append(f"    {x_id} -> {y_id};")

    for i, c in enumerate(confounders, 1):
        lines.append(f'    C{i} [label="{c}"];')
        lines.append(f"    C{i} -> {x_id};")
        lines.append(f"    C{i} -> {y_id};")

    for i, m in enumerate(mediators, 1):
        lines.append(f'    M{i} [label="{m}"];')
        lines.append(f"    {x_id} -> M{i};")
        lines.append(f"    M{i} -> {y_id};")

    for i, mod in enumerate(moderators, 1):
        lines.append(f'    W{i} [label="{mod}"];')
        lines.append(f"    W{i} -> {x_id} [style=dashed,label=moderates];")
        lines.append(f"    W{i} -> {y_id} [style=dashed,label=moderates];")

    for i, col in enumerate(colliders, 1):
        lines.append(f'    Col{i} [label="{col}"];')
        lines.append(f"    {x_id} -> Col{i};")
        lines.append(f"    {y_id} -> Col{i};")

    if instrument:
        lines.append(f'    Z [label="{instrument}"];')
        lines.append(f"    Z -> {x_id};")

    lines.append('    U [label="Unobserved confounders",style=dashed];')
    lines.append(f"    U -> {x_id} [style=dashed];")
    lines.append(f"    U -> {y_id} [style=dashed];")

    lines.append("}")
    return "\n".join(lines)


def identify_strategy(
    design: str,
    confounders: List[str],
    mediators: List[str],
    instrument: Optional[str],
    colliders: List[str],
) -> Dict:
    """Recommend an identification strategy based on the DAG and design."""
    strategy = {
        "design": design,
        "identification_method": "observational adjustment",
        "adjustment_set": confounders,
        "avoid_conditioning_on": mediators + colliders,
        "instrumental_variable": instrument,
        "natural_experiment": False,
        "recommended_analyses": [],
        "threats": [],
        "sensitivity_analyses": [],
    }

    if design.lower() in ("rct", "randomized controlled trial", "experiment"):
        strategy["identification_method"] = "randomization"
        strategy["adjustment_set"] = []
        strategy["recommended_analyses"] = [
            "Intent-to-treat (ITT) estimate",
            "Per-protocol or complier-average causal effect (CACE) if non-compliance is present",
            "Baseline balance table",
        ]
        strategy["threats"] = [
            "Differential attrition",
            "Contamination or spillover",
            "Imperfect compliance",
        ]
        strategy["sensitivity_analyses"] = [
            "Worst-case bounds for missing outcomes",
            "Trimmed means for attrition",
        ]
    elif instrument:
        strategy["identification_method"] = "instrumental variables (IV)"
        strategy["recommended_analyses"] = [
            "Two-stage least squares (2SLS)",
            "Weak-instrument diagnostics (F-statistic)",
            "Over-identification tests if multiple instruments",
        ]
        strategy["threats"] = [
            "Violation of exclusion restriction",
            "Weak instrument bias",
            "Instrument validity depends on unobserved confounders of instrument and outcome",
        ]
        strategy["sensitivity_analyses"] = [
            "Bounds under partial identification",
            "Falsification tests using alternative instruments",
        ]
    else:
        if mediators:
            strategy["recommended_analyses"].append(
                "Mediation analysis with sequential ignorability assumptions"
            )
        strategy["recommended_analyses"].extend(
            [
                "Regression with prespecified covariate adjustment",
                "Propensity score weighting or matching if exposure is non-randomized",
                "Doubly-robust estimation (AIPW / TMLE)",
            ]
        )
        strategy["threats"].extend(
            [
                "Unmeasured confounding",
                "Selection bias / collider stratification",
                "Model misspecification",
            ]
        )
        strategy["sensitivity_analyses"].extend(
            [
                "E-value for unmeasured confounding",
                "Negative controls",
                "Bias-factor sensitivity analysis",
            ]
        )

    return strategy


def build_frontmatter(
    title: str, research_question: str, target_journal: str
) -> str:
    """Build YAML frontmatter for the Markdown artifact."""
    return (
        "---\n"
        f'title: "{title or "Causal DAG and Identification Strategy"}"\n'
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
    """Build the JSON payload."""
    confounders = parse_list(args.confounders)
    mediators = parse_list(args.mediators)
    moderators = parse_list(args.moderators)
    colliders = parse_list(args.colliders)

    mermaid = build_mermaid(
        args.exposure,
        args.outcome,
        confounders,
        mediators,
        moderators,
        args.instrument,
        colliders,
    )
    graphviz = build_graphviz(
        args.exposure,
        args.outcome,
        confounders,
        mediators,
        moderators,
        args.instrument,
        colliders,
    )
    strategy = identify_strategy(
        args.design, confounders, mediators, args.instrument, colliders
    )

    return {
        "title": args.title or "Causal DAG and Identification Strategy",
        "research_question": args.research_question,
        "target_journal": args.target_journal,
        "stage": "design",
        "generated_by": "scientific-research-design",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "version": "1.0",
        "status": "draft",
        "exposure": args.exposure,
        "outcome": args.outcome,
        "confounders": confounders,
        "mediators": mediators,
        "moderators": moderators,
        "colliders": colliders,
        "instrument": args.instrument,
        "design": args.design,
        "mermaid_diagram": mermaid,
        "graphviz_dot": graphviz,
        "identification_strategy": strategy,
    }


def to_markdown(payload: Dict) -> str:
    """Convert the payload to Markdown."""
    md = build_frontmatter(
        payload["title"], payload["research_question"], payload["target_journal"]
    )
    md += f"# {payload['title']}\n\n"
    md += f"**Research question:** {payload['research_question']}\n\n"
    md += f"**Exposure:** {payload['exposure']}  \n"
    md += f"**Outcome:** {payload['outcome']}  \n"
    md += f"**Design:** {payload['design']}\n\n"

    md += "## Causal DAG (Mermaid)\n\n"
    md += "```mermaid\n"
    md += payload["mermaid_diagram"]
    md += "\n```\n\n"

    md += "## Causal DAG (Graphviz DOT)\n\n"
    md += "```dot\n"
    md += payload["graphviz_dot"]
    md += "\n```\n\n"

    md += "## Variable Summary\n\n"
    md += "| Type | Variables |\n"
    md += "|------|-----------|\n"
    md += f"| Exposure | {payload['exposure']} |\n"
    md += f"| Outcome | {payload['outcome']} |\n"
    md += f"| Confounders | {', '.join(payload['confounders']) or 'None listed'} |\n"
    md += f"| Mediators | {', '.join(payload['mediators']) or 'None listed'} |\n"
    md += f"| Moderators | {', '.join(payload['moderators']) or 'None listed'} |\n"
    md += f"| Colliders | {', '.join(payload['colliders']) or 'None listed'} |\n"
    md += f"| Instrument | {payload['instrument'] or 'None listed'} |\n\n"

    strat = payload["identification_strategy"]
    md += "## Identification Strategy\n\n"
    md += f"**Method:** {strat['identification_method']}\n\n"
    md += f"**Adjustment set:** {', '.join(strat['adjustment_set']) or '(empty)'}\n\n"
    avoid = strat["avoid_conditioning_on"]
    md += f"**Do NOT condition on (mediators / colliders):** {', '.join(avoid) or '(none)'}\n\n"
    if strat["instrumental_variable"]:
        md += f"**Instrumental variable:** {strat['instrumental_variable']}\n\n"
    md += "### Recommended analyses\n\n"
    for item in strat["recommended_analyses"]:
        md += f"- {item}\n"
    md += "\n### Key threats\n\n"
    for item in strat["threats"]:
        md += f"- {item}\n"
    md += "\n### Sensitivity analyses\n\n"
    for item in strat["sensitivity_analyses"]:
        md += f"- {item}\n"
    md += "\n"
    md += (
        "---\n\n"
        "*Validate the DAG with subject-matter experts and update the adjustment "
        "set before locking the analysis plan.*\n"
    )
    return md


def main():
    parser = argparse.ArgumentParser(
        description="Generate a causal DAG and identification strategy.",
        epilog=(
            "Example: python causal_dag.py "
            '--exposure "Drug A" --outcome "Tumor shrinkage" '
            '--confounders "age,sex,baseline_severity" --design observational'
        ),
    )
    parser.add_argument(
        "--research-question",
        required=True,
        help="Core research question",
    )
    parser.add_argument(
        "--exposure",
        required=True,
        help="Exposure or intervention variable",
    )
    parser.add_argument(
        "--outcome",
        required=True,
        help="Outcome variable",
    )
    parser.add_argument(
        "--design",
        default="observational",
        help="Study design (e.g., RCT, observational, cohort, case-control)",
    )
    parser.add_argument(
        "--confounders",
        default="",
        help="Comma-separated list of confounders",
    )
    parser.add_argument(
        "--mediators",
        default="",
        help="Comma-separated list of mediators",
    )
    parser.add_argument(
        "--moderators",
        default="",
        help="Comma-separated list of moderators",
    )
    parser.add_argument(
        "--colliders",
        default="",
        help="Comma-separated list of colliders to avoid conditioning on",
    )
    parser.add_argument(
        "--instrument",
        default="",
        help="Instrumental variable (if any)",
    )
    parser.add_argument(
        "--title",
        default="",
        help="Title of the study",
    )
    parser.add_argument(
        "--target-journal",
        default="",
        help="Target journal",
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
