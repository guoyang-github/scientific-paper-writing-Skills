#!/usr/bin/env python3
"""
Adapt scientific text for a target audience.

Supports three audience levels:
  - expert: preserve technical precision and discipline terminology
  - interdisciplinary: explain specialized terms, bridge fields
  - public: everyday language, analogies, no jargon, focus on relevance

The default adapter uses deterministic heuristics. If an OpenAI-compatible
LLM API key is supplied via --llm-api-key (or OPENAI_API_KEY env var), the
script additionally sends a refinement request and merges the result. If the
LLM call fails, the heuristic output is still returned.
"""

import argparse
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import requests


AUDIENCE_PROFILES = {
    "expert": {
        "goal": "Preserve technical precision and disciplinary conventions.",
        "rules": [
            "Keep specialized terminology.",
            "Maintain methodological detail and statistical phrasing.",
            "Use concise, formal academic style.",
        ],
    },
    "interdisciplinary": {
        "goal": "Make the work accessible to researchers outside the home field.",
        "rules": [
            "Define field-specific acronyms on first use.",
            "Replace sub-field idioms with broadly understood equivalents.",
            "Keep structure but add one sentence of context per major concept.",
        ],
    },
    "public": {
        "goal": "Explain the research to a general, non-specialist audience.",
        "rules": [
            "Replace jargon with everyday language; spell out acronyms.",
            "Use concrete examples and analogies where helpful.",
            "Lead with why it matters, then what was found.",
            "Avoid statistical notation; translate into plain numbers.",
        ],
    },
}


COMMON_REPLACEMENTS = {
    "public": [
        (r"\bp\s*[<>=]\s*0?\.\d+\b", "a statistically meaningful result"),
        (r"\b95%\s+confidence interval\b", "range of likely true values"),
        (r"\bnull hypothesis\b", "idea that there is no effect"),
        (r"\beffect size\b", "size of the difference"),
        (r"\bcovariate\b", "related factor"),
        (r"\bmultivariate\b", "involving several factors at once"),
    ],
    "interdisciplinary": [
        (r"\bPCR\b", "polymerase chain reaction (PCR)"),
        (r"\bRNA-seq\b", "RNA sequencing (RNA-seq)"),
        (r"\bfMRI\b", "functional magnetic resonance imaging (fMRI)"),
        (r"\bCRISPR\b", "CRISPR gene-editing"),
        (r"\bLLM\b", "large language model (LLM)"),
    ],
}


def read_input(path: Optional[str]) -> str:
    """Read text from a file or stdin."""
    if not path:
        return sys.stdin.read()
    try:
        with open(Path(path), "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        print(f"Error: file not found: {path}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error reading {path}: {e}", file=sys.stderr)
        sys.exit(1)


def heuristic_adapt(text: str, audience: str) -> str:
    """Apply deterministic rules to adapt text for the audience."""
    lines = text.splitlines()
    adapted_lines: List[str] = []

    for line in lines:
        # Skip Markdown frontmatter markers
        if line.strip() == "---":
            adapted_lines.append(line)
            continue

        adapted = line

        # Public/interdisciplinary: soften headings
        if audience in ("public", "interdisciplinary"):
            adapted = re.sub(r"^#{1,2}\s+(Abstract|Methods|Results|Discussion)", r"# \1", adapted)

        # Apply replacements
        for pattern, replacement in COMMON_REPLACEMENTS.get(audience, []):
            adapted = re.sub(pattern, replacement, adapted, flags=re.IGNORECASE)

        # Public: break long sentences
        if audience == "public":
            adapted = _shorten_sentences(adapted, max_words=25)

        adapted_lines.append(adapted)

    return "\n".join(adapted_lines)


def _shorten_sentences(text: str, max_words: int = 25) -> str:
    """Insert line breaks after very long sentences for public readability."""
    sentences = re.split(r"(?<=[.!?])\s+", text)
    out: List[str] = []
    for sentence in sentences:
        words = sentence.split()
        if len(words) > max_words and "," in sentence:
            # Split at the first comma after halfway point
            mid = len(words) // 2
            comma_positions = [m.start() for m in re.finditer(r",", sentence)]
            split_point = None
            for pos in comma_positions:
                before = sentence[:pos].split()
                if len(before) >= mid:
                    split_point = pos
                    break
            if split_point is not None:
                out.append(sentence[: split_point + 1].strip())
                out.append(sentence[split_point + 1 :].strip())
            else:
                out.append(sentence)
        else:
            out.append(sentence)
    return " ".join(out)


def generate_change_log(original: str, adapted: str, audience: str) -> List[str]:
    """Summarize high-level changes made during adaptation."""
    log = [f"Target audience set to '{audience}'"]

    original_words = len(original.split())
    adapted_words = len(adapted.split())
    if adapted_words < original_words:
        log.append(f"Shortened text from {original_words} to {adapted_words} words")

    if audience in COMMON_REPLACEMENTS:
        replacements = COMMON_REPLACEMENTS[audience]
        applied = [r[1] for r in replacements if re.search(r[0], original, re.IGNORECASE)]
        if applied:
            log.append(f"Applied {len(applied)} terminology simplifications")

    if audience == "public":
        log.append("Translated statistical/methodological phrasing into plain language")

    return log


def refine_with_llm(text: str, audience: str, api_key: str, base_url: str, model: str) -> Optional[str]:
    """Best-effort LLM refinement. Returns None on failure."""
    prompt = (
        f"Rewrite the following scientific text for a {audience} audience.\n"
        f"Goal: {AUDIENCE_PROFILES[audience]['goal']}\n"
        f"Rules: {'; '.join(AUDIENCE_PROFILES[audience]['rules'])}\n\n"
        f"Text:\n{text}\n\n"
        f"Return only the rewritten text, in Markdown."
    )

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.4,
    }

    try:
        response = requests.post(
            f"{base_url.rstrip('/')}/chat/completions",
            headers=headers,
            json=payload,
            timeout=60,
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()
    except Exception as e:
        print(f"LLM refinement skipped: {e}", file=sys.stderr)
        return None


def render_markdown(result: Dict) -> str:
    """Render adaptation result as Markdown with YAML frontmatter."""
    frontmatter = {
        "title": f"Audience Adaptation: {result['audience']}",
        "research_question": result.get("source_title", ""),
        "target_journal": "",
        "stage": "communication",
        "agent_skills_used": ["scientific-communication"],
        "generated_by": "scientific-communication",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "version": "1.0",
        "status": "draft",
    }

    md = "---\n"
    md += json.dumps(frontmatter, indent=2, ensure_ascii=False)
    md += "\n---\n\n"

    md += f"# Audience Adaptation ({result['audience']})\n\n"
    md += f"**Goal**: {result['goal']}\n\n"
    md += "## Adaptation Rules\n\n"
    for rule in result["rules"]:
        md += f"- {rule}\n"
    md += "\n## Adapted Text\n\n"
    md += result["adapted_text"]
    md += "\n\n## Changes Made\n\n"
    for change in result["change_log"]:
        md += f"- {change}\n"
    md += "\n"

    if result.get("llm_refined"):
        md += "*This version was refined by an LLM. Remove this note if you edit manually.*\n"

    return md


def main():
    parser = argparse.ArgumentParser(
        description="Adapt scientific text for expert, interdisciplinary, or public audiences.",
        epilog="Example: python scripts/audience_adapter.py manuscript.md public -o adapted_public.md",
    )
    parser.add_argument("input", nargs="?", help="Input Markdown file (default: stdin)")
    parser.add_argument(
        "audience",
        choices=["expert", "interdisciplinary", "public"],
        help="Target audience level",
    )
    parser.add_argument("-o", "--output", help="Output Markdown file (default: stdout)")
    parser.add_argument(
        "--format",
        choices=["markdown", "json"],
        default="markdown",
        help="Output format (default: markdown)",
    )
    parser.add_argument(
        "--llm-api-key",
        default=os.getenv("OPENAI_API_KEY"),
        help="Optional OpenAI-compatible API key (or set OPENAI_API_KEY)",
    )
    parser.add_argument(
        "--llm-base-url",
        default=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        help="OpenAI-compatible base URL",
    )
    parser.add_argument(
        "--llm-model",
        default=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        help="Model name for LLM refinement",
    )
    args = parser.parse_args()

    original_text = read_input(args.input)
    profile = AUDIENCE_PROFILES[args.audience]

    adapted_text = heuristic_adapt(original_text, args.audience)
    llm_refined = False

    if args.llm_api_key:
        refined = refine_with_llm(
            adapted_text,
            args.audience,
            args.llm_api_key,
            args.llm_base_url,
            args.llm_model,
        )
        if refined:
            adapted_text = refined
            llm_refined = True

    change_log = generate_change_log(original_text, adapted_text, args.audience)

    # Extract a source title if available
    source_title = ""
    title_match = re.search(r"^#\s+(.+)$", original_text, re.MULTILINE)
    if title_match:
        source_title = title_match.group(1).strip()

    result = {
        "audience": args.audience,
        "goal": profile["goal"],
        "rules": profile["rules"],
        "source_title": source_title,
        "adapted_text": adapted_text,
        "change_log": change_log,
        "llm_refined": llm_refined,
    }

    if args.format == "json":
        output = json.dumps(result, indent=2, ensure_ascii=False)
    else:
        output = render_markdown(result)

    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(output)
            print(f"Wrote adapted text to {args.output}", file=sys.stderr)
        except Exception as e:
            print(f"Error writing output: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(output)


if __name__ == "__main__":
    main()
