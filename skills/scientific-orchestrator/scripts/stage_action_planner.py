#!/usr/bin/env python3
"""
Stage Action Planner

Given the current project state, recommend a concrete sequence of script commands
for the Agent to execute within the current stage. Actions whose expected output
artifacts already exist are marked as optional/skipped.

This turns the orchestrator from "you are in stage X" into "here is the exact
script pipeline to run for stage X".
"""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional

# Allow importing state_manager from the same directory
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from state_manager import load_state, VALID_STAGES  # noqa: E402

DEFAULT_TEMPLATES = SCRIPT_DIR.parent / "references" / "stage_action_templates.json"


def load_templates(path: Path) -> Dict:
    """Load stage action templates from JSON."""
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def list_existing_artifacts(base_dir: Path) -> set:
    """Return a set of existing relative file paths in the project directory."""
    existing = set()
    for p in base_dir.rglob("*"):
        if p.is_file():
            # Skip Python cache and hidden orchestrator state files
            if "__pycache__" in str(p) or p.name.startswith(".scientific-project"):
                continue
            existing.add(str(p.relative_to(base_dir)))
    return existing


def _funder_code(funding_agency: str) -> str:
    """Map common funding agency names to dmp.py funder codes."""
    if not funding_agency:
        return "generic"
    text = funding_agency.lower()
    if "nsfc" in text or "national natural science" in text:
        return "nsfc"
    if "nsf" in text and "china" not in text:
        return "nsf"
    if "journal" in text or "publisher" in text:
        return "journal"
    return "generic"


def get_state_context(state: Dict) -> Dict:
    """Extract useful context from project state metadata."""
    meta = state.get("metadata", {})
    funding_agency = meta.get("funding_agency", "")
    return {
        "topic": meta.get("title", ""),
        "research_question": meta.get("research_question", ""),
        "target_journal": meta.get("target_journal", ""),
        "target_conference": meta.get("target_conference", ""),
        "deadline": meta.get("deadline", ""),
        "field": meta.get("research_field", ""),
        "funding_agency": funding_agency,
        "funder": funding_agency,
        "funder_code": _funder_code(funding_agency),
        "study_type": meta.get("study_type", ""),
        "exposure": meta.get("exposure", ""),
        "outcome": meta.get("outcome", ""),
        "primary_outcome": meta.get("primary_outcome", ""),
        "planned_n": meta.get("planned_n", ""),
    }


def fill_command(command: str, context: Dict) -> str:
    """Replace placeholders with context values, falling back to empty string."""
    for key, value in context.items():
        placeholder = "{" + key + "}"
        command = command.replace(placeholder, str(value) if value is not None else "")
    # Remove any remaining unknown placeholders to keep command runnable
    import re
    command = re.sub(r"\{[a-zA-Z0-9_]+\}", "", command)
    return command


def plan_stage(
    stage: str,
    templates: Dict,
    existing_artifacts: set,
    context: Dict,
    skip_existing: bool = True,
) -> Dict:
    """Build an action plan for a single stage."""
    if stage not in templates.get("templates", {}):
        return {"error": f"No action template for stage '{stage}'"}

    tmpl = templates["templates"][stage]
    plan = {
        "stage": stage,
        "goal": tmpl.get("goal", ""),
        "actions": [],
        "external_actions": [],
        "skipped": [],
    }

    for action in tmpl.get("actions", []):
        produces = action.get("produces", [])
        already_exists = all(p in existing_artifacts for p in produces)

        if skip_existing and already_exists and produces:
            plan["skipped"].append(
                {
                    "id": action["id"],
                    "description": action["description"],
                    "reason": "output artifact(s) already exist",
                    "produces": produces,
                }
            )
            continue

        command = fill_command(action.get("command", ""), context)
        missing_requirements = [
            r for r in action.get("requires", [])
            if not context.get(r)
        ]

        plan["actions"].append(
            {
                "id": action["id"],
                "description": action["description"],
                "command": command,
                "produces": produces,
                "missing_requirements": missing_requirements,
                "already_exists": already_exists,
            }
        )

    for ext_action in tmpl.get("external_actions", []):
        manifest = ext_action.get("expected_manifest", "")
        found = manifest in existing_artifacts
        plan["external_actions"].append(
            {
                "id": ext_action["id"],
                "description": ext_action["description"],
                "external_skill": ext_action.get("external_skill", ""),
                "expected_manifest": manifest,
                "manifest_found": found,
            }
        )

    return plan


def to_markdown(plan: Dict) -> str:
    """Render plan as Markdown for the Agent."""
    stage_label = plan.get("stage", "unknown")
    lines = [
        f"# Stage Action Plan: {stage_label}",
        "",
        f"**阶段目标**：{plan.get('goal', '')}",
        "",
    ]

    if "error" in plan:
        lines.append(f"**错误**：{plan['error']}")
        return "\n".join(lines)

    if plan["actions"]:
        lines.extend(["## 推荐执行的动作", ""])
        for i, action in enumerate(plan["actions"], 1):
            lines.append(f"### {i}. {action['description']}")
            lines.append(f"- **动作 ID**：`{action['id']}`")
            if action.get("missing_requirements"):
                lines.append(
                    f"- **缺失上下文**：{', '.join(action['missing_requirements'])}（建议先通过对话或 `--update-metadata` 补充）"
                )
            if action.get("already_exists"):
                lines.append("- **状态**：产物已存在，但模板允许重跑")
            lines.append("- **命令**：")
            lines.append("```bash")
            lines.append(action["command"])
            lines.append("```")
            lines.append("")
    else:
        lines.extend(["## 推荐执行的动作", "", "当前阶段没有需要新执行的动作。", ""])

    if plan["external_actions"]:
        lines.extend(["## 外部技能交接", ""])
        for ext in plan["external_actions"]:
            status = "✅ 已检测到产物清单" if ext["manifest_found"] else "⏳ 尚未完成"
            lines.append(f"- **{ext['description']}**")
            lines.append(f"  - 外部技能：`{ext['external_skill']}`")
            lines.append(f"  - 期望清单：`{ext['expected_manifest']}`")
            lines.append(f"  - 状态：{status}")
            lines.append("")

    if plan["skipped"]:
        lines.extend(["## 已跳过（产物已存在）", ""])
        for item in plan["skipped"]:
            lines.append(f"- `{item['id']}` — {item['description']}")
        lines.append("")

    lines.append("---")
    lines.append("*本计划由 `stage_action_planner.py` 根据当前项目状态生成。*")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Recommend concrete script commands for the current project stage."
    )
    parser.add_argument(
        "--dir",
        default=".",
        help="Project directory (default: current directory)",
    )
    parser.add_argument(
        "--stage",
        help="Stage to plan for (default: current stage from state file)",
    )
    parser.add_argument(
        "--templates",
        default=str(DEFAULT_TEMPLATES),
        help="Path to stage_action_templates.json",
    )
    parser.add_argument(
        "--include-existing",
        action="store_true",
        help="Include actions even if their output artifacts already exist",
    )
    parser.add_argument(
        "--format",
        choices=["markdown", "json"],
        default="markdown",
        help="Output format",
    )
    parser.add_argument(
        "-o", "--output",
        help="Output file (default: stdout)",
    )
    args = parser.parse_args()

    base_dir = Path(args.dir).resolve()

    # Load state
    try:
        state = load_state(base_dir)
    except FileNotFoundError:
        print(f"No project state found in {base_dir}. Run state_manager.py init first.", file=sys.stderr)
        sys.exit(1)

    stage = args.stage or state.get("current_stage", "")
    if not stage or stage == "unknown":
        print("Current stage is unknown. Use --stage to specify one.", file=sys.stderr)
        sys.exit(1)

    templates = load_templates(Path(args.templates))
    existing = list_existing_artifacts(base_dir)
    context = get_state_context(state)

    plan = plan_stage(
        stage=stage,
        templates=templates,
        existing_artifacts=existing,
        context=context,
        skip_existing=not args.include_existing,
    )

    if args.format == "json":
        output = json.dumps(plan, indent=2, ensure_ascii=False)
    else:
        output = to_markdown(plan)

    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(output)
            print(f"Action plan saved to: {args.output}", file=sys.stderr)
        except Exception as exc:
            print(f"Error writing output: {exc}", file=sys.stderr)
            sys.exit(1)
    else:
        print(output)


if __name__ == "__main__":
    main()
