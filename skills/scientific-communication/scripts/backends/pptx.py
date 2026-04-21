"""
Local PPTX backend for slide generation using python-pptx.

Generates structured PowerPoint slides when no external AI API is available.
Supports full slides (title + content) and visual-only mode (simple figures).

Requires: python-pptx package
"""

import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import Backend


class PPTXBackend(Backend):
    """Generate slides using python-pptx."""

    name = "pptx"

    def __init__(self, script_dir: Path):
        self.script_dir = script_dir
        try:
            import pptx
            from pptx.util import Inches, Pt
            from pptx.dml.color import RgbColor
            self._pptx = pptx
            self._Inches = Inches
            self._Pt = Pt
            self._RgbColor = RgbColor
        except ImportError:
            raise ImportError("python-pptx required for PPTX backend. Install: pip install python-pptx")

    def _parse_prompt(self, prompt: str) -> Dict[str, Any]:
        """Extract title and bullet points from prompt."""
        title = "Slide"
        bullets: List[str] = []

        # Try to find title
        title_match = re.search(r'[Tt]itle[:\s]+["\']?([^"\'\n]+)["\']?', prompt)
        if title_match:
            title = title_match.group(1).strip()
        else:
            # First sentence as title if short
            first_line = prompt.split('\n')[0].strip()
            if len(first_line) < 80:
                title = first_line

        # Extract bullet points from numbered lists, dashes, or key points section
        # Numbered items
        for match in re.finditer(r'(?:^|\n)\s*(?:\d+[.):]|[-•*])\s+(.+)', prompt):
            bullet = match.group(1).strip()
            if bullet and bullet not in bullets:
                bullets.append(bullet)

        # "Key points:" or "Points:" section
        kp_match = re.search(r'[Kk]ey\s+[Pp]oints?[:\s]+(.+?)(?:\n\n|\Z)', prompt, re.DOTALL)
        if kp_match:
            text = kp_match.group(1)
            for line in text.split('\n'):
                line = line.strip().lstrip('-•*').strip()
                if line and line not in bullets:
                    bullets.append(line)

        # Fallback: split by newlines for short prompts
        if not bullets:
            for line in prompt.split('\n')[1:]:
                line = line.strip()
                if line and len(line) < 200:
                    bullets.append(line)

        return {"title": title, "bullets": bullets[:6]}

    def _create_slide(self, prs, title: str, bullets: List[str]) -> None:
        """Add a title + content slide to the presentation."""
        blank_layout = prs.slide_layouts[6]  # blank layout
        slide = prs.slides.add_slide(blank_layout)

        Inches = self._Inches
        Pt = self._Pt

        # Title
        title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(9), Inches(1))
        tf = title_box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(36)
        p.font.bold = True
        p.font.name = "Calibri"

        # Content bullets
        if bullets:
            content_box = slide.shapes.add_textbox(Inches(0.5), Inches(1.4), Inches(9), Inches(5.5))
            tf = content_box.text_frame
            tf.word_wrap = True
            for i, bullet in enumerate(bullets):
                if i == 0:
                    p = tf.paragraphs[0]
                else:
                    p = tf.add_paragraph()
                p.text = f"• {bullet}"
                p.font.size = Pt(20)
                p.font.name = "Calibri"
                p.space_after = Pt(12)

    def _create_visual(self, output_path: Path, prompt: str) -> bool:
        """Create a simple visual using matplotlib."""
        try:
            import matplotlib.pyplot as plt
            import matplotlib.patches as mpatches
            from matplotlib.patches import FancyBboxPatch
            import numpy as np

            fig, ax = plt.subplots(figsize=(8, 4.5))
            ax.set_xlim(0, 10)
            ax.set_ylim(0, 10)
            ax.axis('off')

            # Parse nodes/components from prompt
            words = re.findall(r'\b[A-Z][a-zA-Z]{2,20}\b', prompt)
            unique_words = []
            seen = set()
            for w in words:
                if w.lower() not in seen and len(unique_words) < 8:
                    seen.add(w.lower())
                    unique_words.append(w)

            if not unique_words:
                unique_words = ["Input", "Process", "Output"]

            colors = ["#E69F00", "#56B4E9", "#009E73", "#F0E442",
                      "#0072B2", "#D55E00", "#CC79A7", "#999999"]

            n = len(unique_words)
            for i, word in enumerate(unique_words):
                x = 0.5 + (i % 4) * 2.4
                y = 7.0 if i < 4 else 3.0
                color = colors[i % len(colors)]
                box = FancyBboxPatch((x, y), 2.0, 1.5, boxstyle="round,pad=0.1",
                                     facecolor=color, edgecolor='black', linewidth=1.5, alpha=0.8)
                ax.add_patch(box)
                ax.text(x + 1.0, y + 0.75, word, ha='center', va='center',
                        fontsize=10, fontweight='bold', color='white')

            # Draw arrows between boxes
            for i in range(n - 1):
                x1 = 0.5 + (i % 4) * 2.4 + 2.0
                y1 = 7.75 if i < 4 else 3.75
                x2 = 0.5 + ((i + 1) % 4) * 2.4
                y2 = 7.75 if (i + 1) < 4 else 3.75
                if (i + 1) % 4 == 0 and i % 4 == 3:
                    # Wrap around arrow
                    ax.annotate('', xy=(x2, y2 + 0.5), xytext=(x1 - 1.0, y1),
                                arrowprops=dict(arrowstyle='->', lw=2, color='gray'))
                else:
                    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                                arrowprops=dict(arrowstyle='->', lw=2, color='gray'))

            plt.tight_layout()
            plt.savefig(output_path, dpi=150, bbox_inches='tight',
                        facecolor='white', edgecolor='none')
            plt.close(fig)
            return True
        except Exception:
            return False

    def generate(self, prompt: str, output_path: Path, visual_only: bool = False,
                 iterations: int = 2, verbose: bool = False) -> Dict[str, Any]:
        if iterations > 1 and verbose:
            print(f"[PPTX] Note: iterations={iterations} is ignored by the pptx backend")

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        if visual_only:
            # Generate a simple matplotlib visual
            if not output_path.suffix:
                output_path = output_path.with_suffix(".png")
            success = self._create_visual(output_path, prompt)
            if success:
                return {
                    "success": True,
                    "final_image": str(output_path),
                    "mode": "pptx",
                    "visual_type": "matplotlib",
                    "iterations_used": 1
                }
            return {
                "success": False,
                "error": "Failed to create matplotlib visual",
                "mode": "pptx"
            }

        # Full slide: generate PPTX
        if output_path.suffix.lower() != ".pptx":
            output_path = output_path.with_suffix(".pptx")

        parsed = self._parse_prompt(prompt)

        try:
            prs = self._pptx.Presentation()
            prs.slide_width = self._Inches(10)
            prs.slide_height = self._Inches(5.625)

            self._create_slide(prs, parsed["title"], parsed["bullets"])
            prs.save(str(output_path))

            return {
                "success": True,
                "final_image": str(output_path),
                "mode": "pptx",
                "slide_type": "full_slide",
                "title": parsed["title"],
                "bullets": parsed["bullets"],
                "iterations_used": 1
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"PPTX generation failed: {e}",
                "mode": "pptx"
            }
