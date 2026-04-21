# Scientific Schematics - Quick Reference

**How it works:** Describe your diagram → the script auto-detects the best backend and generates it

## Setup (One-Time)

### Option A: External API (highest quality)

```bash
# Get API key from https://openrouter.ai/keys
export OPENROUTER_API_KEY='sk-or-v1-your_key_here'

# Add to shell profile for persistence
echo 'export OPENROUTER_API_KEY="sk-or-v1-your_key"' >> ~/.bashrc  # or ~/.zshrc
```

### Option B: Local Graphviz (no API key)

```bash
pip install graphviz
# Ubuntu/Debian: sudo apt-get install graphviz
# macOS: brew install graphviz
```

### Option C: Spec Fallback (no dependencies)

No setup needed. Generates a JSON spec file for manual generation.

## Basic Usage

```bash
# Describe your diagram, the script creates it using the best available backend
python scripts/generate_schematic.py "your diagram description" -o output.png
```

## Common Examples

### CONSORT Flowchart
```bash
python scripts/generate_schematic.py \
  "CONSORT flow: screened n=500, excluded n=150, randomized n=350" \
  -o consort.png
```

### Neural Network
```bash
python scripts/generate_schematic.py \
  "Transformer architecture with encoder and decoder stacks" \
  -o transformer.png
```

### Biological Pathway
```bash
python scripts/generate_schematic.py \
  "MAPK pathway: EGFR → RAS → RAF → MEK → ERK" \
  -o mapk.png
```

### Circuit Diagram
```bash
python scripts/generate_schematic.py \
  "Circuit with op-amp, resistors, and capacitors" \
  -o circuit.png
```

## Backend Selection

```bash
# Auto-detect (default)
python scripts/generate_schematic.py "diagram" -o out.png

# Force API
python scripts/generate_schematic.py "diagram" -o out.png --mode api

# Force Graphviz
python scripts/generate_schematic.py "diagram" -o out.png --mode graphviz

# Force Spec
python scripts/generate_schematic.py "diagram" -o out.png --mode spec
```

## Document Types

| Type | Threshold | Use For |
|------|-----------|---------|
| journal | 8.5/10 | Nature, Science, peer-reviewed |
| conference | 8.0/10 | Conference papers |
| thesis | 8.0/10 | Dissertations |
| grant | 8.0/10 | Grant proposals |
| preprint | 7.5/10 | arXiv, bioRxiv |
| report | 7.5/10 | Technical reports |
| poster | 7.0/10 | Academic posters |
| presentation | 6.5/10 | Slides, talks |

```bash
python scripts/generate_schematic.py "diagram" -o out.png --doc-type journal
```

## Options

| Option | Description | Example |
|--------|-------------|---------|
| `-o, --output` | Output file path | `-o figures/diagram.png` |
| `--doc-type` | Quality threshold | `--doc-type journal` |
| `--iterations` | Max attempts (1-2) | `--iterations 2` |
| `--mode` | Force backend | `--mode graphviz` |
| `-v, --verbose` | Detailed output | `-v` |

## Prompt Tips

**Good prompts** (specific, detailed):
- "CONSORT flowchart showing participant flow from screening (n=500) through randomization"
- "Transformer architecture with encoder on left, decoder on right, multi-head attention"
- "Block diagram: sensors → ESP32 → WiFi → cloud → mobile app"

**Avoid vague prompts**:
- "Make a flowchart" → too generic
- "Neural network" → specify type and components

## Backend Behavior

| Backend | Requirements | Output | Best For |
|---------|-------------|--------|----------|
| API | config + env var | PNG | All diagram types |
| Graphviz | `graphviz` package | PNG | Structured diagrams |
| Spec | None | JSON spec | Fallback / LLM manual |

## Troubleshooting

**"No image data in API response"**: API key invalid or model unavailable. Check config.

**"Graphviz system binary 'dot' not found"**: Install system graphviz package.

**Spec JSON generated**: No backend available. Use the optimized prompt in the JSON to generate manually.

## Quick Checklist

Before generating:
- [ ] Prompt describes type, components, flow, labels
- [ ] Document type appropriate for target venue
- [ ] Output path includes figures/ directory

After generating:
- [ ] Image opens correctly
- [ ] Text is readable
- [ ] No overlapping elements
- [ ] Colors work in grayscale
