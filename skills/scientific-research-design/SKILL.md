---
name: scientific-research-design
description: "Design rigorous scientific studies and generate testable hypotheses. Formulate competing explanations from observations, design experiments, evaluate methodology, assess biases and confounding, and apply evidence quality frameworks (GRADE, Cochrane ROB) for both planning and critiquing research."
allowed-tools: [Read, Write, Edit, Bash]
---

# Scientific Research Design

## Overview

Scientific research design is the systematic process of generating testable hypotheses and planning rigorous studies to evaluate them. This skill now includes **five command-line scripts** that automate the design phase and produce orchestrator-compatible Markdown artifacts with YAML frontmatter. It still integrates two essential capabilities:

1. **Hypothesis Generation** — Developing evidence-based, testable explanations from observations, exploring competing hypotheses, and formulating specific predictions
2. **Methodological Rigor** — Evaluating and designing experiments with appropriate controls, minimizing bias, ensuring statistical validity, and applying evidence quality frameworks

Apply this skill when developing hypotheses, designing experiments, critiquing study methodology, or planning research projects across scientific domains.

---

## Automated Design Scripts

All scripts live in `skills/scientific-research-design/scripts/` and follow the project conventions: `argparse` CLI, JSON or Markdown output, graceful error handling, and free public APIs when available.

| Script | Output artifact | Purpose |
|--------|-----------------|---------|
| `competing_hypotheses.py` | `hypothesis_framework.md` | Generate 3-5 competing hypotheses with quality scores, predictions, and optional OpenAlex evidence anchors. |
| `causal_dag.py` | `experimental_design.md` | Produce Mermaid/Graphviz causal DAGs and recommend identification strategies. |
| `preregistration.py` | `preregistration.md` | Emit an OSF/AsPredicted-style preregistration template. |
| `dmp.py` | `data_management_plan.md` | Generate a funder-specific data management plan (NSF/NSFC/journal/generic). |
| `statistical_plan.py` | `statistical_plan.md` | Build a statistical analysis plan with a power/sample-size table. |

Each Markdown artifact includes the frontmatter defined in `scientific-orchestrator/references/artifact_schema.md` (`title`, `research_question`, `target_journal`, `stage: design`, `generated_by`, `date`, `version`, `status`).

### Example Commands

Generate a competing-hypotheses framework:

```bash
python scripts/competing_hypotheses.py \
  --research-question "Does exercise improve cognitive function in older adults?" \
  --num-hypotheses 5 \
  --search-evidence \
  --output hypothesis_framework.md
```

Build a causal DAG and identification strategy:

```bash
python scripts/causal_dag.py \
  --research-question "Does exercise improve cognition?" \
  --exposure Exercise \
  --outcome Cognition \
  --confounders "age,sex,education" \
  --mediators "BDNF,inflammation" \
  --output experimental_design.md
```

Draft a preregistration:

```bash
python scripts/preregistration.py \
  --research-question "Does X reduce Y?" \
  --hypothesis "X reduces Y by mechanism M" \
  --primary-outcome "Y score" \
  --planned-n 200 \
  --output preregistration.md
```

Create a funder-specific data management plan:

```bash
python scripts/dmp.py \
  --research-question "Does X reduce Y?" \
  --funder nsf \
  --data-types "survey,imaging" \
  --repository "Zenodo" \
  --output data_management_plan.md
```

Generate a statistical plan with power calculations:

```bash
python scripts/statistical_plan.py \
  --research-question "Does X reduce Y?" \
  --design "two-arm RCT" \
  --primary-outcome "Y score" \
  --effect-size 0.5 \
  --planned-n 128 \
  --output statistical_plan.md
```

All scripts support `--format json` for downstream automation and degrade gracefully when optional literature searches or calculations cannot be completed.

### Prompt Templates

Use these prompts when asking an agent to run the design scripts:

1. **Competing hypotheses**: "For the research question `{question}`, generate a `hypothesis_framework.md` with 3-5 competing hypotheses, quality scores, and testable predictions. Optionally anchor each with evidence from OpenAlex."
2. **Causal DAG**: "Draw a causal DAG for exposure `{exposure}` and outcome `{outcome}` and write it to `experimental_design.md`. Include confounders `{confounders}` and recommend an identification strategy."
3. **Preregistration**: "Draft an OSF-style preregistration in `preregistration.md` for `{study_title}` with hypothesis `{hypothesis}`, primary outcome `{outcome}`, and planned N `{n}`."
4. **Data management plan**: "Create a `{funder}` data management plan in `data_management_plan.md` for the study `{title}`."
5. **Statistical plan**: "Generate `statistical_plan.md` for a `{design}` testing `{outcome}` with Cohen's d = `{d}` and planned N = `{n}`."

---

## When to Use This Skill

This skill should be used when:
- Developing hypotheses from observations or preliminary data
- Designing experiments to test scientific questions
- Evaluating research methodology and experimental design
- Exploring competing explanations for phenomena
- Formulating testable predictions for research
- Assessing statistical validity and evidence quality
- Identifying biases and confounding in studies
- Planning research projects or reviewing study protocols
- Applying GRADE or Cochrane risk of bias assessments

---

# Part 1: Hypothesis Generation

## Workflow

Follow this systematic process to generate robust scientific hypotheses:

### 1. Understand the Phenomenon

Start by clarifying the observation, question, or phenomenon that requires explanation:

- Identify the core observation or pattern that needs explanation
- Define the scope and boundaries of the phenomenon
- Note any constraints or specific contexts
- Clarify what is already known vs. what is uncertain
- Identify the relevant scientific domain(s)

### 2. Conduct Comprehensive Literature Search

Search existing scientific literature to ground hypotheses in current evidence:

**For biomedical topics:**
- Use PubMed searches to access relevant literature
- Search for recent reviews, meta-analyses, and primary research
- Look for similar phenomena, related mechanisms, or analogous systems

**For all scientific domains:**
- Use web search to find recent papers, preprints, and reviews
- Search for established theories, mechanisms, or frameworks
- Identify gaps in current understanding

**Search strategy:**
- Begin with broad searches to understand the landscape
- Narrow to specific mechanisms, pathways, or theories
- Look for contradictory findings or unresolved debates

### 3. Synthesize Existing Evidence

Analyze and integrate findings from literature search:

- Summarize current understanding of the phenomenon
- Identify established mechanisms or theories that may apply
- Note conflicting evidence or alternative viewpoints
- Recognize gaps, limitations, or unanswered questions
- Identify analogies from related systems or domains

### 4. Generate Competing Hypotheses

Develop 3-5 distinct hypotheses that could explain the phenomenon. Each hypothesis should:

- Provide a mechanistic explanation (not just description)
- Be distinguishable from other hypotheses
- Draw on evidence from the literature synthesis
- Consider different levels of explanation (molecular, cellular, systemic, population, etc.)

**Strategies for generating hypotheses:**
- Apply known mechanisms from analogous systems
- Consider multiple causative pathways
- Explore different scales of explanation
- Question assumptions in existing explanations
- Combine mechanisms in novel ways

### 5. Evaluate Hypothesis Quality

Assess each hypothesis against established quality criteria:

- **Testability:** Can the hypothesis be empirically tested?
- **Falsifiability:** What observations would disprove it?
- **Parsimony:** Is it the simplest explanation that fits the evidence?
- **Explanatory Power:** How much of the phenomenon does it explain?
- **Scope:** What range of observations does it cover?
- **Consistency:** Does it align with established principles?
- **Novelty:** Does it offer new insights beyond existing explanations?

Explicitly note the strengths and weaknesses of each hypothesis.

### 6. Design Experimental Tests

For each viable hypothesis, propose specific experiments or studies to test it:

**Experimental design elements:**
- What would be measured or observed?
- What comparisons or controls are needed?
- What methods or techniques would be used?
- What sample sizes or statistical approaches are appropriate?
- What are potential confounds and how to address them?

**Consider multiple approaches:**
- Laboratory experiments (in vitro, in vivo, computational)
- Observational studies (cross-sectional, longitudinal, case-control)
- Clinical trials (if applicable)
- Natural experiments or quasi-experimental designs

### 7. Formulate Testable Predictions

For each hypothesis, generate specific, quantitative predictions:

- State what should be observed if the hypothesis is correct
- Specify expected direction and magnitude of effects when possible
- Identify conditions under which predictions should hold
- Distinguish predictions between competing hypotheses
- Note predictions that would falsify the hypothesis

### 8. Present Structured Output

Generate a professional document with the following structure:

**Main Text:**
1. **Executive Summary** - Brief overview (0.5 page)
2. **Competing Hypotheses** - Each hypothesis with mechanistic explanation and key evidence (2-3 pages)
3. **Testable Predictions** - Key predictions (0.5-1 page)
4. **Critical Comparisons** - Priority comparison of hypotheses (0.5 page)

**Appendices:**
- **Appendix A:** Comprehensive literature review with extensive citations
- **Appendix B:** Detailed experimental designs with full protocols
- **Appendix C:** Quality assessment tables and detailed evaluations
- **Appendix D:** Supplementary evidence and analogous systems

---

# Part 2: Research Design and Methodology

## Research Design Guidance

### 1. Research Question Refinement

- Ensure question is specific, answerable, and falsifiable
- Verify it addresses a gap or contradiction in literature
- Confirm feasibility (resources, ethics, time)
- Define variables operationally

### 2. Design Selection

- Match design to question (causal → experimental; associational → observational)
- Consider feasibility and ethical constraints
- Choose between-subjects, within-subjects, or mixed designs
- Plan factorial designs if testing multiple factors

### 3. Bias Minimization Strategy

- Implement randomization when possible
- Plan blinding at all feasible levels (participants, providers, assessors)
- Identify and plan to control confounds (randomization, matching, stratification, statistical adjustment)
- Standardize all procedures
- Plan to minimize attrition

### 4. Sample Planning

- Conduct a priori power analysis (specify expected effect, desired power, alpha)
- Account for attrition in sample size
- Define clear inclusion/exclusion criteria
- Consider recruitment strategy and feasibility
- Plan for sample representativeness

### 5. Measurement Strategy

- Select validated, reliable instruments
- Use objective measures when possible
- Plan multiple measures of key constructs (triangulation)
- Ensure measures are sensitive to expected changes
- Establish inter-rater reliability procedures

### 6. Analysis Planning

- Prespecify all hypotheses and analyses
- Designate primary outcome clearly
- Plan statistical tests with assumption checks
- Specify how missing data will be handled
- Plan to report effect sizes and confidence intervals
- Consider multiple comparison corrections

### 7. Transparency and Rigor

- Preregister study and analysis plan
- Use reporting guidelines (CONSORT, STROBE, PRISMA)
- Plan to report all outcomes, not just significant ones
- Distinguish confirmatory from exploratory analyses
- Commit to data/code sharing

---

# Part 3: Critical Evaluation

## Methodology Critique

### Study Design Assessment
- Is the design appropriate for the research question?
- Can the design support causal claims being made?
- Are comparison groups appropriate and adequate?

### Validity Analysis
- **Internal validity:** Can we trust the causal inference?
  - Check randomization quality
  - Evaluate confounding control
  - Assess selection bias
  - Review attrition/dropout patterns
- **External validity:** Do results generalize?
  - Evaluate sample representativeness
  - Consider ecological validity of setting
- **Construct validity:** Do measures capture intended constructs?
  - Review measurement validation
  - Check operational definitions
- **Statistical conclusion validity:** Are statistical inferences sound?
  - Verify adequate power/sample size
  - Check assumption compliance
  - Evaluate test appropriateness

### Control and Blinding
- Was randomization properly implemented?
- Was blinding feasible and implemented?
- Are control conditions appropriate?

## Bias Detection

### Cognitive Biases (Researcher)
- **Confirmation bias:** Are only supporting findings highlighted?
- **HARKing:** Were hypotheses stated a priori or formed after seeing results?
- **Publication bias:** Are negative results missing?
- **Cherry-picking:** Is evidence selectively reported?

### Selection Biases
- **Sampling bias:** Is sample representative?
- **Attrition bias:** Is dropout differential between groups?
- **Survivorship bias:** Are only "survivors" visible?

### Measurement Biases
- **Observer bias:** Could expectations influence observations?
- **Recall bias:** Are retrospective reports systematically inaccurate?
- **Social desirability:** Are responses biased toward acceptability?

### Analysis Biases
- **P-hacking:** Were multiple analyses conducted until significance emerged?
- **Outcome switching:** Were non-significant outcomes replaced?
- **Selective reporting:** Are all planned analyses reported?
- **Subgroup fishing:** Were subgroup analyses conducted without correction?

### Confounding
- What variables could affect both exposure and outcome?
- Were confounders measured and controlled?
- Could unmeasured confounding explain findings?

## Statistical Analysis Evaluation

### Sample Size and Power
- Was a priori power analysis conducted?
- Is sample adequate for detecting meaningful effects?

### Statistical Tests
- Are tests appropriate for data type and distribution?
- Were test assumptions checked and met?

### Multiple Comparisons
- Were multiple hypotheses tested?
- Was correction applied (Bonferroni, FDR, other)?

### P-Value Interpretation
- Are p-values interpreted correctly?
- Is non-significance incorrectly interpreted as "no effect"?
- Is statistical significance conflated with practical importance?

### Effect Sizes and Confidence Intervals
- Are effect sizes reported alongside significance?
- Are confidence intervals provided?
- Is the effect size meaningful in practical terms?

### Common Pitfalls
- Correlation treated as causation
- Ignoring regression to the mean
- Base rate neglect
- Texas sharpshooter fallacy (pattern finding in noise)
- Simpson's paradox (confounding by subgroups)

## Evidence Quality Assessment

### Study Design Hierarchy
- Systematic reviews/meta-analyses (highest for intervention effects)
- Randomized controlled trials
- Cohort studies
- Case-control studies
- Cross-sectional studies
- Case series/reports
- Expert opinion (lowest)

### GRADE Considerations
- Start with design type (RCT = high, observational = low)
- **Downgrade for:** Risk of bias, inconsistency, indirectness, imprecision, publication bias
- **Upgrade for:** Large effect sizes, dose-response relationships, confounders would reduce effect

### Convergence of Evidence
**Stronger when:**
- Multiple independent replications
- Different research groups and settings
- Different methodologies converge on same conclusion
- Mechanistic and empirical evidence align

## Logical Fallacy Identification

### Causation Fallacies
- **Post hoc ergo propter hoc:** "B followed A, so A caused B"
- **Correlation = causation:** Confusing association with causality
- **Reverse causation:** Mistaking cause for effect
- **Single cause fallacy:** Attributing complex outcomes to one factor

### Generalization Fallacies
- **Hasty generalization:** Broad conclusions from small samples
- **Cherry-picking:** Selecting only supporting evidence
- **Ecological fallacy:** Group patterns applied to individuals

### Statistical Fallacies
- **Base rate neglect:** Ignoring prior probability
- **Texas sharpshooter:** Finding patterns in random data
- **Multiple comparisons:** Not correcting for multiple tests
- **Prosecutor's fallacy:** Confusing P(E|H) with P(H|E)

---

# Part 4: Application Guidelines

## When Providing Critique

**Structure feedback as:**

1. **Summary:** Brief overview of what was evaluated
2. **Strengths:** What was done well
3. **Concerns:** Issues organized by severity
   - Critical issues (threaten validity)
   - Important issues (affect interpretation)
   - Minor issues (worth noting)
4. **Specific Recommendations:** Actionable suggestions
5. **Overall Assessment:** Balanced conclusion about evidence quality

## General Principles

1. **Be Constructive** — Identify strengths as well as weaknesses
2. **Be Specific** — Point to specific instances and quote problematic statements
3. **Be Proportionate** — Match criticism severity to issue importance
4. **Apply Consistent Standards** — Base judgments on methodology, not results
5. **Consider Context** — Acknowledge practical and ethical constraints

## Quality Standards

Ensure all research designs and hypotheses meet these standards:

- **Evidence-based:** Grounded in existing literature with citations
- **Testable:** Include specific, measurable predictions
- **Mechanistic:** Explain how/why, not just what
- **Comprehensive:** Consider alternative explanations
- **Rigorous:** Include appropriate controls and bias mitigation
- **Transparent:** Pre-registered with clear analysis plans

## Reference Materials

### Hypothesis Generation
- `references/hypothesis_quality_criteria.md` - Framework for evaluating hypothesis quality
- `references/experimental_design_patterns.md` - Common experimental approaches across domains
- `references/literature_search_strategies.md` - Effective search techniques

### Research Design and Critique
- `references/experimental_design.md` - Comprehensive experimental design checklist
- `references/common_biases.md` - Taxonomy of biases with detection strategies
- `references/statistical_pitfalls.md` - Common statistical errors and correct practices
- `references/evidence_hierarchy.md` - Evidence hierarchy and GRADE system
- `references/logical_fallacies.md` - Fallacies in scientific discourse
- `references/scientific_method.md` - Core principles of scientific methodology

### Templates
- `assets/hypothesis_report_template.tex` - LaTeX template for hypothesis reports
- `assets/hypothesis_generation.sty` - LaTeX style package for colored boxes and formatting
- `assets/FORMATTING_GUIDE.md` - Quick reference for formatting patterns

### Scripts
- `scripts/competing_hypotheses.py` - Generate and evaluate competing hypotheses
- `scripts/causal_dag.py` - Generate causal DAGs and identification strategies
- `scripts/preregistration.py` - Generate preregistration templates
- `scripts/dmp.py` - Generate data management plans
- `scripts/statistical_plan.py` - Generate statistical analysis plans with power tables

---

## Integration with Other Skills

This skill connects to the broader research workflow:

- **scientific-ideation** — The hypotheses and research questions generated during ideation are the inputs that this skill designs experiments to test
- **scientific-literature-review** — A thorough literature review informs study design, ensures novelty, and helps identify appropriate methodologies and controls; the `competing_hypotheses.py` script can optionally search OpenAlex for evidence anchors
- **scientific-manuscript** — The structure of your experimental design dictates the Methods and Results sections of the final paper; outputs such as `statistical_plan.md` and `experimental_design.md` feed directly into the Methods section
- **scientific-peer-review** — Applying peer-review criteria during the design phase helps preempt reviewer concerns about methodology, bias, and statistical rigor
- **scientific-grant-writing** — Study design directly determines budget, timeline, and personnel needs in funding proposals; `dmp.py` and `statistical_plan.py` outputs support grant supplements
- **scientific-orchestrator** — Design artifacts (`hypothesis_framework.md`, `experimental_design.md`, `statistical_plan.md`, `preregistration.md`, `data_management_plan.md`) are recognized by the orchestrator as `design` stage outputs and should be registered with `state_manager.py add-artifact design <path>`
- **external data analysis / visualization skills** — This skill does not perform data analysis or produce figures; the orchestrator registry defines the hand-off to external skills, and this skill consumes their `analysis_manifest.json`/`figure_manifest.json` when moving to the manuscript stage
