---
name: scientific-orchestrator
description: "Coordinate multi-skill research workflows across the 8 scientific writing skills. Detect project state, route to appropriate skills, track progress, and manage handoffs between ideation, literature review, research design, manuscript writing, peer review, grant writing, scientific communication, and publishing ethics."
allowed-tools: [Read, Write, Edit, Bash]
---

# Scientific Orchestrator

## Overview

The scientific orchestrator is the coordination hub for the research workflow. It does not replace any individual skill; instead, it determines which skill to invoke, when, and in what order based on the user's current project state and goals.

**Three core capabilities:**

1. **State Detection** — Infer which stage of the research lifecycle a project is in by scanning existing files and artifacts
2. **Skill Routing** — Route the user to the most appropriate next skill based on project state and stated intent
3. **Workflow Management** — Track progress through pre-defined multi-skill workflows (e.g., "from idea to publication")

**Note:** This skill contains lightweight coordination scripts. It delegates all substantive work to the 8 domain-specific skills. Visualization, data analysis, and scientific illustration are handled by external skill sets registered in `references/external_skill_registry.json` and are not internal skills.

## When to Use This Skill

This skill should be used when:
- Starting a new research project and unsure where to begin
- Resuming a project after a break and need to re-establish context
- The user's request spans multiple skills (e.g., "help me go from data to a conference presentation")
- A project feels "stuck" and the next step is unclear
- Need to track overall project progress across multiple skill boundaries
- Switching between goals (e.g., from writing a paper to applying for a grant)
- Onboarding a new project into the skill system

## When NOT to Use This Skill

- Do not use when the user explicitly names a specific skill (e.g., "use scientific-manuscript to write my Methods section")
- Do not use for the actual content work — always delegate to domain skills
- Do not use if the user's request is narrow and self-contained within one skill
- Do not invoke visualization, illustration, or data-analysis as internal skills; route through the external skill registry instead

## Quick Start

### For Users: Starting a New Project

```
"我想发表一篇关于 [主题] 的论文，目前处于 [阶段/ nothing]，目标是 [目标期刊/会议]。"
```

The orchestrator will:
1. Detect or initialize project state
2. Recommend the appropriate workflow template
3. Identify the current stage and next skill to invoke
4. Present a roadmap with estimated effort

### For Agents: Routing Decision Flow

```
User makes a request
        |
        v
Is a specific skill explicitly named?
    YES → Invoke that skill directly, do not use orchestrator
    NO  → Continue below
        |
        v
Does a project state file (.scientific-project.json) exist?
    YES → Load state, detect current stage, suggest next skill
    NO  → Treat as new project, ask for goal, recommend workflow
        |
        v
Does the request span multiple skills?
    YES → Load/create workflow template, decompose into stages
    NO  → Route to single appropriate skill, update state after completion
```

## Project State Model

Each tracked project has a state file (`.scientific-project.json` in the working directory).

### State Schema

```json
{
  "project_id": "auto-generated-uuid",
  "created_at": "2026-05-20T10:00:00Z",
  "updated_at": "2026-05-20T10:00:00Z",
  "current_stage": "ideation",
  "completed_stages": [],
  "active_workflow": "paper_pipeline",
  "workflows": {
    "paper_pipeline": {
      "status": "in_progress",
      "current_step": 1,
      "total_steps": 8
    }
  },
  "artifacts": {
    "ideation": ["research_question.md"],
    "literature": [],
    "design": [],
    "analysis": [],
    "manuscript": [],
    "ethics": [],
    "review": [],
    "communication": [],
    "grant": []
  },
  "external_manifests": [],
  "transitions": [],
  "checkpoints": [],
  "metadata": {
    "title": "",
    "target_journal": "",
    "target_conference": "",
    "funding_agency": "",
    "deadline": "",
    "research_field": "",
    "notes": ""
  }
}
```

### Stage Definitions

| Stage | Skill | Key Artifacts | Entry Condition | Exit Condition |
|-------|-------|---------------|-----------------|----------------|
| **ideation** | scientific-ideation | `research_question.md`, `risk_assessment.md` | No project state exists | Research question defined |
| **literature** | scientific-literature-review | `literature_review.md`, `knowledge_gaps.md`, `evidence_table.md`, `search_strategy.md` | Research question exists | Gap analysis complete |
| **design** | scientific-research-design | `experimental_design.md`, `hypothesis_framework.md`, `statistical_plan.md`, `preregistration.md`, `data_management_plan.md` | Gaps identified | Protocol finalized |
| **analysis** | (external tools) | `analysis_manifest.json`, raw/processed data, `results/*` | Data collected | Analysis complete |
| **manuscript** | scientific-manuscript | `manuscript.md`, `*.bib`, `cover_letter.md`, `highlights.md`, `response_letter.md`, `figure_manifest.json` | Outline + results ready | Full draft complete |
| **ethics** | scientific-publishing-ethics | `ai_disclosure_statement.md`, `reporting_guideline_checklist.md`, `citation_integrity_report.md` | Manuscript or proposal draft exists | Compliance checks passed |
| **review** | scientific-peer-review | `review_report.md`, `revision_checklist.md`, `response_letter.md` | Draft exists | Revisions addressed |
| **communication** | scientific-communication | `slides.pptx`, `poster.pdf`, `presentation_plan.md`, `video_abstract_script.md`, `schematic_manifest.json` | Paper accepted or ready | Presentation delivered |
| **grant** | scientific-grant-writing | `proposal.pdf`, `budget.xlsx`, `timeline.gantt`, `specific_aims.md`, `resubmission_strategy.md` | Funding opportunity identified | Proposal submitted |

## Workflow Templates

Workflows are ordered sequences of stages with decision gates. See `references/workflow_templates.md` for full definitions.

### 1. Paper Pipeline (Most Common)

```
ideation → literature-review → research-design → [execution] → manuscript → [ethics] → peer-review → communication
```

**Use when:** Starting from scratch with the goal of publishing a research paper.
**Estimated duration:** 6-18 months (execution phase dominates)
**Note:** The execution stage (data collection, experiments) happens outside the skill system. The `ethics` stage is an optional quality gate before submission.

### 2. Data to Paper

```
manuscript → [ethics] → peer-review → communication
```

**Use when:** Data already collected, need to publish.
**Estimated duration:** 2-6 months

### 3. Paper to Presentation

```
communication
```

**Use when:** Manuscript is complete or accepted, need slides/poster for a conference.
**Estimated duration:** 1-2 weeks

### 4. Grant Pipeline

```
ideation → literature-review → research-design → [ethics] → grant-writing
```

**Use when:** Goal is securing research funding.
**Estimated duration:** 1-3 months

### 5. Quick Poster

```
ideation → communication (poster only)
```

**Use when:** Preliminary results for a poster session, no full paper planned yet.
**Estimated duration:** 2-4 weeks

### 6. Review and Revise

```
peer-review → manuscript → [ethics] → communication
```

**Use when:** Manuscript received reviews, need structured revision and resubmission.
**Estimated duration:** 2-4 weeks

## Routing Logic by User Intent

### "I want to publish a paper on [topic]"
→ **Workflow:** paper_pipeline
→ **Start stage:** ideation
→ **First skill:** scientific-ideation

### "I have data and need to write it up"
→ **Workflow:** data_to_paper
→ **Start stage:** manuscript
→ **First skill:** scientific-manuscript
→ **External check:** If `analysis_manifest.json` or `figure_manifest.json` is missing, recommend external data-analysis/visualization skills

### "My paper was accepted, I need slides for a conference"
→ **Workflow:** paper_to_presentation
→ **Start stage:** communication
→ **First skill:** scientific-communication
→ **External check:** If `schematic_manifest.json` is missing and graphical abstract needed, recommend external illustration skill

### "I need to write a grant proposal"
→ **Workflow:** grant_pipeline
→ **Start stage:** ideation
→ **First skill:** scientific-ideation

### "Help me continue my project"
→ **Action:** Run `scripts/detect_state.py` to infer stage
→ **Next:** Suggest next skill based on detected stage

### "I got reviewer comments back"
→ **Workflow:** review_and_revise
→ **Start stage:** peer-review
→ **First skill:** scientific-peer-review

### "Check my manuscript for ethics/compliance issues"
→ **Workflow:** paper_pipeline (jump to ethics gate)
→ **Start stage:** ethics
→ **First skill:** scientific-publishing-ethics

## Conditional Branching and External Skill Handoffs

The orchestrator supports conditional transitions and external skill handoffs.

### Conditional Transitions

Use `--condition <rule>` with `state_manager.py complete-stage` to record why a transition happened. This supports audit trails and human-reviewable decision gates.

```bash
python skills/scientific-orchestrator/scripts/state_manager.py \
  complete-stage manuscript \
  --condition "draft_complete_and_coauthor_approved" \
  --checkpoint
```

The `--checkpoint` flag records a human confirmation node in `checkpoints`.
The `--parallel` flag marks a stage as completed in parallel without advancing the sequential `current_stage`.

### External Skill Handoffs

External skills are registered in `references/external_skill_registry.json`. The orchestrator detects missing manifests and recommends handoffs:

| Missing Manifest | External Skill | When to Hand Off |
|------------------|----------------|------------------|
| `analysis_manifest.json` | scientific-data-analysis | Before manuscript if statistical analysis is not done |
| `figure_manifest.json` | scientific-visualization | During manuscript if publication figures are needed |
| `schematic_manifest.json` | scientific-illustration | During design/manuscript/communication if diagrams are needed |

Example recommendation from `workflow_runner.py`:

```
External Skill Handoffs:
  - 数据可视化 (scientific-visualization)
    数据图应由外部可视化技能集合生成。请提供数据文件路径、图表类型和目标期刊规范。
```

Agents must not treat these as internal skills. Always route through the registry and require the external skill to produce the corresponding manifest file.

## Agent Execution Protocol

When acting as the orchestrator, follow this protocol:

### Step 1: Detect or Initialize State

```bash
# Check if project state exists
python skills/scientific-orchestrator/scripts/detect_state.py
```

- If state file found: load it, report current stage
- If no state found: ask user for project goal, initialize state with chosen workflow

### Step 2: Identify Current Position

Compare artifacts in the working directory against the stage definitions. The highest completed stage is the current position. Also check `external_manifests` to see which external stages are complete.

### Step 3: Recommend Next Action

Use `stage_action_planner.py` to produce a concrete, runnable script pipeline for the current stage:

```bash
python skills/scientific-orchestrator/scripts/stage_action_planner.py --dir . --output stage_plan.md
```

This outputs commands such as:

```bash
python skills/scientific-literature-review/scripts/query_decomposer.py --question "..." --output sub_queries.json
python skills/scientific-literature-review/scripts/search_databases.py --query "..." --output search_results.json
python skills/scientific-literature-review/scripts/synthesize.py --input search_results.json --output literature_review.md
```

The planner automatically skips actions whose output artifacts already exist and flags missing external manifests.

Then, based on the workflow template and current position:
1. State what stage the project is in
2. Identify the next skill to invoke
3. Explain what that skill will produce
4. Note any prerequisites or decision gates
5. Flag missing external manifests and suggest handoffs if relevant

### Step 4: Update State After Skill Completion

After a skill finishes its work, update the state file:

```bash
python skills/scientific-orchestrator/scripts/state_manager.py \
  complete-stage manuscript \
  --condition "draft_complete"

python skills/scientific-orchestrator/scripts/state_manager.py \
  add-artifact manuscript manuscript/manuscript.md
```

For parallel external work:

```bash
python skills/scientific-orchestrator/scripts/state_manager.py \
  complete-stage analysis --parallel --condition "external_analysis_running"
```

### Step 5: Offer Continuation or Exit

After each skill completes, ask the user:
- "Continue to the next stage ([next_stage])?"
- "Switch to a different workflow?"
- "Pause and resume later?"
- "Run the optional ethics quality gate before proceeding?"

## Scripts

| Script | Purpose | Example |
|--------|---------|---------|
| `scripts/detect_state.py` | Scan directory and infer project stage | `python detect_state.py` |
| `scripts/state_manager.py` | Read, write, update project state | `python state_manager.py --init --workflow paper_pipeline` |
| `scripts/workflow_runner.py` | Validate workflow progress, suggest external handoffs, report recovery options | `python workflow_runner.py --workflow paper_pipeline` |
| `scripts/stage_action_planner.py` | Generate a concrete script pipeline for the current stage | `python stage_action_planner.py --dir . --output stage_plan.md` |

## Skill Handoff Patterns

### ideation → literature-review
**Output:** `research_question.md`, `risk_assessment.md`
**Input:** Research questions, key terms for database searches
**Action:** Provide the research question and target keywords to the literature-review skill

### literature-review → research-design
**Output:** `literature_review.md`, `knowledge_gaps.md`, `evidence_table.md`, `search_strategy.md`
**Input:** Identified gaps, analogous methods from literature
**Action:** Use gap analysis to frame hypothesis and experimental design

### research-design → manuscript
**Output:** `experimental_design.md`, statistical plan, `data_management_plan.md`
**Input:** Methods descriptions, results narrative, target journal requirements
**Action:** Use the manuscript skill to draft Methods and Results once analysis is complete

### research-design / manuscript → external visualization/illustration/data-analysis
**Output:** Brief for external skill (diagram description, data file path, figure type)
**Input:** `schematic_manifest.json`, `figure_manifest.json`, or `analysis_manifest.json`
**Action:** Hand off to the appropriate external skill set and register the returned manifest

### manuscript → ethics (optional)
**Output:** Complete draft manuscript
**Input:** Target journal AI policy, study type, citation list
**Action:** Use scientific-publishing-ethics to generate disclosures, reporting checklists, and citation integrity reports

### manuscript → peer-review
**Output:** Complete draft manuscript
**Input:** Manuscript text, target journal criteria
**Action:** Use peer-review skill to self-critique before submission or to organize responses to external reviews

### peer-review → communication
**Output:** Revised manuscript, reviewer response letter
**Input:** Final paper content, key findings for presentation
**Action:** Extract key findings and transform into slides/poster for conference

## Cross-Skill Artifact Map

| Artifact | Produced By | Consumed By |
|----------|-------------|-------------|
| `research_question.md` | scientific-ideation | scientific-literature-review, scientific-research-design |
| `risk_assessment.md` | scientific-ideation | scientific-grant-writing |
| `literature_review.md` | scientific-literature-review | scientific-research-design, scientific-manuscript |
| `knowledge_gaps.md` | scientific-literature-review | scientific-ideation (refinement), scientific-research-design |
| `evidence_table.md` | scientific-literature-review | scientific-research-design |
| `search_strategy.md` | scientific-literature-review | scientific-research-design |
| `experimental_design.md` | scientific-research-design | scientific-manuscript (Methods), scientific-grant-writing |
| `hypothesis_framework.md` | scientific-research-design | scientific-manuscript |
| `statistical_plan.md` | scientific-research-design | scientific-manuscript, external data-analysis |
| `preregistration.md` | scientific-research-design | scientific-manuscript |
| `data_management_plan.md` | scientific-research-design | scientific-manuscript, scientific-grant-writing |
| `analysis_manifest.json` | external scientific-data-analysis | scientific-manuscript |
| `figure_manifest.json` | external scientific-visualization | scientific-manuscript |
| `schematic_manifest.json` | external scientific-illustration | scientific-manuscript, scientific-communication |
| `manuscript.md` | scientific-manuscript | scientific-peer-review, scientific-communication |
| `cover_letter.md` | scientific-manuscript | journal submission |
| `highlights.md` | scientific-manuscript | journal submission |
| `response_letter.md` | scientific-manuscript | journal resubmission |
| `ai_disclosure_statement.md` | scientific-publishing-ethics | journal submission |
| `reporting_guideline_checklist.md` | scientific-publishing-ethics | journal submission |
| `citation_integrity_report.md` | scientific-publishing-ethics | scientific-manuscript |
| `review_report.md` | scientific-peer-review | scientific-manuscript (revisions) |
| `revision_checklist.md` | scientific-peer-review | scientific-manuscript (revisions) |
| `slides.pptx` | scientific-communication | (final deliverable) |
| `poster.pdf` | scientific-communication | (final deliverable) |
| `presentation_plan.md` | scientific-communication | scientific-communication |
| `video_abstract_script.md` | scientific-communication | (final deliverable) |
| `proposal.pdf` | scientific-grant-writing | (final deliverable) |
| `specific_aims.md` | scientific-grant-writing | scientific-grant-writing |
| `resubmission_strategy.md` | scientific-grant-writing | scientific-grant-writing |

## Reference Materials

| File | Content | Purpose |
|------|---------|---------|
| `references/workflow_templates.md` | Full workflow definitions with decision gates, external handoff points, and estimated effort | Select and customize workflows |
| `references/state_model.md` | Detailed state schema, stage definitions, artifact catalog, transition rules | Understand project state structure |
| `references/external_skill_registry.json` | Input/output contracts for external visualization, illustration, and data-analysis skills | Route to external skill sets |
| `references/artifact_schema.md` | Cross-skill Markdown frontmatter and artifact conventions | Ensure interoperability |

## Integration with Other Skills

- **scientific-ideation** — Entry point for new projects; generates research questions that seed all downstream workflows
- **scientific-literature-review** — Provides foundational knowledge base, evidence tables, and gap analysis for design and manuscript stages
- **scientific-research-design** — Determines experimental structure that shapes Methods sections and grant proposals
- **scientific-manuscript** — Central integration point; consumes outputs from ideation, literature, and design
- **scientific-publishing-ethics** — Optional quality gate for AI disclosure, reporting guidelines, and citation integrity before submission or resubmission
- **scientific-peer-review** — Quality gate before submission; also used for revising after external reviews
- **scientific-grant-writing** — Uses ideation, literature, and design outputs to build funding proposals
- **scientific-communication** — Final dissemination stage; transforms manuscript content into presentations
- **external skill sets** (scientific-visualization, scientific-illustration, scientific-data-analysis) — Registered via `external_skill_registry.json`; invoked when figures, schematics, or computational analysis are required
