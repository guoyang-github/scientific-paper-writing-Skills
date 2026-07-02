#!/usr/bin/env python3
"""
Structured Peer Review Generator
Score a manuscript by venue-specific dimensions and produce Major/Minor comments.
Supports free venue metadata lookup via OpenAlex and Semantic Scholar.
"""

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import requests


# Venue-specific review dimensions with weights
VENUE_TEMPLATES = {
    "default": {
        "dimensions": [
            {"id": "significance", "name": "Significance & Novelty", "weight": 1.0},
            {"id": "rigor", "name": "Methodological Rigor", "weight": 1.0},
            {"id": "statistics", "name": "Statistics & Data Analysis", "weight": 1.0},
            {"id": "reproducibility", "name": "Reproducibility & Transparency", "weight": 0.8},
            {"id": "reporting", "name": "Reporting & Ethics Compliance", "weight": 0.8},
            {"id": "clarity", "name": "Writing Clarity & Organization", "weight": 0.6},
        ],
        "thresholds": {"major_revision": 2.5, "minor_revision": 3.5, "accept": 4.2},
    },
    "nature_family": {
        "dimensions": [
            {"id": "significance", "name": "Conceptual Advance", "weight": 1.2},
            {"id": "rigor", "name": "Methodological Rigor", "weight": 1.0},
            {"id": "statistics", "name": "Statistics & Data Analysis", "weight": 1.0},
            {"id": "reproducibility", "name": "Reproducibility & Data Availability", "weight": 0.8},
            {"id": "reporting", "name": "Ethics & Reporting Standards", "weight": 0.8},
            {"id": "clarity", "name": "Clarity & Accessibility", "weight": 0.6},
        ],
        "thresholds": {"major_revision": 3.0, "minor_revision": 4.0, "accept": 4.5},
    },
    "plos_one": {
        "dimensions": [
            {"id": "rigor", "name": "Methodological Soundness", "weight": 1.2},
            {"id": "statistics", "name": "Statistics & Data Analysis", "weight": 1.0},
            {"id": "reporting", "name": "Reporting & Ethics Compliance", "weight": 1.0},
            {"id": "reproducibility", "name": "Reproducibility & Transparency", "weight": 0.8},
            {"id": "clarity", "name": "Writing Clarity", "weight": 0.6},
            {"id": "significance", "name": "Appropriate Scope", "weight": 0.4},
        ],
        "thresholds": {"major_revision": 2.5, "minor_revision": 3.5, "accept": 4.0},
    },
    "biorxiv": {
        "dimensions": [
            {"id": "rigor", "name": "Methodological Rigor", "weight": 1.0},
            {"id": "significance", "name": "Novelty & Impact", "weight": 1.0},
            {"id": "statistics", "name": "Statistics & Data Analysis", "weight": 1.0},
            {"id": "reproducibility", "name": "Open Science & Reproducibility", "weight": 0.8},
            {"id": "reporting", "name": "Ethics & Reporting Standards", "weight": 0.8},
            {"id": "clarity", "name": "Clarity & Organization", "weight": 0.6},
        ],
        "thresholds": {"major_revision": 2.5, "minor_revision": 3.5, "accept": 4.2},
    },
    "grant_review": {
        "dimensions": [
            {"id": "significance", "name": "Significance & Innovation", "weight": 1.2},
            {"id": "rigor", "name": "Approach & Feasibility", "weight": 1.2},
            {"id": "statistics", "name": "Analysis Plan & Power", "weight": 1.0},
            {"id": "investigator", "name": "Investigator & Environment", "weight": 0.8},
            {"id": "reproducibility", "name": "Reproducibility & Data Sharing", "weight": 0.6},
            {"id": "clarity", "name": "Clarity & Organization", "weight": 0.6},
        ],
        "thresholds": {"major_revision": 2.5, "minor_revision": 3.5, "accept": 4.2},
    },
}


def resolve_venue_from_doi(doi: str) -> Optional[Dict]:
    """
    Look up venue metadata for a DOI using OpenAlex.

    Args:
        doi: Digital Object Identifier.

    Returns:
        Venue metadata dict or None if the lookup fails.
    """
    try:
        url = f"https://api.openalex.org/works/doi:{doi}"
        resp = requests.get(url, timeout=15, headers={"User-Agent": "ScientificPeerReview/1.0"})
        if resp.status_code != 200:
            return None
        data = resp.json()
        host = data.get("host_venue") or data.get("primary_location", {}).get("source") or {}
        venue_name = host.get("display_name") or host.get("name")
        venue_type = host.get("type") or "journal"
        return {
            "venue_name": venue_name,
            "venue_type": venue_type,
            "source": "OpenAlex",
        }
    except Exception as exc:
        print(f"[venue lookup] OpenAlex error: {exc}", file=sys.stderr)
        return None


def resolve_venue_from_title(title: str) -> Optional[Dict]:
    """
    Try to find venue metadata from paper title via OpenAlex.

    Args:
        title: Paper title.

    Returns:
        Venue metadata dict or None.
    """
    try:
        url = "https://api.openalex.org/works"
        params = {"search": title, "per-page": 1}
        resp = requests.get(
            url,
            params=params,
            timeout=15,
            headers={"User-Agent": "ScientificPeerReview/1.0"},
        )
        if resp.status_code != 200:
            return None
        results = resp.json().get("results", [])
        if not results:
            return None
        data = results[0]
        host = data.get("host_venue") or data.get("primary_location", {}).get("source") or {}
        return {
            "venue_name": host.get("display_name") or host.get("name"),
            "venue_type": host.get("type") or "journal",
            "source": "OpenAlex",
        }
    except Exception as exc:
        print(f"[venue lookup] OpenAlex title search error: {exc}", file=sys.stderr)
        return None


def lookup_venue(doi: Optional[str], title: Optional[str]) -> Optional[Dict]:
    """Look up venue metadata from DOI or title."""
    if doi:
        result = resolve_venue_from_doi(doi)
        if result:
            return result
    if title:
        result = resolve_venue_from_title(title)
        if result:
            return result
    return None


def pick_venue_template(venue_name: Optional[str], venue_type: Optional[str]) -> str:
    """Pick the closest venue template based on name/type."""
    name = (venue_name or "").lower()
    vtype = (venue_type or "").lower()

    if vtype == "grant" or "grant" in name or "r01" in name or "nsf" in name:
        return "grant_review"

    if any(j in name for j in ("nature", "science", "cell", "pnas", "lancet")):
        return "nature_family"

    if "plos one" in name or "plos" in name:
        return "plos_one"

    if "biorxiv" in name or "medrxiv" in name or "arxiv" in name or "preprint" in name:
        return "biorxiv"

    return "default"


def load_parsed_manuscript(path: str) -> Dict:
    """Load manuscript from parsed JSON or parse a raw file."""
    from pdf_review import load_manuscript_text, segment_imrad

    suffix = Path(path).suffix.lower()
    if suffix == ".json":
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError) as exc:
            print(f"Error loading parsed manuscript: {exc}", file=sys.stderr)
            sys.exit(1)

    try:
        text = load_manuscript_text(path)
    except Exception as exc:
        print(f"Error reading manuscript file: {exc}", file=sys.stderr)
        sys.exit(1)

    sections = segment_imrad(text)
    return {
        "source_file": path,
        "word_count": len(text.split()),
        "research_type": "unknown",
        "sections": sections,
    }


def heuristic_score(sections: Dict[str, str], dimension_id: str) -> Tuple[float, List[str]]:
    """
    Generate a heuristic 1-5 score and evidence strings for a dimension.

    Args:
        sections: IMRAD sections.
        dimension_id: Dimension identifier.

    Returns:
        Tuple of (score, evidence_list).
    """
    full_text = "\n".join(sections.values()).lower()
    abstract = sections.get("abstract", "").lower()
    methods = sections.get("methods", "").lower()
    results = sections.get("results", "").lower()
    discussion = sections.get("discussion", "").lower()
    references = sections.get("references", "").lower()

    score = 3.0
    evidence = []

    if dimension_id == "significance":
        if any(k in abstract for k in ("novel", "first", "unprecedented", "breakthrough")):
            score += 0.5
        if "limitations" in discussion:
            score += 0.3
        if len(references.split()) < 50:
            evidence.append("Reference list appears sparse; broaden literature context.")
            score -= 0.5
        if score >= 4.0:
            evidence.append("Abstract clearly states novelty and significance.")

    elif dimension_id == "rigor":
        required_method_terms = ["sample size", "inclusion", "exclusion", "random", "control", "blind"]
        found = [t for t in required_method_terms if t in methods]
        score += 0.2 * len(found)
        if "sample size" not in methods and "power" not in methods:
            evidence.append("No sample-size justification found in Methods.")
            score -= 0.6
        if "limitations" not in discussion:
            evidence.append("Discussion does not explicitly acknowledge limitations.")
            score -= 0.4
        if score >= 4.0:
            evidence.append("Methods describe controls and inclusion/exclusion criteria.")

    elif dimension_id == "statistics":
        stat_terms = ["p-value", "confidence interval", "effect size", "regression", "anova"]
        found = [t for t in stat_terms if t in results or t in methods]
        score += 0.2 * len(found)
        if "correction" not in methods + results and "multiple" in methods + results:
            evidence.append("Multiple comparisons mentioned but correction strategy is unclear.")
            score -= 0.6
        if "p <" in results and "effect size" not in results + methods:
            evidence.append("Report p-values alongside effect sizes and confidence intervals.")
            score -= 0.4
        if score >= 4.0:
            evidence.append("Statistical methods appear appropriate and well reported.")

    elif dimension_id == "reproducibility":
        repro_terms = ["code", "github", "zenodo", "data availability", "protocol", " deposited ", "repository"]
        found = [t for t in repro_terms if t in full_text]
        score += 0.3 * len(found)
        if "data availability" not in full_text and "code availability" not in full_text:
            evidence.append("Add a Data/Code Availability statement.")
            score -= 0.8
        if score >= 4.0:
            evidence.append("Data and/or code availability is documented.")

    elif dimension_id == "reporting":
        guideline_terms = ["consort", "strobe", "prisma", "arrive", "miame", "minseqe", "irb", "iacuc", "ethics"]
        found = [t for t in guideline_terms if t in full_text]
        score += 0.3 * len(found)
        if "ethics" not in full_text and "irb" not in full_text and "iacuc" not in full_text:
            evidence.append("Confirm ethics approval/consent is documented.")
            score -= 0.4
        if score >= 4.0:
            evidence.append("Reporting guidelines and ethics statements are present.")

    elif dimension_id == "clarity":
        # Heuristic based on section presence and length balance
        has_all_imrad = all(s in sections for s in ["introduction", "methods", "results", "discussion"])
        if has_all_imrad:
            score += 0.5
        else:
            evidence.append("Manuscript is missing standard IMRAD sections.")
            score -= 0.5
        if sections.get("title", "") and len(sections.get("title", "")) > 10:
            score += 0.2
        if score >= 4.0:
            evidence.append("Organization follows a clear IMRAD structure.")

    elif dimension_id == "investigator":
        # For grant reviews; credentials are not available in the manuscript text,
        # so mark this dimension as requiring manual evaluation.
        score = 3.0
        evidence.append("Investigator credentials require manual evaluation.")

    score = max(1.0, min(5.0, score))
    return round(score, 1), evidence


def generate_comments(scores: Dict[str, Dict], sections: Dict[str, str]) -> Tuple[List[Dict], List[Dict]]:
    """
    Generate Major and Minor comments from dimension scores and evidence.

    Args:
        scores: Mapping dimension_id -> {score, evidence, ...}
        sections: IMRAD sections.

    Returns:
        Tuple of (major_comments, minor_comments).
    """
    major = []
    minor = []

    for dim_id, info in scores.items():
        dim_score = info["score"]
        evidence = info.get("evidence", [])

        if dim_score < 2.5:
            for ev in evidence:
                major.append({
                    "dimension": info["name"],
                    "location": infer_location(sections, dim_id),
                    "issue": ev,
                    "suggestion": infer_suggestion(dim_id),
                    "severity": "major",
                })
        elif dim_score < 3.5:
            for ev in evidence:
                minor.append({
                    "dimension": info["name"],
                    "location": infer_location(sections, dim_id),
                    "issue": ev,
                    "suggestion": infer_suggestion(dim_id),
                    "severity": "minor",
                })
        else:
            # Even well-scored dimensions can produce minor polish comments
            for ev in evidence:
                if "add" in ev.lower() or "report" in ev.lower() or "confirm" in ev.lower():
                    minor.append({
                        "dimension": info["name"],
                        "location": infer_location(sections, dim_id),
                        "issue": ev,
                        "suggestion": infer_suggestion(dim_id),
                        "severity": "minor",
                    })

    # Deduplicate by issue text
    seen = set()
    major = [c for c in major if not (c["issue"] in seen or seen.add(c["issue"]))]
    seen = set()
    minor = [c for c in minor if not (c["issue"] in seen or seen.add(c["issue"]))]

    # Add generic major if none generated but overall score is low
    if not major:
        overall = sum(info["score"] for info in scores.values()) / len(scores) if scores else 3.0
        if overall < 2.5:
            major.append({
                "dimension": "Overall",
                "location": "Manuscript",
                "issue": "Multiple sections require substantial revision before publication.",
                "suggestion": "Address all dimension-specific concerns and resubmit.",
                "severity": "major",
            })

    return major, minor


def infer_location(sections: Dict[str, str], dimension_id: str) -> str:
    """Infer the most relevant section for a dimension."""
    mapping = {
        "significance": "Introduction/Abstract",
        "rigor": "Methods",
        "statistics": "Methods/Results",
        "reproducibility": "Methods/Data Availability",
        "reporting": "Methods/Ethics",
        "clarity": "All sections",
        "investigator": "Personnel/Budget",
    }
    return mapping.get(dimension_id, "TBD")


def infer_suggestion(dimension_id: str) -> str:
    """Provide a generic actionable suggestion for a dimension."""
    suggestions = {
        "significance": "Clarify novelty, advance, and relevance to the field.",
        "rigor": "Strengthen controls, replication, and methodological detail.",
        "statistics": "Report effect sizes, CIs, and justify multiple-testing correction.",
        "reproducibility": "Deposit data/code and add an availability statement with links.",
        "reporting": "Align methods and results with the appropriate reporting guideline.",
        "clarity": "Improve organization, reduce jargon, and add signposting.",
        "investigator": "Justify team expertise and resources for the proposed work.",
    }
    return suggestions.get(dimension_id, "Revise as indicated.")


def compute_recommendation(overall: float, thresholds: Dict[str, float]) -> Dict:
    """Map overall score to a recommendation."""
    if overall >= thresholds["accept"]:
        return {"label": "Accept", "detail": "Suitable for publication with only copy-editing."}
    elif overall >= thresholds["minor_revision"]:
        return {"label": "Minor Revision", "detail": "Publishable after addressing minor concerns."}
    elif overall >= thresholds["major_revision"]:
        return {"label": "Major Revision", "detail": "Requires substantial revision and re-review."}
    else:
        return {"label": "Reject", "detail": "Fundamental flaws preclude publication in current form."}


def build_structured_review(
    manuscript: Dict,
    venue_name: Optional[str],
    venue_type: Optional[str],
    research_type: Optional[str],
) -> Dict:
    """Build the full structured review object."""
    sections = manuscript.get("sections", {})
    if not research_type:
        research_type = manuscript.get("research_type", "original_research")

    template_key = pick_venue_template(venue_name, venue_type)
    template = VENUE_TEMPLATES[template_key]

    scores = {}
    weighted_sum = 0.0
    weight_sum = 0.0

    for dim in template["dimensions"]:
        score, evidence = heuristic_score(sections, dim["id"])
        scores[dim["id"]] = {
            "name": dim["name"],
            "score": score,
            "weight": dim["weight"],
            "evidence": evidence,
        }
        weighted_sum += score * dim["weight"]
        weight_sum += dim["weight"]

    overall_score = round(weighted_sum / weight_sum, 2) if weight_sum else 0.0
    major, minor = generate_comments(scores, sections)
    recommendation = compute_recommendation(overall_score, template["thresholds"])

    return {
        "generated_at": datetime.now().isoformat(),
        "manuscript": {
            "source_file": manuscript.get("source_file"),
            "word_count": manuscript.get("word_count"),
            "research_type": research_type,
        },
        "venue": {
            "venue_name": venue_name,
            "venue_type": venue_type,
            "template": template_key,
        },
        "overall_score": overall_score,
        "recommendation": recommendation,
        "dimensions": scores,
        "major_comments": major,
        "minor_comments": minor,
    }


def main():
    """Command-line interface."""
    parser = argparse.ArgumentParser(
        description="Generate a structured peer review from a parsed manuscript JSON or raw file.",
        epilog="Example: python structured_review.py parsed.json --venue 'Nature' --output review.json",
    )
    parser.add_argument(
        "input",
        help="Parsed manuscript JSON or manuscript file (PDF/Markdown)",
    )
    parser.add_argument(
        "--venue",
        help="Target venue or journal name (e.g., 'Nature', 'PLOS ONE')",
    )
    parser.add_argument(
        "--venue-type",
        choices=["journal", "conference", "preprint", "grant"],
        help="Type of venue",
    )
    parser.add_argument(
        "--doi",
        help="DOI of the manuscript for automatic venue lookup (optional)",
    )
    parser.add_argument(
        "--research-type",
        help="Override detected research type (e.g., clinical_trial, systematic_review)",
    )
    parser.add_argument(
        "--output",
        "-o",
        help="Output JSON file (default: stdout)",
    )
    args = parser.parse_args()

    manuscript = load_parsed_manuscript(args.input)
    title = manuscript.get("sections", {}).get("title")

    # Venue lookup via free APIs if DOI/title provided and venue not specified
    venue_name = args.venue
    venue_type = args.venue_type
    if not venue_name and (args.doi or title):
        lookup = lookup_venue(args.doi, title)
        if lookup:
            venue_name = lookup.get("venue_name")
            venue_type = lookup.get("venue_type")
            print(f"Venue resolved via {lookup['source']}: {venue_name}", file=sys.stderr)

    review = build_structured_review(
        manuscript,
        venue_name=venue_name,
        venue_type=venue_type,
        research_type=args.research_type,
    )

    output = json.dumps(review, indent=2, ensure_ascii=False)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output)
        print(f"Structured review saved to: {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()
