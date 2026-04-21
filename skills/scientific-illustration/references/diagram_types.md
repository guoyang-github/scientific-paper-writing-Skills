# Scientific Diagram Types

Catalog of scientific diagram types supported by the scientific-illustration skill.

## Overview

The `generate_schematic.py` script auto-detects the diagram type from your prompt and selects the appropriate backend. This guide helps you choose the right diagram type and write effective prompts.

## Supported Diagram Types

### 1. Flowchart

**Best for:** Sequential processes, decision flows, study designs, clinical protocols

**Graphviz support:** Yes (auto-detected)

**Example prompts:**
- "CONSORT participant flow: 500 screened, 150 excluded, 350 randomized"
- "PRISMA systematic review flowchart"
- "Laboratory protocol: sample collection, DNA extraction, PCR, sequencing"

**Keywords that trigger flowchart detection:** flowchart, flow, process, steps, procedure, participant flow, CONSORT, PRISMA, workflow

---

### 2. Hierarchy

**Best for:** Layered architectures, model stacks, nested structures, pipelines

**Graphviz support:** Yes (auto-detected)

**Example prompts:**
- "Transformer encoder-decoder with multi-head attention layers"
- "CNN architecture: input, conv layers, pooling, fully connected, output"
- "Deep learning pipeline: data preprocessing, augmentation, training, evaluation"

**Keywords that trigger hierarchy detection:** architecture, layer, stack, encoder, decoder, transformer, neural network, CNN, RNN, pipeline, stages, model

---

### 3. Network

**Best for:** Interaction graphs, signaling pathways, relationships, topologies

**Graphviz support:** Yes (auto-detected)

**Example prompts:**
- "MAPK signaling pathway: EGFR -> RAS -> RAF -> MEK -> ERK"
- "Protein-protein interaction network for apoptosis"
- "Gene regulatory network with transcription factors"

**Keywords that trigger network detection:** network, pathway, signaling, interaction, cascade, relation, connection, topology, graph

---

### 4. Tree

**Best for:** Decision trees, taxonomies, phylogenetic trees, classifications

**Graphviz support:** Yes (auto-detected)

**Example prompts:**
- "Decision tree for disease diagnosis"
- "Phylogenetic tree of mammalian species"
- "Taxonomic classification of bacteria"

**Keywords that trigger tree detection:** tree, decision tree, phylogenetic, taxonomy, classification, clustering, dendrogram

---

### 5. Block Diagram

**Best for:** System architectures, component diagrams, I/O flows

**Graphviz support:** Yes (auto-detected)

**Example prompts:**
- "IoT system: sensors, ESP32, WiFi module, cloud server, mobile app"
- "Microscope control system: camera, stage controller, laser, computer"
- "Data acquisition pipeline: ADC, FPGA, buffer, processor"

**Keywords that trigger block detection:** block diagram, system, component, module, input, output, I/O, box

---

## Backend Selection Guide

| Diagram Type | API Backend | Graphviz Backend | Best Choice |
|-------------|-------------|------------------|-------------|
| Flowchart | Any complexity | Simple to moderate | Either |
| Hierarchy | Complex nested | Simple layered | Either |
| Network | Many nodes/edges | <20 nodes | Either |
| Tree | Complex branching | Simple binary | Either |
| Block Diagram | 3D/detailed | Simple connections | Either |
| Artistic/Photographic | Yes | No | API only |
| Molecular structures | Yes | No | API only |
| Detailed schematics | Yes | No | API only |

## Prompt Engineering by Type

### Flowcharts
- Include specific numbers (n=500, 150 excluded)
- Describe decision points clearly
- Specify direction (top-to-bottom, left-to-right)

### Hierarchies
- List layers in order
- Specify connections between layers
- Include dimensions or sizes if relevant

### Networks
- List nodes and their relationships
- Use arrow notation for directionality (->)
- Specify edge labels if important

### Trees
- Define root node clearly
- Describe branching rules
- Include leaf node characteristics

### Block Diagrams
- List all components
- Describe connections and data flow
- Specify protocols or interfaces

## Limitations

**Graphviz backend limitations:**
- Cannot generate photorealistic or artistic images
- Limited to node-and-edge structured diagrams
- Cannot handle 3D perspective or complex visual styling
- Text rendering is basic

**When Graphviz is not suitable:**
- Microscopy images, photographs, renderings
- Complex 3D molecular structures
- Artistic conceptual illustrations
- Charts with gradient fills or complex textures

For these cases, use the API backend or LLM Native mode.
