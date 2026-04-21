---
name: scientific-illustration
description: "Create publication-quality scientific diagrams with auto-detected backend (API, Graphviz, or Spec). Supports flowcharts, neural network architectures, biological pathways, and system diagrams. Three execution modes: LLM Native, External API, and Local Tools."
allowed-tools: [Read, Write, Edit, Bash]
---

# Scientific Illustration

## Overview

Scientific schematics and diagrams transform complex concepts into clear visual representations for publication. **This skill uses an auto-detected backend to generate diagrams: External API (if configured), Local Graphviz (if installed), or a Spec JSON fallback.**

**Three Execution Modes (Auto-Selected):**

This skill adapts to your environment automatically. The script detects the best available backend in this priority:

1. **External API** — If `config/ai_models.json` + API key are configured, uses the configured image generation model
2. **Local Graphviz** — If graphviz is installed, generates structured diagrams (flowcharts, hierarchies, networks, trees, block diagrams)
3. **Spec Fallback** — If nothing is available, generates a task specification JSON that you (the LLM) or a human can use to create the image

**How it works:**
- Describe your diagram in natural language
- The script auto-detects the best backend and generates the output
- For API mode: calls the configured image generation model
- For Graphviz mode: creates structured DOT diagrams rendered to PNG
- For Spec mode: generates a task specification JSON with optimized prompt and quality guidelines

**Quality Thresholds by Document Type:**
| Document Type | Threshold | Description |
|---------------|-----------|-------------|
| journal | 8.5/10 | Nature, Science, peer-reviewed journals |
| conference | 8.0/10 | Conference papers |
| thesis | 8.0/10 | Dissertations, theses |
| grant | 8.0/10 | Grant proposals |
| preprint | 7.5/10 | arXiv, bioRxiv, etc. |
| report | 7.5/10 | Technical reports |
| poster | 7.0/10 | Academic posters |
| presentation | 6.5/10 | Slides, talks |
| default | 7.5/10 | General purpose |

**Simply describe what you want, and the best available backend creates it.** All diagrams are stored in the figures/ subfolder and referenced in papers/posters.

## Execution Modes

The script selects the best backend automatically. **Priority order:**

1. **External API** — If `config/ai_models.json` + API key are configured
2. **Local Graphviz** — If graphviz is installed (structured diagrams only)
3. **Spec Fallback** — Generates a task specification JSON for manual processing

**As the calling LLM, follow this decision flow:**

```
Is external API configured (ai_models.json + env var)?
  YES → Run the script, it will use the API backend automatically
  NO  → Do you have image generation capabilities?
          YES → Use LLM Native mode (generate directly, see below)
          NO  → Run the script, it will use Graphviz or Spec fallback
```

### Mode 1: External API (Requires Configuration)

The script auto-detects API configuration and uses the configured image generation model. This is the **recommended first choice** when available.

**Requirements:**
1. `scripts/config/ai_models.json` is configured with your provider
2. The corresponding API key environment variable is set

```bash
python scripts/generate_schematic.py "diagram description" -o output.png --doc-type journal
```

### Mode 2: LLM Native (Zero Configuration)

**Use this mode only when no external API is configured AND you (the calling LLM) have image generation capabilities.**

Generate the diagram directly using your own image generation ability, then save to the output path.

**Optimized Prompt Template:**
```
Create a publication-quality scientific diagram with these requirements:

VISUAL QUALITY:
- Clean white or light background (no textures or gradients)
- High contrast for readability and printing
- Professional, publication-ready appearance
- Sharp, clear lines and text
- Adequate spacing between elements

TYPOGRAPHY:
- Clear, readable sans-serif fonts, minimum 10pt
- Consistent font sizes throughout
- All text horizontal and readable
- No overlapping text

SCIENTIFIC STANDARDS:
- Accurate representation of concepts
- Clear labels for all components
- Standard scientific notation and symbols
- Include units where applicable

ACCESSIBILITY:
- Colorblind-friendly color palette (Okabe-Ito colors)
- High contrast between elements
- Redundant encoding (shapes + colors)
- Works well in grayscale

LAYOUT:
- Logical flow (left-to-right or top-to-bottom)
- Clear visual hierarchy
- Balanced composition
- No figure numbers or captions inside the image

USER REQUEST: {your diagram description}
Document type: {journal|conference|poster|etc.}
Quality threshold: {8.5|8.0|7.0|etc.}/10
```

**Self-Review Criteria (if you support vision):**
Score your generated image 0-10 on:
1. Scientific Accuracy (0-2)
2. Clarity and Readability (0-2)
3. Label Quality (0-2)
4. Layout and Composition (0-2)
5. Professional Appearance (0-2)

If score < threshold for the document type, regenerate with improvements.

### Mode 3: Local Graphviz (Zero Configuration)

If no API is configured but graphviz is installed, the script generates structured diagrams using Graphviz DOT language.

**Supported diagram types:** flowcharts, hierarchies, networks, trees, block diagrams

```bash
# Install graphviz first
pip install graphviz
# System package manager: apt install graphviz / brew install graphviz

python scripts/generate_schematic.py "CONSORT flowchart" -o output.png
```

### Mode 4: Spec Fallback (No Dependencies)

If no backend is available, the script generates a `*_spec.json` file containing an optimized prompt and quality guidelines. You (the LLM) or the user can then use this spec to generate the image manually.

```bash
python scripts/generate_schematic.py "diagram description" -o output.png
# Output: output_spec.json — contains optimized prompt for manual generation
```

---

## Quick Start: Generate Any Diagram

Create any scientific diagram by simply describing it. The script auto-detects the best available backend:

```bash
# Generate for journal paper (highest quality threshold: 8.5/10)
python scripts/generate_schematic.py "CONSORT participant flow diagram with 500 screened, 150 excluded, 350 randomized" -o figures/consort.png --doc-type journal

# Generate for presentation (lower threshold: 6.5/10 - faster)
python scripts/generate_schematic.py "Transformer encoder-decoder architecture showing multi-head attention" -o figures/transformer.png --doc-type presentation

# Generate for poster (moderate threshold: 7.0/10)
python scripts/generate_schematic.py "MAPK signaling pathway from EGFR to gene transcription" -o figures/mapk_pathway.png --doc-type poster

# Custom max iterations (max 2)
python scripts/generate_schematic.py "Complex circuit diagram with op-amp, resistors, and capacitors" -o figures/circuit.png --iterations 2 --doc-type journal
```

**What happens behind the scenes:**
1. **Backend Detection**: Script checks for API config, then Graphviz, then falls back to Spec
2. **Generation**: The selected backend generates the diagram (API calls external model, Graphviz renders DOT, Spec writes JSON)
3. **LLM Native Mode**: If you (the LLM) have image generation, use the optimized prompt and generate directly
4. **Output**: PNG image, PPTX slide, or Spec JSON depending on backend

**Backend Selection Benefits:**
- ✅ Zero configuration fallback (Graphviz → Spec)
- ✅ Higher quality standards for journal papers (via thresholds in spec)
- ✅ Faster turnaround for presentations/posters
- ✅ Appropriate quality for each use case
- ✅ LLM Native mode supports direct generation without external APIs

**Output**: Image file, or Spec JSON with optimized prompt and quality guidelines.

### Configuration

Model names, provider endpoint, and API key environment variable are all configurable via `scripts/config/ai_models.json`.

**Default (OpenRouter):**
```bash
export OPENROUTER_API_KEY='your_api_key_here'
```

**Switching to a domestic provider** (e.g., 阿里云 DashScope):
Edit `scripts/config/ai_models.json`:
```json
{
  "provider": "dashscope",
  "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
  "auth_type": "bearer",
  "env_key_name": "DASHSCOPE_API_KEY",
  "image_generation_model": "qwen-vl-max",
  "image_review_model": "qwen-max"
}
```

Then set the corresponding key:
```bash
export DASHSCOPE_API_KEY='your_key_here'
```

Supported domestic providers include: 阿里云 DashScope (`qwen-vl-max`), 智谱 AI (`glm-4v-plus`), 硅基流动 SiliconFlow, **Kimi (月之暗面) `kimi-k2`**, **MiniMax `minimax-image-01`**, DeepSeek, etc. The JSON file includes example configurations under `_provider_examples`.

**Kimi (Moonshot) example:**
```json
{
  "provider": "moonshot",
  "base_url": "https://api.moonshot.cn/v1",
  "auth_type": "bearer",
  "env_key_name": "MOONSHOT_API_KEY",
  "image_generation_model": "kimi-k2",
  "image_review_model": "kimi-k2"
}
```
Then set:
```bash
export MOONSHOT_API_KEY='your_key_here'
```

**MiniMax example:**
```json
{
  "provider": "minimax",
  "base_url": "https://api.minimax.chat/v1",
  "auth_type": "bearer",
  "env_key_name": "MINIMAX_API_KEY",
  "image_generation_model": "minimax-image-01",
  "image_review_model": "minimax-text-01"
}
```
Then set:
```bash
export MINIMAX_API_KEY='your_key_here'
```

### AI Generation Best Practices

**Effective Prompts for Scientific Diagrams:**

✓ **Good prompts** (specific, detailed):
- "CONSORT flowchart showing participant flow from screening (n=500) through randomization to final analysis"
- "Transformer neural network architecture with encoder stack on left, decoder stack on right, showing multi-head attention and cross-attention connections"
- "Biological signaling cascade: EGFR receptor → RAS → RAF → MEK → ERK → nucleus, with phosphorylation steps labeled"
- "Block diagram of IoT system: sensors → microcontroller → WiFi module → cloud server → mobile app"

✗ **Avoid vague prompts**:
- "Make a flowchart" (too generic)
- "Neural network" (which type? what components?)
- "Pathway diagram" (which pathway? what molecules?)

**Key elements to include:**
- **Type**: Flowchart, architecture diagram, pathway, circuit, etc.
- **Components**: Specific elements to include
- **Flow/Direction**: How elements connect (left-to-right, top-to-bottom)
- **Labels**: Key annotations or text to include
- **Style**: Any specific visual requirements

**Scientific Quality Guidelines** (automatically applied):
- Clean white/light background
- High contrast for readability
- Clear, readable labels (minimum 10pt)
- Professional typography (sans-serif fonts)
- Colorblind-friendly colors (Okabe-Ito palette)
- Proper spacing to prevent crowding
- Scale bars, legends, axes where appropriate

## When to Use This Skill

This skill should be used when:
- Creating neural network architecture diagrams (Transformers, CNNs, RNNs, etc.)
- Illustrating system architectures and data flow diagrams
- Drawing methodology flowcharts for study design (CONSORT, PRISMA)
- Visualizing algorithm workflows and processing pipelines
- Creating circuit diagrams and electrical schematics
- Depicting biological pathways and molecular interactions
- Generating network topologies and hierarchical structures
- Illustrating conceptual frameworks and theoretical models
- Designing block diagrams for technical papers

## How to Use This Skill

**Simply describe your diagram in natural language.** The script generates it using the best available backend:

```bash
python scripts/generate_schematic.py "your diagram description" -o output.png
```

**That's it!** The backend handles:
- ✓ Layout and composition
- ✓ Labels and annotations
- ✓ Colors and styling
- ✓ Structured diagram generation (Graphviz)
- ✓ Optimized prompt for LLM generation (Spec)
- ✓ Publication-ready output

**Works for all diagram types:**
- Flowcharts (CONSORT, PRISMA, etc.)
- Neural network architectures
- Biological pathways
- Circuit diagrams
- System architectures
- Block diagrams
- Any scientific visualization

**No coding, no templates, no manual drawing required.**

---

# API Backend Mode

## API Iteration Workflow (When External API is Configured)

When using the API backend, the script attempts image generation with retry logic:

### How It Works

```
┌─────────────────────────────────────────────────────┐
│  1. Generate image via configured API               │
│                    ↓                                │
│  2. Success?                                        │
│       YES → DONE!                                   │
│       NO  → Retry with same prompt (up to max)      │
│                    ↓                                │
│  3. Repeat until success OR max iterations          │
└─────────────────────────────────────────────────────┘
```

**Note:** For LLM Native mode, quality review is performed by you (the calling LLM) if you support vision. Use the self-review criteria in the Execution Modes section above.

## Advanced Usage

### Python API

```python
from backends.api import APIBackend
from pathlib import Path

# Initialize API backend (requires API key configured)
backend = APIBackend(Path("scripts"))

# Generate image
results = backend.generate(
    prompt="Transformer architecture diagram",
    output_path=Path("figures/transformer.png"),
    doc_type="journal",
    iterations=2,
    verbose=True
)

# Access results
print(f"Success: {results['success']}")
print(f"Final image: {results.get('final_image')}")
print(f"Backend used: {results.get('mode')}")
```

### Command-Line Options

```bash
# Basic usage (default threshold 7.5/10)
python scripts/generate_schematic.py "diagram description" -o output.png

# Specify document type for appropriate quality threshold
python scripts/generate_schematic.py "diagram" -o out.png --doc-type journal      # 8.5/10
python scripts/generate_schematic.py "diagram" -o out.png --doc-type conference   # 8.0/10
python scripts/generate_schematic.py "diagram" -o out.png --doc-type poster       # 7.0/10
python scripts/generate_schematic.py "diagram" -o out.png --doc-type presentation # 6.5/10

# Custom max iterations (1-2)
python scripts/generate_schematic.py "complex diagram" -o diagram.png --iterations 2

# Verbose output
python scripts/generate_schematic.py "flowchart" -o flow.png -v

# Force specific backend
python scripts/generate_schematic.py "diagram" -o out.png --mode graphviz

# Combine options
python scripts/generate_schematic.py "neural network" -o nn.png --doc-type journal --iterations 2 -v
```

### Prompt Engineering Tips

**1. Be Specific About Layout:**
```
✓ "Flowchart with vertical flow, top to bottom"
✓ "Architecture diagram with encoder on left, decoder on right"
✓ "Circular pathway diagram with clockwise flow"
```

**2. Include Quantitative Details:**
```
✓ "Neural network with input layer (784 nodes), hidden layer (128 nodes), output (10 nodes)"
✓ "Flowchart showing n=500 screened, n=150 excluded, n=350 randomized"
✓ "Circuit with 1kΩ resistor, 10µF capacitor, 5V source"
```

**3. Specify Visual Style:**
```
✓ "Minimalist block diagram with clean lines"
✓ "Detailed biological pathway with protein structures"
✓ "Technical schematic with engineering notation"
```

**4. Request Specific Labels:**
```
✓ "Label all arrows with activation/inhibition"
✓ "Include layer dimensions in each box"
✓ "Show time progression with timestamps"
```

**5. Mention Color Requirements:**
```
✓ "Use colorblind-friendly colors"
✓ "Grayscale-compatible design"
✓ "Color-code by function: blue for input, green for processing, red for output"
```

## AI Generation Examples

### Example 1: CONSORT Flowchart
```bash
python scripts/generate_schematic.py \
  "CONSORT participant flow diagram for randomized controlled trial. \
   Start with 'Assessed for eligibility (n=500)' at top. \
   Show 'Excluded (n=150)' with reasons: age<18 (n=80), declined (n=50), other (n=20). \
   Then 'Randomized (n=350)' splits into two arms: \
   'Treatment group (n=175)' and 'Control group (n=175)'. \
   Each arm shows 'Lost to follow-up' (n=15 and n=10). \
   End with 'Analyzed' (n=160 and n=165). \
   Use blue boxes for process steps, orange for exclusion, green for final analysis." \
  -o figures/consort.png
```

### Example 2: Neural Network Architecture
```bash
python scripts/generate_schematic.py \
  "Transformer encoder-decoder architecture diagram. \
   Left side: Encoder stack with input embedding, positional encoding, \
   multi-head self-attention, add & norm, feed-forward, add & norm. \
   Right side: Decoder stack with output embedding, positional encoding, \
   masked self-attention, add & norm, cross-attention (receiving from encoder), \
   add & norm, feed-forward, add & norm, linear & softmax. \
   Show cross-attention connection from encoder to decoder with dashed line. \
   Use light blue for encoder, light red for decoder. \
   Label all components clearly." \
  -o figures/transformer.png --iterations 2
```

### Example 3: Biological Pathway
```bash
python scripts/generate_schematic.py \
  "MAPK signaling pathway diagram. \
   Start with EGFR receptor at cell membrane (top). \
   Arrow down to RAS (with GTP label). \
   Arrow to RAF kinase. \
   Arrow to MEK kinase. \
   Arrow to ERK kinase. \
   Final arrow to nucleus showing gene transcription. \
   Label each arrow with 'phosphorylation' or 'activation'. \
   Use rounded rectangles for proteins, different colors for each. \
   Include membrane boundary line at top." \
  -o figures/mapk_pathway.png
```

### Example 4: System Architecture
```bash
python scripts/generate_schematic.py \
  "IoT system architecture block diagram. \
   Bottom layer: Sensors (temperature, humidity, motion) in green boxes. \
   Middle layer: Microcontroller (ESP32) in blue box. \
   Connections to WiFi module (orange box) and Display (purple box). \
   Top layer: Cloud server (gray box) connected to mobile app (light blue box). \
   Show data flow arrows between all components. \
   Label connections with protocols: I2C, UART, WiFi, HTTPS." \
  -o figures/iot_architecture.png
```

---

## Command-Line Usage

The main entry point for generating scientific schematics:

```bash
# Basic usage (auto-detects best backend)
python scripts/generate_schematic.py "diagram description" -o output.png

# Force specific backend
python scripts/generate_schematic.py "diagram" -o out.png --mode api
python scripts/generate_schematic.py "diagram" -o out.png --mode graphviz

# Custom iterations (max 2, API mode only)
python scripts/generate_schematic.py "complex diagram" -o diagram.png --iterations 2

# Verbose mode
python scripts/generate_schematic.py "diagram" -o out.png -v
```

**Note:** The script automatically selects the best available backend. For API mode, each iteration attempts regeneration if the first fails. For Graphviz mode, structured diagrams are rendered directly. For Spec mode, a task specification JSON is generated for manual processing.

## Best Practices Summary

### Design Principles

1. **Clarity over complexity** - Simplify, remove unnecessary elements
2. **Consistent styling** - Use templates and style files
3. **Colorblind accessibility** - Use Okabe-Ito palette, redundant encoding
4. **Appropriate typography** - Sans-serif fonts, minimum 7-8 pt
5. **Vector format** - Always use PDF/SVG for publication

### Technical Requirements

1. **Resolution** - Vector preferred, or 300+ DPI for raster
2. **File format** - PDF for LaTeX, SVG for web, PNG as fallback
3. **Color space** - RGB for digital, CMYK for print (convert if needed)
4. **Line weights** - Minimum 0.5 pt, typical 1-2 pt
5. **Text size** - 7-8 pt minimum at final size

### Integration Guidelines

1. **Include in LaTeX** - Use `\includegraphics{}` for generated images
2. **Caption thoroughly** - Describe all elements and abbreviations
3. **Reference in text** - Explain diagram in narrative flow
4. **Maintain consistency** - Same style across all figures in paper
5. **Version control** - Keep prompts and generated images in repository

## Troubleshooting Common Issues

### AI Generation Issues

**Problem**: Overlapping text or elements
- **Solution**: Make your prompt more specific about layout and spacing requirements
- **Solution**: Increase iterations: `--iterations 2` for better refinement (API mode only)

**Problem**: Elements not connecting properly
- **Solution**: Make your prompt more specific about connections and layout
- **Solution**: Use directional keywords like "left-to-right", "top-to-bottom", "arrow from A to B"

### Image Quality Issues

**Problem**: Export quality poor
- **Solution**: Use `--doc-type journal` for higher quality thresholds
- **Solution**: Increase iterations: `--iterations 2` for better refinement (API mode only)
- **Solution**: If using Graphviz backend, ensure prompt describes a structured diagram

**Problem**: Generated image does not match expectations
- **Solution**: Make your prompt more specific about components, labels, and visual style
- **Solution**: Include quantitative details (node counts, dimensions, values)
- **Solution**: Specify color requirements explicitly in the prompt

### Backend Issues

**Problem**: "No image generation backend available" (Spec mode output)
- **Solution**: Set up an external API key (see Configuration section above)
- **Solution**: Install Graphviz for local structured diagrams: `pip install graphviz` + system package
- **Solution**: If you are the calling LLM with image generation capabilities, use the optimized prompt in the generated `_spec.json` file to create the image directly

**Problem**: Graphviz backend produces overly simple diagrams
- **Solution**: Graphviz supports structured diagrams (flowcharts, hierarchies, networks, trees, block diagrams). For complex artistic diagrams, use API backend or LLM Native mode.
- **Solution**: Include more specific node labels and connection descriptions in your prompt

### Accessibility Problems

**Problem**: Colors indistinguishable in grayscale
- **Solution**: Add patterns, shapes, or line styles for redundancy (not just color)
- **Solution**: Increase contrast between adjacent elements
- **Solution**: Test by converting the image to grayscale in an image viewer

**Problem**: Text too small when printed
- **Solution**: Design at final size, use minimum 7-8 pt fonts
- **Solution**: Specify font size requirements in your prompt (e.g., "large labels, minimum 12pt")
- **Solution**: For posters, specify poster-size fonts (24pt+ body, 60pt+ titles)

## Resources and References

### Detailed References

Load these files for comprehensive information on specific topics:

- **`references/diagram_types.md`** - Catalog of scientific diagram types with examples
- **`references/best_practices.md`** - Publication standards and accessibility guidelines

### External Resources

**Python Libraries**
- Schemdraw Documentation: https://schemdraw.readthedocs.io/
- NetworkX Documentation: https://networkx.org/documentation/
- Matplotlib Documentation: https://matplotlib.org/

**Publication Standards**
- Nature Figure Guidelines: https://www.nature.com/nature/for-authors/final-submission
- Science Figure Guidelines: https://www.science.org/content/page/instructions-preparing-initial-manuscript
- CONSORT Diagram: http://www.consort-statement.org/consort-statement/flow-diagram

## Integration with Other Skills

This skill works synergistically with:

- **Scientific Writing** - Diagrams follow figure best practices
- **Scientific Visualization** - Shares color palettes and styling
- **LaTeX Posters** - Generate diagrams for poster presentations
- **Research Grants** - Methodology diagrams for proposals
- **Peer Review** - Evaluate diagram clarity and accessibility

## Quick Reference Checklist

Before submitting diagrams, verify:

### Visual Quality
- [ ] High-quality image format (PNG from AI generation)
- [ ] No overlapping elements (AI handles automatically)
- [ ] Adequate spacing between all components (AI optimizes)
- [ ] Clean, professional alignment
- [ ] All arrows connect properly to intended targets

### Accessibility
- [ ] Colorblind-safe palette (Okabe-Ito) used
- [ ] Works in grayscale (tested with accessibility checker)
- [ ] Sufficient contrast between elements (verified)
- [ ] Redundant encoding where appropriate (shapes + colors)
- [ ] Colorblind simulation passes all checks

### Typography and Readability
- [ ] Text minimum 7-8 pt at final size
- [ ] All elements labeled clearly and completely
- [ ] Consistent font family and sizing
- [ ] No text overlaps or cutoffs
- [ ] Units included where applicable

### Publication Standards
- [ ] Consistent styling with other figures in manuscript
- [ ] Comprehensive caption written with all abbreviations defined
- [ ] Referenced appropriately in manuscript text
- [ ] Meets journal-specific dimension requirements
- [ ] Exported in required format for journal (PDF/EPS/TIFF)

### Quality Verification (Required)
- [ ] Visual inspection: no overlapping elements or text
- [ ] Accessibility check: works in grayscale and colorblind-safe
- [ ] Resolution check: 300+ DPI for print, 150+ DPI for web
- [ ] Typography check: all text readable at final size (min 7-8 pt)
- [ ] Scientific accuracy: all labels correct, concepts properly represented

### Documentation and Version Control
- [ ] Source files (.tex, .py) saved for future revision
- [ ] Quality reports archived in `quality_reports/` directory
- [ ] Configuration parameters documented (colors, spacing, sizes)
- [ ] Git commit includes source, output, and quality reports
- [ ] README or comments explain how to regenerate figure

### Final Integration Check
- [ ] Figure displays correctly in compiled manuscript
- [ ] Cross-references work (`\ref{}` points to correct figure)
- [ ] Figure number matches text citations
- [ ] Caption appears on correct page relative to figure
- [ ] No compilation warnings or errors related to figure

## Environment Setup

### For API Backend

```bash
# Default: OpenRouter
export OPENROUTER_API_KEY='your_api_key_here'

# For domestic providers, set the key matching config/ai_models.json:
# export DASHSCOPE_API_KEY='your_key_here'
# export ZHIPU_API_KEY='your_key_here'
# export SILICONFLOW_API_KEY='your_key_here'
# export MOONSHOT_API_KEY='your_key_here'
# export MINIMAX_API_KEY='your_key_here'
```

Provider, model names, and API key environment variable are all configured in `scripts/config/ai_models.json`.

### For Local Graphviz Backend (No API Key Needed)

```bash
pip install graphviz
# Also install system graphviz:
# Ubuntu/Debian: sudo apt-get install graphviz
# macOS: brew install graphviz
# Windows: choco install graphviz
```

### For LLM Native Mode (Zero Configuration)

No setup required. The calling LLM uses its own image generation capabilities directly.

### For Spec Fallback Mode (Zero Configuration)

No setup required. The script generates a task specification JSON when no other backend is available.

## Getting Started

**Simplest possible usage:**
```bash
python scripts/generate_schematic.py "your diagram description" -o output.png
```

---

Use this skill to create clear, accessible, publication-quality diagrams that effectively communicate complex scientific concepts. The AI-powered workflow with iterative refinement ensures diagrams meet professional standards.


