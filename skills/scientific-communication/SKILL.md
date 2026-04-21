---
name: scientific-communication
description: "Create scientific presentations, conference posters, and research dissemination materials. Build slide decks (PDF/PowerPoint), design LaTeX research posters, and transform papers into interactive websites and presentation videos. Includes AI-powered visual generation, formatting templates, and publication-ready output workflows."
allowed-tools: [Read, Write, Edit, Bash]
---

# Scientific Communication

## Overview

Scientific communication transforms research into accessible, engaging formats for diverse audiences. This skill covers three core outputs:

1. **Presentation Slides** — Conference talks, seminars, thesis defenses, and grant pitches in PDF or PowerPoint formats
2. **Research Posters** — Professional LaTeX posters for conferences and symposiums
3. **Research Dissemination** — Interactive websites, videos, and promotional materials from existing papers

**Critical Design Philosophy**: All scientific communication should be visually engaging and research-backed. Avoid dry, text-heavy formats. Combine compelling visuals, minimal text, and clear narrative arcs.

## When to Use This Skill

This skill should be used when:
- Preparing conference presentations, seminars, or thesis defenses
- Designing research posters for conferences or poster sessions
- Creating grant pitch presentations
- Converting papers into websites, videos, or promotional materials
- Generating video abstracts or online talks
- Building explorable academic homepages for preprints or publications
- Preparing journal club or teaching presentations

---

# Part 1: Presentation Slides

## Design Principles

**Key Focus**: Oral presentations for conferences, seminars, defenses, and professional talks.

**CRITICAL DESIGN PHILOSOPHY**: Scientific presentations should be VISUALLY ENGAGING and RESEARCH-BACKED. Avoid dry, text-heavy slides at all costs. Great scientific presentations combine:
- **Compelling visuals**: High-quality figures, images, diagrams (not just bullet points)
- **Research context**: Proper citations establishing credibility
- **Minimal text**: Bullet points as prompts, YOU provide the explanation verbally
- **Professional design**: Modern color schemes, strong visual hierarchy, generous white space
- **Story-driven**: Clear narrative arc, not just data dumps

**Remember**: Boring presentations = forgotten science. Make your slides visually memorable while maintaining scientific rigor through proper citations.

## Execution Modes

The `generate_slide_image.py` script automatically selects the best available backend in this priority:

1. **External API** — If `config/ai_models.json` + API key are configured
2. **Local PPTX** — If `python-pptx` is installed (generates `.pptx` files)
3. **Spec Fallback** — If nothing is available, generates a task specification JSON

**As the calling LLM, follow this decision flow:**

```
Is external API configured (ai_models.json + env var)?
  YES → Run the script, it will use the API backend automatically
  NO  → Do you have image generation capabilities?
          YES → Use LLM Native mode (generate directly, see below)
          NO  → Run the script, it will use PPTX or Spec fallback
```

### Mode 1: External API (Requires Configuration)

The script auto-detects API configuration and uses the configured image generation model. This is the **recommended first choice** when available.

**Requirements:**
1. `scripts/config/ai_models.json` is configured with your provider
2. The corresponding API key environment variable is set

```bash
python scripts/generate_slide_image.py "slide description" -o output.png
```

### Mode 2: LLM Native (Zero Configuration)

**Use this mode only when no external API is configured AND you (the calling LLM) have image generation capabilities.**

Generate slides directly using your own image generation ability, then save images to the output path.

**Optimized Prompt Template:**
```
Create a professional presentation slide (16:9) with these requirements:

LAYOUT:
- Clean, modern design with clear visual hierarchy
- Title at top, content below
- Generous margins (at least 5% on all sides)
- Balanced composition with intentional white space

TYPOGRAPHY:
- LARGE, bold title text, easily readable from distance
- Clear, sans-serif fonts throughout
- High contrast text (dark on light or light on dark)
- Bullet points or key phrases, NOT paragraphs
- Maximum 5-6 lines of text content

VISUAL ELEMENTS:
- Use generic, simple images and icons
- Minimal extra elements, no decorative borders
- Consistent color scheme (2-3 main colors)

PROFESSIONAL MINIMALISM:
- Less is more: favor empty space
- No unnecessary decorations or gradients
- Clean lines and simple shapes

USER REQUEST: {your slide description}
```

### Mode 3: Local PPTX (Zero Configuration)

If no API is configured but `python-pptx` is installed, the script generates structured `.pptx` slides.

```bash
pip install python-pptx
python scripts/generate_slide_image.py "slide description" -o output.pptx
```

### Mode 4: Spec Fallback (No Dependencies)

If no backend is available, the script generates a `*_spec.json` file containing an optimized prompt and quality guidelines. You (the LLM) or the user can then use this spec to generate the image manually.

```bash
python scripts/generate_slide_image.py "slide description" -o output.png
# Generates output_spec.json with optimized prompt for manual generation
```

---

## Slide Generation Workflows

### Workflow 1: PDF Slides (Recommended)

Generate each slide as a complete image, then combine into a PDF. This produces the most visually stunning results.

**Step 1: Plan Each Slide**

Create a detailed plan for your presentation before generating:

```markdown
# Presentation Plan

## Slide 1: Title Slide
- Title: "Machine Learning: From Theory to Practice"
- Subtitle: "AI Conference 2025"
- Speaker: Dr. Jane Smith
- Visual: Modern abstract background

## Slide 2: Introduction
- Title: "Why Machine Learning Matters"
- Key points: Industry adoption, breakthrough applications
- Visual: Icons showing different applications

## Slide 3: Results
- Title: "Model Performance"
- Key findings: 95% accuracy, 12% improvement over baseline
- Visual: Attached accuracy chart from figures/
```

**Step 2: Generate Each Slide**

Use the `generate_slide_image.py` script to create each slide. The script auto-detects the best available backend (API, PPTX, or Spec).

**CRITICAL: Formatting Consistency Protocol**

1. **Define a Formatting Goal** at the start and include it in EVERY prompt:
   - Color scheme (e.g., "dark blue background, white text, gold accents")
   - Typography style (e.g., "bold sans-serif titles, clean body text")
   - Visual style (e.g., "minimal, professional, generous margins")

2. **Include citations directly in the prompt** for slides that reference research

3. **Reference existing figures/data for results slides** (CRITICAL):
   - When creating results slides, ALWAYS check for existing figures in the working directory
   - Include figure descriptions directly in the prompt text (e.g., "Present the accuracy chart showing 95% accuracy")

**Example:**
```bash
# Title slide (first slide - establishes the style)
python scripts/generate_slide_image.py "Title slide: 'Machine Learning: From Theory to Practice'. Subtitle: 'AI Conference 2025'. Speaker: Dr. Jane Smith. FORMATTING GOAL: Dark blue background (#1a237e), white text, gold accents (#ffc107), minimal design, sans-serif fonts, generous margins." -o slides/01_title.png

# Content slide with citations
python scripts/generate_slide_image.py "Slide titled 'Why Machine Learning Matters'. Three key points with icons. CITATIONS: Include at bottom: (LeCun et al., 2015; Goodfellow et al., 2016). FORMATTING GOAL: Dark blue background, white text, gold accents." -o slides/02_intro.png

# Results slide - describe the figure in the prompt
python scripts/generate_slide_image.py "Slide titled 'Model Performance Results'. Present an accuracy chart showing 95% accuracy, outperforming baseline by 12%. FORMATTING GOAL: Dark blue background, white text, gold accents." -o slides/03_results.png
```

**Step 3: Combine to PDF**

```bash
python scripts/slides_to_pdf.py slides/*.png -o presentation.pdf
```

### Workflow 2: PowerPoint with Generated Visuals

When creating PowerPoint presentations, generate images and figures for each slide, then add text separately.

**How it works:**
1. **Plan the deck**: Create content plan for each slide
2. **Generate visuals**: Use `generate_slide_image.py --visual-only` to create images for slides
3. **Build PPTX**: Use PPTX creation tools to build slides with generated visuals and separate text

**Generate Visuals:**
```bash
# Generate a figure for the introduction slide
python scripts/generate_slide_image.py "Professional illustration showing machine learning applications. Modern flat design, colorful icons on white background." -o figures/ml_applications.png --visual-only

# Generate a diagram for the methods slide
python scripts/generate_slide_image.py "Neural network architecture diagram. Clean, technical style with node connections. Blue and gray color scheme." -o figures/neural_network.png --visual-only
```

## Presentation Structure Guidelines

**Conference Presentation (10-15 minutes):**
- Title slide
- 1-2 background/context slides
- 1 methods slide (high-level)
- 3-4 results slides (the core story)
- 1 discussion/implications slide
- 1 conclusion/future work slide
- Acknowledgments (optional)

**Seminar (45-60 minutes):**
- More background and motivation
- Detailed methods
- Comprehensive results
- Broader discussion and future directions
- Time for questions

**Thesis Defense:**
- Comprehensive background
- Detailed methods
- Full results
- Critical discussion of limitations
- Clear contributions and future work

---

# Part 2: Research Posters

## Overview

Research posters are a critical medium for scientific communication at conferences, symposia, and academic events. This section provides guidance for creating professional, visually appealing research posters using LaTeX packages (beamerposter, tikzposter, baposter).

## When to Use Posters

- Creating research posters for conferences or poster sessions
- Designing academic posters for university events or thesis defenses
- Converting scientific papers into poster format
- Preparing visual summaries of research for public engagement

## AI-Powered Visual Element Generation

**STANDARD WORKFLOW: Generate ALL major visual elements using AI before creating the LaTeX poster.**

This is the recommended approach:
1. Plan all visual elements needed (title, intro, methods, results, conclusions)
2. Generate each element using scientific-illustration skill (auto-detects best backend)
3. Assemble generated images in the LaTeX template
4. Add text content around the visuals

**Target: 60-70% of poster area should be AI-generated visuals, 30-40% text.**

## Critical: Preventing Content Overflow

**⚠️ POSTERS MUST NOT HAVE TEXT OR CONTENT CUT OFF AT EDGES.**

### Prevention Rules

**1. Limit Content Sections (MAXIMUM 5-6 sections for A0):**
- Title/Header
- Introduction/Problem
- Methods
- Results (1-2 key findings)
- Conclusions

**2. Set Safe Margins in LaTeX:**
```latex
% tikzposter - add generous margins
\documentclass[25pt, a0paper, portrait, margin=25mm]{tikzposter}

% baposter - ensure content doesn't touch edges
\begin{poster}{
  columns=3,
  colspacing=2em,
  headerheight=0.1\textheight
}
```

**3. Figure Sizing - Never 100% Width:**
```latex
\includegraphics[width=0.85\linewidth]{figure.png}  % NOT 1.0\linewidth
```

**4. Word Count Limits:**
- **A0 poster**: 300-800 words MAXIMUM
- **Per section**: 50-100 words maximum
- **If you have more content**: Cut it or make a handout

## Critical: Poster-Size Font Requirements

**⚠️ ALL text within AI-generated visualizations MUST be poster-readable.**

When generating graphics for posters, include font size specifications in EVERY prompt. Poster graphics are viewed from 4-6 feet away, so text must be LARGE.

**MANDATORY prompt requirements for EVERY poster graphic:**

```
POSTER FORMAT REQUIREMENTS (STRICTLY ENFORCE):
- ABSOLUTE MAXIMUM 3-4 elements per graphic (3 is ideal)
- ABSOLUTE MAXIMUM 10 words total in the entire graphic
- ALL text GIANT BOLD (80pt+ for labels, 120pt+ for key numbers)
- High contrast ONLY (dark on white OR white on dark)
- MANDATORY 50% white space minimum
- Thick lines only (5px+ minimum), large icons (200px+ minimum)
- ONE SINGLE MESSAGE per graphic
```

**Font size reference for poster prompts:**
| Element | Minimum Size | Prompt Keywords |
|---------|--------------|-----------------|
| Main numbers/metrics | 72pt+ | "huge", "giant", "poster-size" |
| Section titles | 60pt+ | "large bold", "prominent" |
| Labels/captions | 36pt+ | "readable from 6 feet" |
| Body text | 24pt+ | "poster-readable", "large text" |

## Poster Best Practices

1. **Clarity over complexity** — Simplify, remove unnecessary elements
2. **Consistent styling** — Use templates and style files
3. **Colorblind accessibility** — Use Okabe-Ito palette, redundant encoding
4. **Appropriate typography** — Sans-serif fonts, minimum 24pt body text
5. **Vector format** — Use PDF for output
6. **Test readability** — Print test page, verify text readability from 3-6 feet

---

# Part 3: Research Dissemination (Paper2All)

## Overview

Transform academic papers into multiple promotional and presentation formats using the Paper2All autonomous pipeline. The system converts research papers (LaTeX or PDF) into three primary outputs:

1. **Paper2Web**: Interactive, explorable academic homepages
2. **Paper2Video**: Professional presentation videos with narration
3. **Paper2Poster**: Print-ready conference posters with professional layouts

## When to Use This Pipeline

Use this pipeline when:
- Creating conference materials (posters, videos, companion websites)
- Promoting research by converting papers into accessible web formats
- Generating video abstracts or full presentation videos
- Enhancing preprints with interactive homepages
- Batch processing promotional materials for multiple papers

## Quick Start

### Prerequisites

```bash
# Install Paper2All
git clone https://github.com/YuhangChen1/Paper2All.git
cd Paper2All
conda create -n paper2all python=3.11
conda activate paper2all
pip install -r requirements.txt
```

Configure API keys in `.env`:
```
OPENAI_API_KEY=your_openai_api_key_here
```

### Basic Usage

**Generate All Components** (website + poster + video):
```bash
python pipeline_all.py \
  --input-dir "path/to/paper" \
  --output-dir "path/to/output" \
  --model-choice 1
```

**Generate Website Only**:
```bash
python pipeline_all.py \
  --input-dir "path/to/paper" \
  --output-dir "path/to/output" \
  --model-choice 1 \
  --generate-website
```

**Generate Poster with Custom Size**:
```bash
python pipeline_all.py \
  --input-dir "path/to/paper" \
  --output-dir "path/to/output" \
  --model-choice 1 \
  --generate-poster \
  --poster-width-inches 60 \
  --poster-height-inches 40
```

**Generate Video**:
```bash
python pipeline_light.py \
  --model_name_t gpt-4.1 \
  --model_name_v gpt-4.1 \
  --result_dir "path/to/output" \
  --paper_latex_root "path/to/paper"
```

## Workflow Decision Tree

```
Need promotional materials for paper?
│
├─ Need permanent online presence?
│  └─→ Generate Paper2Web
│
├─ Need physical conference materials?
│  ├─→ Poster session? → Generate Paper2Poster
│  └─→ Oral presentation? → Generate Paper2Video
│
├─ Need video content?
│  ├─→ Journal video abstract? → Paper2Video (5-10 min)
│  ├─→ Conference talk? → Paper2Video (15-20 min)
│  └─→ Social media? → Paper2Video (1-3 min)
│
└─ Need complete package?
   └─→ Generate all three components
```

## Input Requirements

### Supported Input Formats

**1. LaTeX Source** (Recommended):
```
paper_directory/
├── main.tex              # Main paper file
├── sections/             # Optional: split sections
├── figures/              # All figure files
├── tables/               # Table files
└── bibliography.bib      # References
```

**2. PDF**:
- High-quality PDF with embedded fonts
- Selectable text (not scanned images)
- High-resolution figures (300+ DPI preferred)

## Best Practices

### Input Preparation
1. **Use LaTeX when possible**: Provides best content extraction
2. **Organize files properly**: Keep all assets in paper directory
3. **High-quality figures**: Use vector formats or high-resolution rasters

### Component Priority (for tight deadlines)
1. **Website** (fastest, ~15-30 min)
2. **Poster** (moderate, ~10-20 min)
3. **Video** (slowest, ~20-60 min)

### Quality Assurance
- **Website**: Test on multiple devices, verify links, check figure quality
- **Poster**: Print test page, verify readability from 3-6 feet
- **Video**: Watch entire video, verify audio sync

---

# Part 4: Integration with Other Skills

This skill works synergistically with:
- **scientific-illustration** — Generate diagrams, schematics, and visual elements for slides and posters
- **scientific-visualization** — Create data figures and plots to include in presentations
- **scientific-manuscript** — Extract content, figures, and citations from written papers
- **scientific-grant-writing** — Adapt grant proposals into pitch presentations

---

# Part 5: Resources and References

### Slides
- `references/slide_design_principles.md` — Slide design principles and templates
- `references/presentation_structure.md` — Presentation structure guides
- `scripts/generate_slide_image.py` — Slide generation (auto-detects backend: API / PPTX / Spec)
- `scripts/slides_to_pdf.py` — Combine slides into PDF

### Posters
- `assets/beamerposter_template.tex` — LaTeX poster template
- `assets/baposter_template.tex` — baposter LaTeX template
- `assets/tikzposter_template.tex` — tikzposter LaTeX template
- `references/latex_poster_packages.md` — LaTeX poster packages guide
- `references/poster_design_principles.md` — Poster design best practices

### Paper2All
- `references/paper2web.md` — Detailed Paper2Web documentation
- `references/paper2video.md` — Paper2Video guide
- `references/paper2poster.md` — Paper2Poster documentation
- `references/installation.md` — Complete installation guide
- `references/usage_examples.md` — Real-world examples

### External Resources
- Paper2All GitHub: https://github.com/YuhangChen1/Paper2All
- Nature Figure Guidelines: https://www.nature.com/nature/for-authors/final-submission
- Science Figure Guidelines: https://www.science.org/content/page/instructions-preparing-initial-manuscript
