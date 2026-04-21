# Scientific Schematics

**Generate any scientific diagram by describing it in natural language.**

The scientific-illustration skill creates publication-quality diagrams using an auto-detected backend — no coding, no templates, no manual drawing required.

## Quick Start

### Generate Any Diagram

```bash
# Set your OpenRouter API key (for API backend)
export OPENROUTER_API_KEY='your_api_key_here'

# Generate any scientific diagram (auto-detects best backend)
python scripts/generate_schematic.py "CONSORT participant flow diagram" -o figures/consort.png

# Neural network architecture
python scripts/generate_schematic.py "Transformer encoder-decoder architecture" -o figures/transformer.png

# Biological pathway
python scripts/generate_schematic.py "MAPK signaling pathway" -o figures/pathway.png
```

### What You Get

- **Backend auto-detection**: API, Graphviz, or Spec fallback
- **Up to two generation attempts** with retry logic (API mode)
- **Publication-ready images** following scientific standards

## Features

### Multi-Backend Support

The script automatically selects the best available backend:

1. **API Backend** (if configured): Uses external image generation model
2. **Graphviz Backend** (if installed): Generates structured diagrams via DOT
3. **Spec Fallback** (always available): Generates optimized prompt JSON

### Automatic Quality Standards

All diagrams automatically follow:
- Clean white/light background
- High contrast for readability
- Clear labels (minimum 10pt font)
- Professional typography
- Colorblind-friendly colors
- Proper spacing between elements

## Supported Diagram Types

- **Flowcharts**: CONSORT, PRISMA, study workflows
- **Architectures**: Neural networks, Transformers, CNNs, RNNs
- **Pathways**: Biological signaling, metabolic cascades
- **Networks**: Interaction graphs, topologies
- **Block Diagrams**: System architectures, data flows
- **Trees**: Decision trees, phylogenetic trees, taxonomies

## Configuration

### API Backend

Edit `scripts/config/ai_models.json` to configure your provider:

```json
{
  "provider": "openrouter",
  "base_url": "https://openrouter.ai/api/v1",
  "image_generation_model": "google/gemini-2.0-flash-exp:free",
  "env_key_name": "OPENROUTER_API_KEY"
}
```

Then set the key:
```bash
export OPENROUTER_API_KEY='your_key_here'
```

### Graphviz Backend (No API Key)

```bash
pip install graphviz
# Also install system binary: apt install graphviz / brew install graphviz
```

## Advanced Usage

### Force Specific Backend

```bash
# Force API
python scripts/generate_schematic.py "diagram" -o out.png --mode api

# Force Graphviz
python scripts/generate_schematic.py "diagram" -o out.png --mode graphviz

# Force Spec (generates JSON)
python scripts/generate_schematic.py "diagram" -o out.png --mode spec
```

### Document Type Quality Thresholds

```bash
python scripts/generate_schematic.py "diagram" -o out.png --doc-type journal      # 8.5/10
python scripts/generate_schematic.py "diagram" -o out.png --doc-type conference   # 8.0/10
python scripts/generate_schematic.py "diagram" -o out.png --doc-type poster       # 7.0/10
python scripts/generate_schematic.py "diagram" -o out.png --doc-type presentation # 6.5/10
```

### Retry Logic

```bash
# Up to 2 attempts (API mode only)
python scripts/generate_schematic.py "complex diagram" -o out.png --iterations 2
```

## Python API

```python
from backends.api import APIBackend
from pathlib import Path

backend = APIBackend(Path("scripts"))
results = backend.generate(
    prompt="Transformer architecture diagram",
    output_path=Path("figures/transformer.png"),
    doc_type="journal",
    iterations=2,
    verbose=True
)

print(f"Success: {results['success']}")
print(f"Image: {results.get('final_image')}")
```

## Troubleshooting

**No image backend available**: Install graphviz or configure an API key. See Configuration above.

**Graphviz fails to render**: Ensure system graphviz binary is installed (`dot --version`).

**API errors**: Verify API key is set and model name is correct in config.

## Requirements

- Python 3.8+
- For API mode: `requests`, API key
- For Graphviz mode: `graphviz` Python package + system binary
- For Spec mode: No dependencies
