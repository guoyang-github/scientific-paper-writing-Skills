#!/usr/bin/env python3
"""Generate a data management plan (DMP) for NSF/NSFC/journal requirements."""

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


def funder_guidance(funder: str) -> Dict:
    """Return funder-specific guidance text."""
    if funder == "nsf":
        return {
            "name": "U.S. National Science Foundation (NSF)",
            "requirements": [
                "Types of data, samples, and materials produced",
                "Standards for data and metadata format/content",
                "Policies for access, sharing, and re-use",
                "Plans for archiving and preservation",
                "Budget for data management (if applicable)",
            ],
            "sharing_default": (
                "Data and metadata should be made openly available in a "
                "community-recognized repository no later than publication or "
                "award expiration, unless restricted by ethics or proprietary "
                "agreements."
            ),
        }
    if funder == "nsfc":
        return {
            "name": "National Natural Science Foundation of China (NSFC)",
            "requirements": [
                "Data sources, scale, and types",
                "Data quality control and standards",
                "Sharing scope, methods, and timing",
                "Security, confidentiality, and ethics review",
                "Long-term preservation and backup strategy",
            ],
            "sharing_default": (
                "Research data produced with NSFC support should be shared via "
                "discipline-specific repositories or institutional data centers "
                "after publication, in compliance with national data-security "
                "regulations and confidentiality requirements."
            ),
        }
    if funder == "journal":
        return {
            "name": "Journal / Publisher Data Policy",
            "requirements": [
                "Availability statement describing where data are deposited",
                "FAIR data standards and persistent identifiers",
                "Access conditions and ethical restrictions",
                "Code/software availability",
                "Data citation instructions",
            ],
            "sharing_default": (
                "Deposited data and analysis code should receive stable identifiers "
                "(DOI) and be accessible through the journal’s recommended or a "
                "community-recognized repository."
            ),
        }
    return {
        "name": "Generic Data Management Plan",
        "requirements": [
            "Data description and formats",
            "Metadata standards and documentation",
            "Storage, backup, and security",
            "Sharing, access, and licensing",
            "Preservation and retention",
        ],
        "sharing_default": (
            "Data will be shared as openly as possible and as closed as necessary, "
            "with documentation sufficient to enable reuse."
        ),
    }


def build_frontmatter(
    title: str, research_question: str, target_journal: str
) -> str:
    """Build YAML frontmatter for the Markdown artifact."""
    return (
        "---\n"
        f'title: "{title or "Data Management Plan"}"\n'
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
    """Build the DMP payload."""
    guidance = funder_guidance(args.funder)
    return {
        "title": args.title or "Data Management Plan",
        "research_question": args.research_question,
        "target_journal": args.target_journal,
        "stage": "design",
        "generated_by": "scientific-research-design",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "version": "1.0",
        "status": "draft",
        "funder": args.funder,
        "funder_name": guidance["name"],
        "data_types": parse_list(args.data_types),
        "data_formats": parse_list(args.data_formats),
        "metadata_standards": parse_list(args.metadata_standards),
        "repository": args.repository,
        "access_policy": args.access_policy or guidance["sharing_default"],
        "license": args.license,
        "storage_backup": args.storage_backup,
        "security": args.security,
        "ethical_restrictions": args.ethical_restrictions,
        "roles": args.roles,
        "budget": args.budget,
        "timeline": args.timeline,
        "guidance": guidance,
    }


def to_markdown(payload: Dict) -> str:
    """Convert the DMP payload to Markdown."""
    md = build_frontmatter(
        payload["title"], payload["research_question"], payload["target_journal"]
    )
    md += f"# {payload['title']}\n\n"
    md += f"**Funder / policy:** {payload['funder_name']}\n\n"
    md += f"**Research question:** {payload['research_question']}\n\n"

    md += "## Funder Requirements\n\n"
    for req in payload["guidance"]["requirements"]:
        md += f"- {req}\n"
    md += "\n"

    md += "## 1. Data Description\n\n"
    md += f"- **Data types:** {', '.join(payload['data_types']) or '(not provided)'}\n"
    md += f"- **File formats:** {', '.join(payload['data_formats']) or '(not provided)'}\n"
    md += (
        "- **Estimated volume:** (add expected number of files, participants, "
        "or storage size)\n\n"
    )

    md += "## 2. Metadata and Documentation\n\n"
    md += (
        f"- **Metadata standards:** {', '.join(payload['metadata_standards']) or '(not provided)'}\n"
    )
    md += (
        "- **Documentation:** codebooks, data dictionaries, README files, and "
        "analysis scripts will be provided alongside datasets.\n\n"
    )

    md += "## 3. Storage, Backup, and Security\n\n"
    md += f"- **Storage / backup:** {payload['storage_backup'] or '(not provided)'}\n"
    md += f"- **Security:** {payload['security'] or '(not provided)'}\n\n"

    md += "## 4. Access, Sharing, and Licensing\n\n"
    md += f"- **Repository:** {payload['repository'] or '(not provided)'}\n"
    md += f"- **Access policy:** {payload['access_policy']}\n"
    md += f"- **License:** {payload['license'] or '(not specified)'}\n\n"

    md += "## 5. Ethics, Privacy, and Restrictions\n\n"
    md += (
        f"- **Ethical / legal restrictions:** "
        f"{payload['ethical_restrictions'] or '(none)'}\n\n"
    )

    md += "## 6. Roles and Responsibilities\n\n"
    md += f"{payload['roles'] or '(not provided)'}\n\n"

    md += "## 7. Budget and Resources\n\n"
    md += f"{payload['budget'] or '(not provided)'}\n\n"

    md += "## 8. Timeline\n\n"
    md += f"{payload['timeline'] or '(not provided)'}\n\n"

    md += (
        "---\n\n"
        "*Review this DMP against the latest funder and journal instructions "
        "before submission, and assign version numbers to each revision.*\n"
    )
    return md


def main():
    parser = argparse.ArgumentParser(
        description="Generate a data management plan (DMP).",
        epilog=(
            "Example: python dmp.py --funder nsf "
            '--research-question "Q" --data-types "survey,imaging" '
            '--repository "Zenodo" --output data_management_plan.md'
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
        "--funder",
        choices=["nsf", "nsfc", "journal", "generic"],
        default="generic",
        help="Funder/policy template (default: generic)",
    )
    parser.add_argument(
        "--data-types",
        default="",
        help="Comma-separated data types",
    )
    parser.add_argument(
        "--data-formats",
        default="",
        help="Comma-separated file formats",
    )
    parser.add_argument(
        "--metadata-standards",
        default="",
        help="Comma-separated metadata standards",
    )
    parser.add_argument(
        "--repository",
        default="",
        help="Target repository",
    )
    parser.add_argument(
        "--access-policy",
        default="",
        help="Access and sharing policy",
    )
    parser.add_argument(
        "--license",
        default="",
        help="Data license",
    )
    parser.add_argument(
        "--storage-backup",
        default="",
        help="Storage and backup strategy",
    )
    parser.add_argument(
        "--security",
        default="",
        help="Security and confidentiality measures",
    )
    parser.add_argument(
        "--ethical-restrictions",
        default="",
        help="Ethical or legal restrictions",
    )
    parser.add_argument(
        "--roles",
        default="",
        help="Data-management roles and responsibilities",
    )
    parser.add_argument(
        "--budget",
        default="",
        help="Budget for data management",
    )
    parser.add_argument(
        "--timeline",
        default="",
        help="DMP timeline",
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
