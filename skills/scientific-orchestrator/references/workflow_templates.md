<!-- Reference Metadata Type: Workflow Template Guide Last Verified: 2026-07-02 Version: 1.1.0 Note: Pre-defined multi-skill workflow sequences for the scientific orchestrator -->

# Workflow Templates

Pre-defined multi-skill sequences for common research scenarios. Each workflow specifies stages, decision gates, estimated effort, exit criteria, and external skill handoff points.

## External Skill Handoff Points

Several stages can produce outputs that are better handled by external skill sets registered in `external_skill_registry.json`. The orchestrator detects missing manifests and suggests handoffs automatically.

| Stage | External Skill | Trigger (missing manifest) | Typical Output |
|-------|----------------|---------------------------|----------------|
| `design` | scientific-illustration | `schematic_manifest.json` | Conceptual diagrams, causal DAGs, protocol flowcharts |
| `analysis` | scientific-data-analysis | `analysis_manifest.json` | Statistical results, power analysis, reproducible pipelines |
| `analysis` / `manuscript` | scientific-visualization | `figure_manifest.json` | Publication-ready data figures |
| `manuscript` / `communication` | scientific-illustration | `schematic_manifest.json` | Graphical abstracts, mechanism schematics |

Handoff rule: if a stage is active and its expected external manifest is missing, the orchestrator reports an external skill recommendation with the handoff prompt from the registry.

---

## Workflow 1: Paper Pipeline

**ID:** `paper_pipeline`
**Description:** Complete journey from research idea to published paper with conference presentation
**Use when:** Starting a new research project with the goal of journal publication
**Estimated duration:** 6-18 months (heavily dependent on experimental execution time)

### Stage Sequence

```
[1] ideation
    |
    v (gate: research question defined)
[2] literature-review
    |
    v (gate: knowledge gaps identified)
[3] research-design
    |
    v (gate: protocol finalized)
[4] execution  <-- EXTERNAL: data collection, experiments, simulations
    |
    v (gate: data collected and cleaned)
[5] manuscript
    |
    v (gate: full draft complete)
[6] ethics (optional quality gate)
    |
    v (gate: AI disclosure, reporting checklist, citation integrity verified)
[7] peer-review (self-critique before submission)
    |
    v (gate: manuscript submitted)
[8] peer-review (external response revision)
    |
    v (gate: manuscript accepted)
[9] communication
```

### Decision Gates

| Gate | Question | If YES | If NO |
|------|----------|--------|-------|
| After ideation | Is the research question specific and testable? | Proceed to literature | Refine with ideation skill |
| After literature | Are the knowledge gaps genuine and addressable? | Proceed to design | Return to ideation |
| After design | Is the protocol feasible with available resources? | Proceed to execution | Revise design or scope |
| After execution | Are the results sufficient to support a story? | Proceed to manuscript | Consider additional experiments |
| After manuscript | Is the draft ready for co-author review? | Proceed to ethics/self-peer-review | Continue writing |
| After ethics | Are AI disclosure, reporting guidelines, and citations compliant? | Proceed to peer-review | Fix compliance gaps |
| After peer-review | Are there major methodological concerns? | Revise manuscript | Submit to journal |

### Effort Estimates by Stage

| Stage | Skill | Estimated Effort | Agent-Assistable? |
|-------|-------|-----------------|-------------------|
| Ideation | scientific-ideation | 1-2 weeks | Yes |
| Literature | scientific-literature-review | 2-4 weeks | Yes (search + synthesis) |
| Design | scientific-research-design | 1-2 weeks | Yes |
| Execution | (external) | 3-12 months | No |
| Manuscript | scientific-manuscript | 2-6 weeks | Yes (writing + revision) |
| Ethics | scientific-publishing-ethics | 1-3 days | Yes |
| Peer Review | scientific-peer-review | 1-2 weeks | Yes |
| Communication | scientific-communication | 3-7 days | Yes |

### Exit Points

User can exit the workflow at any stage and resume later. Common exit points:
- After design: pause until experimental data is ready
- After manuscript: submit and wait for reviews
- After peer-review (pre-submission): circulate to co-authors

---

## Workflow 2: Data to Paper

**ID:** `data_to_paper`
**Description:** Transform existing data into a published manuscript
**Use when:** Data collection is complete; need to write and publish
**Estimated duration:** 2-6 months

### Stage Sequence

```
[1] manuscript
    |
    v (gate: draft complete)
[2] ethics (optional quality gate)
    |
    v (gate: compliance checks passed)
[3] peer-review
    |
    v (gate: submitted)
[4] communication (post-acceptance)
```

### Decision Gates

| Gate | Question | If YES | If NO |
|------|----------|--------|-------|
| Entry | Is data analysis complete? | Begin manuscript | Complete analysis first (external data-analysis skill) |
| After manuscript | Does the story hold together? | Proceed to ethics/peer-review | Restructure or add analysis |
| After ethics | Are reporting guidelines and disclosures complete? | Proceed to submission | Fix compliance gaps |

### Key Difference from Paper Pipeline
- Skips ideation, literature, and design (assumed complete)
- Execution stage is already done
- Faster time-to-submission

---

## Workflow 3: Paper to Presentation

**ID:** `paper_to_presentation`
**Description:** Convert an existing or accepted paper into conference materials
**Use when:** Manuscript is complete/accepted and a presentation is needed
**Estimated duration:** 1-2 weeks

### Stage Sequence

```
[1] communication (slides, poster, or both)
```

### Decision Gates

| Gate | Question | If YES | If NO |
|------|----------|--------|-------|
| Entry | Is the paper content stable? | Begin | Finalize paper first |

### Output Options
- Conference slides (15-20 min presentation)
- Poster (A0 or custom size)
- Lightning talk (5 min)
- Seminar (45-60 min)

### External Skill Handoff
- If the presentation needs original schematics or graphical abstracts, route to `scientific-illustration` (external).

---

## Workflow 4: Grant Pipeline

**ID:** `grant_pipeline`
**Description:** Develop a competitive funding proposal from initial idea to submission
**Use when:** Goal is securing research funding
**Estimated duration:** 1-3 months

### Stage Sequence

```
[1] ideation
    |
    v (gate: innovative concept defined)
[2] literature-review
    |
    v (gate: gap and significance established)
[3] research-design
    |
    v (gate: feasible plan with milestones)
[4] ethics (optional quality gate)
    |
    v (gate: compliance and disclosure checks passed)
[5] grant-writing
    |
    v (gate: proposal submitted)
```

### Decision Gates

| Gate | Question | If YES | If NO |
|------|----------|--------|-------|
| After ideation | Is the concept innovative and significant? | Proceed to literature | Refine or pivot |
| After literature | Is the gap well-supported by current literature? | Proceed to design | Expand literature search |
| After design | Is the timeline realistic with available resources? | Proceed to ethics/grant-writing | Revise scope or budget |
| After ethics | Are required disclosures and reporting plans in place? | Proceed to submission | Fix compliance gaps |

### Agency-Specific Branches

At the grant-writing stage, the workflow branches by target agency:
- **NSF:** Broader impacts, intellectual merit narrative
- **NIH:** Specific aims, significance/innovation/approach structure
- **NSFC:** 立项依据, 研究内容, 研究基础
- **NKRD:** 国家重点研发计划 format

---

## Workflow 5: Quick Poster

**ID:** `quick_poster`
**Description:** Rapid poster creation for preliminary results or early-stage work
**Use when:** Need a poster for an upcoming session, no full paper planned yet
**Estimated duration:** 2-4 weeks

### Stage Sequence

```
[1] ideation (lightweight: frame the story)
    |
    v
[2] communication (poster format)
```

### Decision Gates

| Gate | Question | If YES | If NO |
|------|----------|--------|-------|
| Entry | Is there at least one result or concept to present? | Begin | Not ready for poster |
| After ideation | Can the story be told in poster format (limited space)? | Proceed | Consider talk instead |

### Notes
- This is a condensed workflow; depth is sacrificed for speed
- Literature review is informal (not a separate stage)
- No manuscript stage

---

## Workflow 6: Review and Revise

**ID:** `review_and_revise`
**Description:** Structured response to peer review comments
**Use when:** Manuscript received external reviews and needs revision
**Estimated duration:** 2-4 weeks

### Stage Sequence

```
[1] peer-review (organize and categorize reviewer comments)
    |
    v (gate: response strategy defined)
[2] manuscript (implement revisions)
    |
    v (gate: revisions complete)
[3] ethics (optional re-check)
    |
    v (gate: disclosures and citations still valid)
[4] communication (optional: supplementary materials)
```

### Decision Gates

| Gate | Question | If YES | If NO |
|------|----------|--------|-------|
| Entry | Are all reviewer comments received? | Begin | Wait for all reviews |
| After peer-review | Are there major methodological revisions? | Extend manuscript stage | Minor revisions only |
| After manuscript | Are all points addressed in response letter? | Resubmit | Continue revisions |
| After ethics | Did revisions introduce new AI-generated text or citations? | Update disclosures | Proceed to resubmit |

### Output Artifacts
- Revised manuscript with tracked changes
- Point-by-point response letter
- Updated supplementary materials (if applicable)
- Updated AI disclosure / citation integrity report (if changed)

---

## Custom Workflow Guidelines

Users and agents can define custom workflows by combining stages. Rules:

1. **Every workflow must start with a clear goal** (publish, fund, present)
2. **Stages must respect dependencies** — manuscript cannot precede research-design
3. **Optional stages must be explicitly marked** — use brackets: `[communication]`, `[ethics]`
4. **Every workflow should have at least one exit point** defined
5. **Gate conditions should be binary** (pass/fail) for agent clarity
6. **External skill handoffs must reference the registry** — do not treat visualization, illustration, or data-analysis as internal skills

### Custom Workflow Example

```
Goal: Publish a methods paper about a new computational tool
Workflow: tool_paper

[1] ideation (what problem does the tool solve?)
[2] literature-review (existing tools and their limitations)
[3] research-design (benchmark design)
[4] analysis <-- EXTERNAL: scientific-data-analysis + scientific-visualization
[5] manuscript (focus on Methods and Benchmarking)
[6] [ethics] (AI disclosure, reporting checklist)
[7] peer-review
[8] communication (software demo at conference)
```
