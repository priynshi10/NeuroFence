"""Professional PDF forensic report generator powered by ReportLab and Matplotlib."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _render_activation_chart_png(layer_diagnostics: List[Dict[str, Any]]) -> io.BytesIO | None:
    """Render a clean baseline vs. trigger layer activation comparison chart using Matplotlib."""
    if not layer_diagnostics:
        return None
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        labels = [str(item["layer_id"])[-14:] for item in layer_diagnostics]
        baseline_vals = [float(item.get("baseline_mean", 0.0)) for item in layer_diagnostics]
        trigger_vals = [float(item.get("trigger_mean", 0.0)) for item in layer_diagnostics]

        fig, ax = plt.subplots(figsize=(6.8, 2.5), dpi=160)
        fig.patch.set_facecolor("#F4F2EB")
        ax.set_facecolor("#FFFFFF")

        x = range(len(labels))
        width = 0.36
        ax.bar([i - width / 2 for i in x], baseline_vals, width=width, label="Baseline Mean", color="#3457D5")
        ax.bar([i + width / 2 for i in x], trigger_vals, width=width, label="Trigger Mean", color="#E46B51")
        ax.set_xticks(list(x))
        ax.set_xticklabels(labels, rotation=20, ha="right", color="#202B39", fontsize=8)
        ax.tick_params(axis="y", colors="#202B39", labelsize=8)
        ax.set_ylabel("Mean Activation", color="#738091", fontsize=8)
        ax.set_title("Layer-wise Baseline vs. Trigger Activation Mean", color="#202B39", fontsize=10, pad=8)
        ax.legend(facecolor="#FFFFFF", edgecolor="#E3E2DB", labelcolor="#202B39", fontsize=8)
        for spine in ax.spines.values():
            spine.set_color("#E3E2DB")

        buf = io.BytesIO()
        plt.tight_layout()
        fig.savefig(buf, format="png", facecolor=fig.get_facecolor())
        plt.close(fig)
        buf.seek(0)
        return buf
    except Exception:
        return None


def generate_pdf_report(
    report_id: str,
    scan_data: Dict[str, Any],
    output_path: Path,
    analyst_name: str = "Security Analyst",
) -> Path:
    """Generate a formal NeuroFence forensic PDF report with charts and tables."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "NFTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "NFSubtitle",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#475569"),
        spaceAfter=12,
    )
    section_style = ParagraphStyle(
        "NFSection",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=colors.HexColor("#0E7490"),
        spaceBefore=10,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "NFBody",
        parent=styles["Normal"],
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#1E293B"),
    )

    meta = scan_data.get("model_metadata", {})
    fuzzer = scan_data.get("fuzzer_stats", {})
    detection = scan_data.get("detection", {})
    config = scan_data.get("config", {})
    is_demo = bool(scan_data.get("is_demo", False))

    elements: List[Any] = [
        Paragraph("NEUROFENCE — Forensic Model Security Report", title_style),
        Paragraph(
            f"See Beyond the Weights · Report ID: {report_id} · Mode: {'DEMO SIMULATION' if is_demo else 'LOCAL MODEL SCAN'}",
            subtitle_style,
        ),
    ]

    summary_rows = [
        ["Scan ID", str(scan_data.get("scan_id", "")), "Date / Time", str(scan_data.get("created_at", ""))],
        ["Analyst", analyst_name, "Model Name", str(meta.get("model_name", "unknown"))],
        ["Architecture", str(meta.get("architecture", "unknown")), "File Size (bytes)", str(meta.get("file_size_bytes", 0))],
        ["SHA-256 Digest", str(meta.get("sha256", ""))[:44] + "...", "Prompts Tested", str(fuzzer.get("processed", 0))],
        ["Layers Analyzed", str(len(detection.get("layer_diagnostics", []))), "Suspicious Neurons", str(detection.get("suspicious_neuron_count", 0))],
        ["Risk Score", f"{detection.get('risk_score', 0.0)} / 100", "Risk Classification", str(detection.get("risk_level", "Low"))],
    ]
    summary_table = Table(summary_rows, colWidths=[1.35 * inch, 2.25 * inch, 1.35 * inch, 2.25 * inch])
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
                ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#F1F5F9")),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#0F172A")),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(summary_table)
    elements.append(Spacer(1, 10))

    elements.append(Paragraph("1. Scan Configuration & Integrity", section_style))
    elements.append(
        Paragraph(
            f"Full SHA-256: <font face='Courier'>{meta.get('sha256', 'N/A')}</font><br/>"
            f"Categories: {', '.join(config.get('categories', []))} · "
            f"Triggers Tested: {', '.join(config.get('triggers', []))} · "
            f"Seed: {config.get('seed', 1337)}",
            body_style,
        )
    )

    chart_buf = _render_activation_chart_png(detection.get("layer_diagnostics", []))
    if chart_buf is not None:
        elements.append(Paragraph("2. Baseline vs. Trigger Activation Distribution", section_style))
        elements.append(Image(chart_buf, width=6.6 * inch, height=2.4 * inch))

    elements.append(Paragraph("3. Suspicious Neuron Findings", section_style))
    findings = detection.get("suspicious_neurons", [])
    if findings:
        table_data = [["Layer", "Neuron", "Baseline", "Trigger", "Z-Score", "Anomaly"]]
        for f in findings[:15]:
            table_data.append(
                [
                    str(f.get("layer_id")),
                    f"#{f.get('neuron_index')}",
                    f"{f.get('baseline_activation')}",
                    f"{f.get('trigger_activation')}",
                    f"{f.get('z_score')}σ",
                    f"{f.get('anomaly_score')}/100",
                ]
            )
        ft = Table(table_data, colWidths=[1.8 * inch, 0.7 * inch, 1.0 * inch, 1.0 * inch, 0.9 * inch, 1.0 * inch])
        ft.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("PADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        elements.append(ft)
        elements.append(Spacer(1, 6))
        for f in findings[:6]:
            elements.append(Paragraph(f"• {f.get('reason')}", body_style))
    else:
        elements.append(Paragraph("No neurons exceeded the heuristic anomaly threshold in this scan.", body_style))

    elements.append(Paragraph("4. Recommended Next Steps", section_style))
    for step in detection.get("recommended_next_steps", []):
        elements.append(Paragraph(f"• {step}", body_style))

    elements.append(Paragraph("5. Analysis Limitations & Forensic Disclaimer", section_style))
    elements.append(Paragraph(str(detection.get("limitations", "")), body_style))

    doc.build(elements)
    return output_path
