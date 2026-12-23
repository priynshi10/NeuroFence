"""Generate formatted PROJECT_REPORT.pdf from NeuroFence technical findings."""

from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def build_project_report_pdf(output_path: Path = Path("PROJECT_REPORT.pdf")) -> Path:
    """Compile a clean executive PDF report for Infotact Solutions submission."""
    doc = SimpleDocTemplate(str(output_path), pagesize=letter, title="NeuroFence Technical Project Report")
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "NeuroTitle",
        parent=styles["Title"],
        textColor=colors.HexColor("#202B39"),
        fontSize=20,
        spaceAfter=10,
    )
    h2_style = ParagraphStyle(
        "NeuroH2",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#3457D5"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body = styles["BodyText"]

    story = [
        Paragraph("NEUROFENCE — LLM Weight Poisoning & Backdoor Scanner", title_style),
        Paragraph("<b>Technical Project Report</b> | Infotact Solutions Cyber Security Internship", body),
        Spacer(1, 10),
        Table(
            [
                ["Intern Name", "Bharanidharan D"],
                ["Role & Domain", "Security Admin Associate L1 Intern — Cyber Security"],
                ["Reference / Timeline", "ITS/CS/1411 | 14/12/2026 – 14/01/2027"],
                ["Architecture", "React 19 + Electron + FastAPI + PyTorch + ReportLab"],
            ],
            colWidths=[160, 320],
            style=TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F3F4F6")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D1D5DB")),
                    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            ),
        ),
        Paragraph("1. Project Objective & Scope", h2_style),
        Paragraph(
            "NeuroFence provides an offline-first forensic workstation to inspect local .safetensors and GGUF "
            "model metadata, enforce cryptographic SHA-256 verification, and detect hidden trigger-conditioned "
            "neuron spikes without executing untrusted pickle deserialization.",
            body,
        ),
        Paragraph("2. Key Security & Forensic Controls", h2_style),
        Paragraph(
            "• Rejects unsafe checkpoint formats (.pkl, .pt, .bin, .ckpt) and disables trust_remote_code.<br/>"
            "• Enforces offline execution (HF_HUB_OFFLINE=1, local_files_only=True) and path confinement.<br/>"
            "• Instruments Transformer blocks with try/finally forward hooks (active_hook_count == 0 post-scan).<br/>"
            "• Scores neuron anomalies via robust MAD Z-score, delta magnitude, trigger selectivity, and consistency.",
            body,
        ),
        Paragraph("3. Deliverables & Verification", h2_style),
        Paragraph(
            "Includes full Python FastAPI backend, React/Electron workstation, headless CLI scanner, "
            "automated benchmark evaluation (evaluate_neurofence.py), SHA-256 custody manifests, and PDF/JSON reporting.",
            body,
        ),
    ]
    doc.build(story)
    return output_path


if __name__ == "__main__":
    out = build_project_report_pdf()
    print(f"[OK] Generated {out}")
