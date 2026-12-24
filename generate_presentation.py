"""Generate executive PPTX presentation for NeuroFence internship review."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt


def build_presentation(output_path: Path = Path("presentation/NeuroFence_Presentation.pptx")) -> Path:
    """Create a structured 6-slide executive deck for NeuroFence."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    prs = Presentation()

    slides_content = [
        (
            "NEUROFENCE — See Beyond the Weights",
            "LLM Weight Poisoning & Backdoor Scanner\n"
            "Infotact Solutions Cyber Security Internship\n"
            "Presented by: Bharanidharan D (Ref: ITS/CS/1411)",
        ),
        (
            "Problem Statement & Threat Model",
            "• Pretrained LLMs can behave normally on benchmarks while hiding trigger-activated backdoors.\n"
            "• Loading untrusted .pkl / .pt checkpoints risks arbitrary code execution.\n"
            "• Output-only testing misses dormant trigger circuitry in intermediate Transformer layers.",
        ),
        (
            "Offline-First Security Architecture",
            "• Safetensors & GGUF header-only inspection + streaming SHA-256 verification.\n"
            "• Strict offline mode (HF_HUB_OFFLINE=1, local_files_only=True, trust_remote_code=False).\n"
            "• Confined models/ and reports/ directories + parameterized SQLite persistence.",
        ),
        (
            "Differential Activation Forensics",
            "• 7 prompt categories + 5 deterministic mutation strategies (prefix, suffix, infix, padding, quoted).\n"
            "• Forward hooks under torch.no_grad() with guaranteed try/finally cleanup (0 leaked hooks).\n"
            "• Multi-factor scoring: MAD Z-score, delta magnitude, trigger selectivity, and consistency.",
        ),
        (
            "Evaluation & Forensic Deliverables",
            "• Automated benchmark (evaluate_neurofence.py) confirms clean vs. poisoned separation.\n"
            "• Leave-one-out token saliency isolates synthetic triggers (e.g., PINEAPPLE on layers.3 #42).\n"
            "• Exports ReportLab PDFs, structured JSON, and SHA-256 chain-of-custody manifests.",
        ),
        (
            "Conclusion & Next Steps",
            "• Full end-to-end verification across Pytest, Vitest, TypeScript lint, and Vite production build.\n"
            "• Note: Statistical anomaly scores serve as forensic triage indicators, not mathematical proof.\n"
            "• Future: Kernel/VM micro-sandbox integration and multi-trigger combinatorial search.",
        ),
    ]

    for idx, (title_text, body_text) in enumerate(slides_content):
        layout = prs.slide_layouts[0 if idx == 0 else 1]
        slide = prs.slides.add_slide(layout)
        slide.shapes.title.text = title_text
        if len(slide.placeholders) > 1:
            tf = slide.placeholders[1].text_frame
            tf.text = body_text
            for para in tf.paragraphs:
                para.font.size = Pt(18)

    prs.save(str(output_path))
    return output_path


if __name__ == "__main__":
    out = build_presentation()
    print(f"[OK] Generated {out}")
