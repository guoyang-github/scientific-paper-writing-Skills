#!/usr/bin/env python3
"""Generate and evaluate 3-5 competing hypotheses for a research question."""

import argparse
import json
import sys
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

OPENALEX_URL = "https://api.openalex.org/works"


def fetch_openalex_evidence(query: str, count: int = 5) -> tuple[List[Dict], str]:
    """Fetch supporting evidence from OpenAlex, degrading gracefully on failure."""
    if not query:
        return [], "No query provided"
    try:
        url = f"{OPENALEX_URL}?search={urllib.parse.quote(query)}&per-page={count}"
        req = urllib.request.Request(url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        results = []
        for work in data.get("results", []):
            title = work.get("display_name", "")
            doi = work.get("doi", "")
            year = work.get("publication_year")
            if not title:
                continue
            results.append(
                {
                    "title": title,
                    "doi": doi,
                    "year": year,
                    "url": doi or work.get("id", ""),
                }
            )
        return results, ""
    except Exception as exc:
        return [], f"OpenAlex search unavailable ({exc}). Add literature manually."


def load_context(path: Optional[str]) -> str:
    """Load optional context from a file."""
    if not path:
        return ""
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        print(f"Warning: could not read context file: {exc}", file=sys.stderr)
        return ""


def generate_hypotheses(research_question: str, context: str, num: int) -> List[Dict]:
    """Generate a structured set of competing hypotheses."""
    if num < 3:
        num = 3
    if num > 5:
        num = 5

    base = [
        {
            "id": "H1",
            "statement": (
                "The primary mechanistic hypothesis: the observed phenomenon is "
                "driven by a direct causal pathway consistent with the current "
                "theoretical framework."
            ),
            "mechanism": (
                "A putative exposure or intervention acts through a known or "
                "plausible mechanism to produce the outcome, with minimal "
                "mediation by unmeasured variables."
            ),
            "predictions": [
                "The effect remains robust after adjusting for measured confounders.",
                "The effect size is in the expected direction and of practical importance.",
                "Dose-response or temporal gradients, if measured, align with the mechanism.",
            ],
            "quality_scores": {
                "testability": "high",
                "falsifiability": "high",
                "parsimony": "high",
                "explanatory_power": "medium",
                "consistency": "high",
                "novelty": "low",
            },
            "strengths": [
                "Aligns with established literature",
                "Directly testable with standard designs",
            ],
            "weaknesses": [
                "May be perceived as incremental",
                "Assumes the current causal model is adequate",
            ],
        },
        {
            "id": "H2",
            "statement": (
                "The alternative mechanism hypothesis: the same pattern is produced "
                "by a different causal pathway than the one usually invoked."
            ),
            "mechanism": (
                "An alternative mediator or intermediate process transmits the effect, "
                "implying that interventions targeting the primary pathway may be "
                "ineffective or partially effective."
            ),
            "predictions": [
                "The direct effect of the exposure is attenuated or null after accounting for the mediator.",
                "The mediator predicts the outcome independent of the exposure.",
                "Interventions on the mediator alter the outcome.",
            ],
            "quality_scores": {
                "testability": "medium",
                "falsifiability": "high",
                "parsimony": "medium",
                "explanatory_power": "medium",
                "consistency": "medium",
                "novelty": "medium",
            },
            "strengths": [
                "Opens new intervention targets",
                "Resolves contradictory findings in the literature",
            ],
            "weaknesses": [
                "Requires precise measurement of mediators",
                "May be confounded by unobserved common causes",
            ],
        },
        {
            "id": "H3",
            "statement": (
                "The confounding / common-cause hypothesis: the association is "
                "spurious or substantially explained by an unmeasured or imperfectly "
                "measured confounder."
            ),
            "mechanism": (
                "A third variable influences both the putative exposure and the "
                "outcome, producing an association that disappears or reverses "
                "after adequate control."
            ),
            "predictions": [
                "The association weakens markedly after controlling for plausible confounders.",
                "Natural experiments or instrumental variables yield null or reversed estimates.",
                "Effect sizes vary with confounder distribution across subgroups.",
            ],
            "quality_scores": {
                "testability": "medium",
                "falsifiability": "high",
                "parsimony": "high",
                "explanatory_power": "low",
                "consistency": "low",
                "novelty": "low",
            },
            "strengths": [
                "Encourages rigorous causal designs",
                "Explains failures of replication",
            ],
            "weaknesses": [
                "Difficult to rule out all unmeasured confounding",
                "Can be invoked post hoc unless prespecified",
            ],
        },
        {
            "id": "H4",
            "statement": (
                "The boundary-condition / moderation hypothesis: the effect is "
                "real but conditional on context, population, or measurement modality."
            ),
            "mechanism": (
                "The causal relationship is moderated by factors such as baseline "
                "risk, biological sex, environmental context, or implementation "
                "fidelity, leading to heterogeneous effects."
            ),
            "predictions": [
                "Effect sizes differ across prespecified subgroups or settings.",
                "The effect disappears under conditions that remove the moderator.",
                "Meta-analytic heterogeneity is high and partly explained by the moderator.",
            ],
            "quality_scores": {
                "testability": "medium",
                "falsifiability": "medium",
                "parsimony": "low",
                "explanatory_power": "high",
                "consistency": "medium",
                "novelty": "medium",
            },
            "strengths": [
                "Explains variability across studies",
                "Supports precision interventions",
            ],
            "weaknesses": [
                "Requires larger samples and pre-registered subgroup plans",
                "Risk of data-driven subgroup discovery",
            ],
        },
        {
            "id": "H5",
            "statement": (
                "The null / trivial-effect hypothesis: the observed association is "
                "negligible or attributable to chance, bias, or publication filtering."
            ),
            "mechanism": (
                "There is no true causal effect at the population level; prior "
                "positive findings reflect selective reporting, small-study effects, "
                "or methodological artefacts."
            ),
            "predictions": [
                "A well-powered preregistered replication yields a precise null interval.",
                "Effect estimates shrink as bias indicators are addressed.",
                "Funnel-plot or selection models suggest publication bias.",
            ],
            "quality_scores": {
                "testability": "high",
                "falsifiability": "high",
                "parsimony": "high",
                "explanatory_power": "low",
                "consistency": "low",
                "novelty": "low",
            },
            "strengths": [
                "Protects against false positives",
                "Aligns with negative or null evidence",
            ],
            "weaknesses": [
                "Often underpowered to distinguish from a small true effect",
                "May be unwelcome to stakeholders",
            ],
        },
    ]

    return base[:num]


def build_payload(
    research_question: str,
    title: str,
    target_journal: str,
    context: str,
    num_hypotheses: int,
    evidence: List[Dict],
    evidence_note: str,
) -> Dict:
    """Build the JSON payload."""
    hypotheses = generate_hypotheses(research_question, context, num_hypotheses)
    recommendation = (
        "Prioritize the hypothesis that is most falsifiable and least dependent "
        "on unmeasured confounding. Use H2 and H4 to prespecify subgroup and "
        "mediation analyses, and retain H3/H5 as critical alternatives to falsify."
    )
    return {
        "title": title or "Competing Hypotheses Framework",
        "research_question": research_question,
        "target_journal": target_journal,
        "stage": "design",
        "generated_by": "scientific-research-design",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "version": "1.0",
        "status": "draft",
        "context_summary": context[:500] if context else "",
        "hypotheses": hypotheses,
        "evidence": evidence,
        "evidence_note": evidence_note,
        "recommendation": recommendation,
    }


def build_frontmatter(title: str, research_question: str, target_journal: str) -> str:
    """Build YAML frontmatter for the Markdown artifact."""
    return (
        "---\n"
        f'title: "{title or "Competing Hypotheses Framework"}"\n'
        f'research_question: "{research_question}"\n'
        f'target_journal: "{target_journal}"\n'
        "stage: design\n"
        "generated_by: scientific-research-design\n"
        f"date: {datetime.now().strftime('%Y-%m-%d')}\n"
        'version: "1.0"\n'
        "status: draft\n"
        "---\n\n"
    )


def to_markdown(payload: Dict) -> str:
    """Convert the payload to Markdown with frontmatter."""
    md = build_frontmatter(
        payload["title"], payload["research_question"], payload["target_journal"]
    )
    md += f"# {payload['title']}\n\n"
    md += f"**Research question:** {payload['research_question']}\n\n"
    if payload["context_summary"]:
        md += f"**Context summary:** {payload['context_summary']}\n\n"
    md += "## Competing Hypotheses\n\n"
    for hyp in payload["hypotheses"]:
        md += f"### {hyp['id']}: {hyp['statement']}\n\n"
        md += f"**Mechanism:** {hyp['mechanism']}\n\n"
        md += "**Testable predictions:**\n\n"
        for pred in hyp["predictions"]:
            md += f"- {pred}\n"
        md += "\n**Quality assessment:**\n\n"
        for criterion, score in hyp["quality_scores"].items():
            md += f"- {criterion.replace('_', ' ').title()}: {score}\n"
        md += "\n**Strengths:**\n\n"
        for s in hyp["strengths"]:
            md += f"- {s}\n"
        md += "\n**Weaknesses:**\n\n"
        for w in hyp["weaknesses"]:
            md += f"- {w}\n"
        md += "\n---\n\n"

    if payload["evidence"]:
        md += "## Evidence Anchors (OpenAlex)\n\n"
        for ev in payload["evidence"]:
            md += f"- *{ev.get('title', 'Untitled')}*"
            if ev.get("year"):
                md += f" ({ev['year']})"
            if ev.get("doi"):
                md += f" — [{ev['doi']}]({ev['doi']})"
            md += "\n"
        md += "\n"
    elif payload["evidence_note"]:
        md += f"## Evidence Note\n\n{payload['evidence_note']}\n\n"

    md += f"## Recommendation\n\n{payload['recommendation']}\n\n"
    md += (
        "---\n\n"
        "*This framework should be reviewed with domain literature and updated "
        "with citations before finalization.*\n"
    )
    return md


def main():
    parser = argparse.ArgumentParser(
        description="Generate and evaluate competing hypotheses for a research question.",
        epilog=(
            "Example: python competing_hypotheses.py "
            '--question "Does X improve Y in Z?" --output hypothesis_framework.md'
        ),
    )
    parser.add_argument(
        "--research-question",
        required=True,
        help="The core research question to evaluate",
    )
    parser.add_argument(
        "--title",
        default="",
        help="Title of the study / hypothesis framework",
    )
    parser.add_argument(
        "--target-journal",
        default="",
        help="Target journal or venue",
    )
    parser.add_argument(
        "--context-file",
        default="",
        help="Optional file with literature summary or background context",
    )
    parser.add_argument(
        "--num-hypotheses",
        type=int,
        default=4,
        help="Number of hypotheses to generate (3-5, default: 4)",
    )
    parser.add_argument(
        "--search-evidence",
        action="store_true",
        help="Search OpenAlex for evidence anchors (degrades gracefully if offline)",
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

    context = load_context(args.context_file)
    evidence, evidence_note = [], ""
    if args.search_evidence:
        evidence, evidence_note = fetch_openalex_evidence(args.research_question, count=5)

    payload = build_payload(
        research_question=args.research_question,
        title=args.title,
        target_journal=args.target_journal,
        context=context,
        num_hypotheses=args.num_hypotheses,
        evidence=evidence,
        evidence_note=evidence_note,
    )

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
