---
name: scientific-publishing-ethics
description: "Ensure publishing compliance and research integrity. Generate venue-specific AI disclosure statements, select appropriate reporting guidelines (CONSORT, STROBE, PRISMA, etc.), and cross-check citations for fabrication or metadata mismatches using free public APIs."
allowed-tools: [Read, Write, Edit, Bash]
---

# Scientific Publishing Ethics

## Overview

Publishing ethics and compliance sit at the boundary between manuscript completion and submission. This skill provides lightweight, automatable quality gates for three high-risk areas:

1. **AI Disclosure** — Generate publisher- and funder-specific statements documenting generative AI use in writing, editing, or analysis.
2. **Reporting Guideline Selection** — Recommend the correct EQUATOR-style checklist (CONSORT, STROBE, PRISMA, etc.) based on study type.
3. **Citation Integrity Check** — Cross-verify DOIs and reference metadata against CrossRef/OpenAlex to detect fabrication, hallucination, or copy-paste errors.

All scripts use free public APIs when available and degrade to conservatively worded templates or spec reports when a venue is unknown or the network is unavailable.

## When to Use This Skill

Use this skill when:
- Preparing a manuscript or grant proposal for submission.
- Journal or funder instructions require disclosure of AI assistance.
- You need to identify the correct reporting guideline for your study design.
- You want to verify that every cited source exists and matches the in-text claim.
- Acting as a pre-submission quality gate before invoking the orchestrator's final review.

---

# Part 1: AI Disclosure Statement

## Workflow

### Step 1: Identify the Venue and Funder

Determine the target journal, publisher, or conference and any relevant funding agency. Examples:

- `Nature Medicine`
- `Science`
- `Cell`
- `PNAS`
- `IEEE Transactions`
- `NIH`
- `NSF`
- `ERC`
- `Wellcome Trust`
- `NSFC`

### Step 2: List AI Tools and Their Uses

For each generative AI tool, record:

- Tool name and version/model (e.g., `ChatGPT-4`, `Claude 3`, `DeepL Write`).
- Specific use (e.g., `language editing`, `code generation`, `brainstorming`, `figure caption drafting`).

### Step 3: Generate the Disclosure

```bash
python scripts/ai_disclosure.py \
  --venue "Nature Medicine" \
  --funder "NIH" \
  --tools ChatGPT-4 Claude-3 \
  --usages "language editing" "brainstorming" \
  --output ai_disclosure_statement.md
```

The script matches the venue against a local policy index and emits a Markdown file with:

- YAML frontmatter (`title`, `stage`, `generated_by`, `date`, `venue`, `funder`, `ai_tools`).
- Publisher-specific guidance (disclosure requirement, figure policy, policy URL).
- A suggested disclosure paragraph.
- A funder-specific paragraph when a funder is recognized.
- A compliance checklist.

### Step 4: Review and Edit

Always review the generated statement against the latest publisher/funder instructions before submission. AI policies change frequently.

## Example Output

```markdown
---
title: "AI Usage Disclosure Statement"
stage: ethics
generated_by: "scientific-publishing-ethics"
date: "2026-07-02"
version: "1.0"
status: draft
venue: "Nature Medicine"
funder: "NIH"
ai_tools: ["ChatGPT-4", "Claude-3"]
---

# AI Usage Disclosure Statement

## Suggested Disclosure Text

During the preparation of this work, the author(s) used ChatGPT-4 and Claude-3 for language editing and brainstorming. After using these tools, the author(s) reviewed and edited the content as needed and take full responsibility for the content of the publication.
```

## Prompt Template

```
Generate an AI disclosure statement for a manuscript submitted to [VENUE].
AI tools used: [TOOL NAMES].
Purposes: [PURPOSES].
Funder (if any): [FUNDER].

Requirements:
- Follow the venue's specific AI policy if known.
- Do not list AI as an author.
- Include tool names and how they were used.
- Note that authors take full responsibility for the content.
```

---

# Part 2: Reporting Guideline Selection

## Workflow

### Step 1: Identify the Study Type

Map your study to one or more of these common types:

| Study type | Primary guideline |
|------------|-------------------|
| Randomized controlled trial | CONSORT |
| Observational study (cohort, case-control, cross-sectional) | STROBE |
| Systematic review / meta-analysis | PRISMA |
| Diagnostic accuracy study | STARD |
| Case report / case series | CARE |
| Animal in vivo study | ARRIVE |
| Qualitative study | SRQR / COREQ |
| Prediction model (prognostic/diagnostic) | TRIPOD |
| Economic evaluation | CHEERS |
| Clinical practice guideline | AGREE |

### Step 2: Generate the Checklist Recommendation

```bash
python scripts/reporting_guideline_selector.py \
  --study-type "randomized controlled trial" \
  --output reporting_guideline_checklist.md
```

The script outputs:

- YAML frontmatter (`title`, `stage`, `generated_by`, `date`, `study_type`, `recommended_guidelines`).
- Recommended guideline(s) with official URLs and checklist links.
- Cross-cutting reporting items.
- Next-step instructions.

## Prompt Template

```
What reporting guideline(s) should I follow for a [STUDY TYPE]?
Provide the guideline name, official URL, checklist URL, and a short list of cross-cutting items I must report regardless of the primary guideline.
```

---

# Part 3: Citation Integrity Check

## Workflow

### Step 1: Prepare the Manuscript

Ensure all citations use DOIs where possible. The script extracts DOIs with the pattern `10.xxxx/...`.

### Step 2: Run the Check

```bash
python scripts/citation_fabrication_check.py \
  manuscript.md \
  --output citation_integrity_report.md
```

The script:

1. Extracts all DOIs from the file.
2. Verifies each DOI against CrossRef.
3. Falls back to OpenAlex if CrossRef fails.
4. Compares retrieved metadata (title, authors, year) to the surrounding text.
5. Flags references without DOIs for manual review.
6. Outputs a Markdown report with frontmatter.

### Step 3: Fix Failed Citations

For each failed or mismatched citation:

- Replace the DOI with the correct one.
- Remove or correct fabricated references.
- Verify non-DOI references manually.

## Dealing with Network Failures

If the script cannot reach CrossRef or OpenAlex, it generates an offline manual-review template instead of crashing. Use this template to audit citations by hand.

## Prompt Template

```
Check the citations in [FILE] for fabrication or metadata errors.
Extract DOIs, verify them against CrossRef/OpenAlex, and report:
- DOIs that do not resolve.
- Mismatches between in-text year/title and the source metadata.
- References without DOIs that need manual verification.
Output a Markdown report with YAML frontmatter.
```

---

# Part 4: Integration with Other Skills

- **scientific-manuscript** — Run the citation integrity check after the manuscript is drafted and before generating the cover letter.
- **scientific-grant-writing** — Use `ai_disclosure.py --funder` to satisfy agency-specific AI disclosure requirements in proposals.
- **scientific-peer-review** — Use the citation integrity checker to validate claims when preparing a structured review.
- **scientific-orchestrator** — This skill is intended to be registered as an optional pre-submission quality gate in a later phase.

---

# Part 5: Bundled Resources

## Scripts

- `scripts/ai_disclosure.py` — Generate AI disclosure statements.
- `scripts/reporting_guideline_selector.py` — Recommend reporting guidelines.
- `scripts/citation_fabrication_check.py` — Verify citation integrity.

## References

- `references/ai_policy_index.json` — Publisher/funder AI policy snippets.
- `references/reporting_guidelines.json` — Reporting guideline index by study type.

## External Resources

- CrossRef: https://www.crossref.org/
- OpenAlex: https://openalex.org/
- EQUATOR Network: https://www.equator-network.org/
- COPE Core Practices: https://publicationethics.org/core-practices
- ICMJE Recommendations: http://www.icmje.org/recommendations/
