<!-- Reference Metadata Type: State Model Specification Last Verified: 2026-07-02 Version: 1.1.0 Note: Detailed project state schema and stage definitions for the scientific orchestrator -->

# State Model Specification

## Project State File

**Filename:** `.scientific-project.json`
**Location:** Working directory of the project (same directory where research files are stored)
**Format:** JSON
**Created by:** `scripts/state_manager.py --init`
**Updated by:** `scripts/state_manager.py --complete-stage <stage>` or `--add-artifact <path>`

## Schema Definition

```json
{
  "$schema": "scientific-orchestrator/v1",
  "project_id": "string (uuid)",
  "created_at": "string (ISO 8601)",
  "updated_at": "string (ISO 8601)",
  "version": "string (semver)",
  "current_stage": "enum string",
  "completed_stages": ["array of enum strings"],
  "active_workflow": "string (workflow_id)",
  "workflows": {
    "<workflow_id>": {
      "status": "enum: not_started | in_progress | paused | completed",
      "current_step": "integer (1-based)",
      "total_steps": "integer",
      "started_at": "string (ISO 8601)",
      "completed_at": "string (ISO 8601, optional)"
    }
  },
  "artifacts": {
    "<stage_name>": ["array of relative file paths"]
  },
  "external_manifests": ["array of manifest filenames"],
  "transitions": [
    {
      "from": "string",
      "to": "string",
      "stage_completed": "string",
      "condition": "string (optional rule)",
      "parallel": "boolean",
      "timestamp": "string (ISO 8601)"
    }
  ],
  "checkpoints": [
    {
      "stage": "string",
      "confirmed_at": "string (ISO 8601)",
      "condition": "string (optional)"
    }
  ],
  "metadata": {
    "title": "string",
    "description": "string",
    "target_journal": "string",
    "target_conference": "string",
    "funding_agency": "string",
    "deadline": "string (ISO 8601 date)",
    "research_field": "string",
    "keywords": ["array of strings"],
    "notes": "string"
  }
}
```

### 新增字段说明

- `external_manifests`：检测到的外部技能清单文件（如 `analysis_manifest.json`、`figure_manifest.json`、`schematic_manifest.json`），用于判断外部阶段是否完成。
- `transitions`：记录每次阶段完成的转移日志，支持 `--condition` 条件规则、`--parallel` 并行标记。
- `checkpoints`：人工确认节点，由 `--checkpoint` 生成，用于需要用户显式确认的决策门。

## Stage Enumeration

Valid values for `current_stage` and items in `completed_stages`:

| Value | Display Name | Corresponding Skill |
|-------|-------------|---------------------|
| `ideation` | Research Ideation | scientific-ideation |
| `literature` | Literature Review | scientific-literature-review |
| `design` | Research Design | scientific-research-design |
| `analysis` | Data Analysis | (external tools) |
| `manuscript` | Manuscript Writing | scientific-manuscript |
| `ethics` | Publishing Ethics & Compliance | scientific-publishing-ethics |
| `review` | Peer Review | scientific-peer-review |
| `communication` | Scientific Communication | scientific-communication |
| `grant` | Grant Writing | scientific-grant-writing |

## Artifact Detection Rules

The `scripts/detect_state.py` tool uses these heuristics to infer stage completion:

### Stage: ideation
**Markers:**
- `research_question.md` exists
- `risk_assessment.md` exists
- `decision_tree.md` exists
- `hypothesis.md` exists

**Confidence:** High if 2+ markers found

### Stage: literature
**Markers:**
- `literature_review.md` exists
- `knowledge_gaps.md` exists
- `evidence_table.md` exists
- `search_strategy.md` exists
- `citations.bib` or `.bib` file exists with >10 entries
- `references/` directory with >5 files

**Confidence:** High if `literature_review.md` exists; Medium if only `.bib` found

### Stage: design
**Markers:**
- `experimental_design.md` exists
- `hypothesis_framework.md` exists
- `statistical_plan.md` exists
- `preregistration.md` exists
- `data_management_plan.md` exists
- `protocol.md` exists
- `schematic_manifest.json` exists（外部插图技能产物）

**Confidence:** High if `experimental_design.md` exists

### Stage: analysis
**Markers:**
- `analysis_manifest.json` exists（外部数据分析技能产物）
- `data/` directory exists with data files
- `results/` directory exists
- `*.csv`, `*.xlsx`, `*.h5`, `*.RDS` data files present
- `analysis.R`, `analysis.py`, `*.ipynb` scripts present

**Confidence:** High if `analysis_manifest.json` exists; Medium otherwise

### Stage: manuscript
**Markers:**
- `manuscript.md` exists
- `manuscript.docx` exists
- `*.tex` LaTeX files present
- `abstract.md` exists
- `introduction.md`, `methods.md`, `results.md`, `discussion.md` exist
- `cover_letter.md` exists
- `highlights.md` exists
- `response_letter.md` exists
- `figure_manifest.json` exists（外部可视化技能产物）
- `schematic_manifest.json` exists（外部插图技能产物）

**Confidence:** High if `manuscript.md` or `.tex` found

### Stage: ethics
**Markers:**
- `ai_disclosure_statement.md` exists
- `reporting_guideline_checklist.md` exists
- `citation_integrity_report.md` exists

**Confidence:** High if any marker found

### Stage: review
**Markers:**
- `review_report.md` exists
- `reviewer_response.md` exists
- `revision_notes.md` exists
- `revision_checklist.md` exists
- Tracked changes in document files

**Confidence:** High if `review_report.md` or `reviewer_response.md` found

### Stage: communication
**Markers:**
- `*.pptx` presentation files exist
- `*.pdf` poster files exist
- `poster.tex` or `slides.tex` exists
- `presentation_plan.md` exists
- `video_abstract_script.md` exists
- `schematic_manifest.json` exists（外部插图技能产物）
- `website/` or `docs/` directory exists

**Confidence:** High if PPTX or poster PDF found

### Stage: grant
**Markers:**
- `proposal.pdf` exists
- `proposal.md` exists
- `budget.xlsx` or `budget.csv` exists
- `timeline.gantt` or `timeline.md` exists
- `biosketch.md` exists
- `specific_aims.md` exists
- `resubmission_strategy.md` exists
- Specific agency files: `project_summary.md`, `立项依据.md`

**Confidence:** High if `proposal.*` or agency-specific files found

## External Skill Registry Usage

外部可视化、插图、数据分析技能集合不内置于 `./skills`，而是通过 `references/external_skill_registry.json` 注册。约定产物存放路径：

- 数据图：`figures/` 目录 + `figure_manifest.json`
- 机制图：`schematics/` 目录 + `schematic_manifest.json`
- 分析结果：`results/` 目录 + `analysis_manifest.json`

`scientific-orchestrator` 通过检测这些清单文件判断外部阶段是否完成，并在 `workflow_runner.py` 报告中推荐外部技能交接。

## State Transition Rules

### Allowed Transitions

From any stage, the orchestrator can transition to:
- The next stage in the active workflow
- Any stage that has already been completed (for iteration)
- The `analysis` stage (for returning to data work)
- The `ethics` stage as an optional quality gate
- Any stage with an explicit user request

### Conditional Transitions

使用 `state_manager.py complete-stage <stage> --condition <rule>` 时，转移原因会被记录在 `transitions` 数组中。例如：

```bash
python state_manager.py complete-stage manuscript --condition "draft_complete_and_coauthor_approved"
```

### Parallel Task Marking

使用 `--parallel` 标记的任务会被加入 `completed_stages`，但不会推进 `current_stage`。适用于可并发执行的阶段（如同时生成图表、运行外部分析）：

```bash
python state_manager.py complete-stage analysis --parallel
```

### Checkpoint Confirmations

使用 `--checkpoint` 记录人工确认节点：

```bash
python state_manager.py complete-stage manuscript --checkpoint --condition "human_approved_draft"
```

### Transition Validation

`scripts/workflow_runner.py` validates transitions:

| From | To | Valid? | Notes |
|------|-----|--------|-------|
| ideation | literature | Yes | Natural flow |
| ideation | manuscript | Warning | Missing literature and design stages |
| manuscript | communication | Warning | Should include peer-review or ethics first |
| any | ethics | Yes | Optional quality gate |
| any | any | Yes (override) | User can always force a transition |

## Multi-Project Support

A single working directory may contain multiple projects. In this case:

1. Each project gets its own state file: `.scientific-project-<id>.json`
2. The `detect_state.py` script lists all detected projects
3. The `state_manager.py` accepts `--project-id` to target a specific project

## State File Example

```json
{
  "project_id": "proj-2026-001-a7f3",
  "created_at": "2026-05-15T08:30:00Z",
  "updated_at": "2026-07-02T09:00:00Z",
  "version": "1.1.0",
  "current_stage": "ethics",
  "completed_stages": ["ideation", "literature", "design", "analysis", "manuscript"],
  "active_workflow": "paper_pipeline",
  "workflows": {
    "paper_pipeline": {
      "status": "in_progress",
      "current_step": 6,
      "total_steps": 8,
      "started_at": "2026-05-15T08:30:00Z",
      "completed_at": null
    }
  },
  "artifacts": {
    "ideation": [
      "research_question.md",
      "risk_assessment.md"
    ],
    "literature": [
      "literature_review.md",
      "knowledge_gaps.md",
      "evidence_table.md",
      "search_strategy.md"
    ],
    "design": [
      "experimental_design.md",
      "statistical_plan.md",
      "preregistration.md"
    ],
    "analysis": [
      "analysis_manifest.json",
      "results/preliminary_analysis.csv"
    ],
    "manuscript": [
      "manuscript.md",
      "cover_letter.md",
      "highlights.md",
      "figure_manifest.json"
    ],
    "ethics": [],
    "review": [],
    "communication": [],
    "grant": []
  },
  "external_manifests": [
    "analysis_manifest.json",
    "figure_manifest.json"
  ],
  "transitions": [
    {
      "from": "manuscript",
      "to": "ethics",
      "stage_completed": "manuscript",
      "condition": "draft_complete",
      "parallel": false,
      "timestamp": "2026-07-02T08:30:00Z"
    }
  ],
  "checkpoints": [
    {
      "stage": "manuscript",
      "confirmed_at": "2026-07-02T08:30:00Z",
      "condition": "human_approved_draft"
    }
  ],
  "metadata": {
    "title": "Novel Biomarker Discovery in Early-Stage Cancer",
    "description": "Multi-omics integration for early detection",
    "target_journal": "Nature Medicine",
    "target_conference": "AACR Annual Meeting",
    "funding_agency": "",
    "deadline": "2026-12-01",
    "research_field": "Cancer Genomics",
    "keywords": ["biomarker", "early detection", "multi-omics", "machine learning"],
    "notes": "Awaiting ethics compliance checks before submission."
  }
}
```

## Recovery Scenarios

### Scenario: State File Corrupted

**Detection:** JSON parse error when reading `.scientific-project.json`
**Recovery:**
1. Rename corrupted file to `.scientific-project.json.bak`
2. Run `detect_state.py` to reconstruct state from artifacts
3. Initialize new state with reconstructed information
4. Prompt user to verify reconstructed state

### Scenario: User Works Outside Skill System

**Detection:** Files created manually without state updates
**Recovery:**
1. Run `detect_state.py` to detect new artifacts
2. Offer to update state file with discovered artifacts
3. Ask user to confirm stage advancement if artifacts suggest it

### Scenario: Workflow Switch Mid-Project

**Example:** User was working on `paper_pipeline` but now needs a `grant_pipeline`
**Recovery:**
1. Mark current workflow as `paused`
2. Initialize new workflow
3. Copy relevant completed stages to new workflow
4. Allow parallel tracking (both workflows appear in state)

### Scenario: External Skill Handoff Missing

**Detection:** Stage is active but expected manifest (`figure_manifest.json`, `schematic_manifest.json`, `analysis_manifest.json`) is absent
**Recovery:**
1. `workflow_runner.py` reports missing manifest and external skill recommendation
2. User invokes the external skill set with required inputs
3. External skill produces manifest file
4. `detect_state.py` or `state_manager.py --add-artifact` registers the manifest

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2026-05-20 | Initial state model definition |
| 1.1.0 | 2026-07-02 | Added `ethics` stage, external manifests, conditional transitions, checkpoints, parallel task marking |
