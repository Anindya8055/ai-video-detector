"""Renders an AnalysisResult as a downloadable PDF or CSV report."""
from __future__ import annotations

import csv
import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models.schemas import AnalysisResult


def build_pdf(result: AnalysisResult) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=LETTER, topMargin=0.6 * inch, bottomMargin=0.6 * inch)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleX", parent=styles["Title"], fontSize=20)
    h2 = styles["Heading2"]
    body = styles["BodyText"]

    story = [
        Paragraph("AI Video Detector — Analysis Report", title_style),
        Spacer(1, 6),
        Paragraph(f"File: {result.filename}", body),
        Paragraph(f"Job ID: {result.job_id}", body),
        Paragraph(f"Generated: {result.created_at.isoformat()}", body),
        Spacer(1, 16),
        Paragraph(f"Verdict: {result.verdict.value if hasattr(result.verdict, 'value') else result.verdict}", h2),
        Spacer(1, 8),
    ]

    summary_table = Table(
        [
            ["AI Probability", f"{result.ai_probability * 100:.1f}%"],
            ["Human Probability", f"{result.human_probability * 100:.1f}%"],
            ["Confidence", f"{result.confidence * 100:.1f}%"],
            ["Manipulation Score", f"{result.manipulation_score * 100:.1f}%"],
            ["Faces Detected", str(result.faces_detected)],
        ],
        colWidths=[220, 200],
    )
    summary_table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (0, 0), (0, -1), colors.whitesmoke),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
    ]))
    story += [summary_table, Spacer(1, 20)]

    story.append(Paragraph("Video metadata", h2))
    meta = result.metadata
    meta_rows = [
        ["Duration", f"{meta.duration_seconds:.1f}s"],
        ["Resolution", f"{meta.width}×{meta.height}"],
        ["FPS", f"{meta.fps:.2f}"],
        ["Codec", meta.codec],
        ["Container", meta.container],
        ["Bitrate", f"{meta.bitrate_kbps:.0f} kbps" if meta.bitrate_kbps else "—"],
        ["Encoder", meta.encoder or "Unknown"],
        ["Frame count", str(meta.frame_count)],
    ]
    meta_table = Table(meta_rows, colWidths=[220, 200])
    meta_table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
    ]))
    story += [meta_table, Spacer(1, 20)]

    story.append(Paragraph("Detector breakdown", h2))
    for d in result.detectors:
        story.append(Paragraph(f"<b>{d.name}</b> — AI score {d.ai_score * 100:.1f}%, confidence {d.confidence * 100:.1f}%", body))
        story.append(Paragraph(d.summary, body))
        for ind in d.indicators:
            story.append(Paragraph(f"• {ind}", body))
        story.append(Spacer(1, 8))

    if result.suspicious_frames:
        story.append(Paragraph("Suspicious frames", h2))
        rows = [["Timestamp", "Score", "Reason"]] + [
            [f"{f.timestamp_seconds:.1f}s", f"{f.score * 100:.0f}%", f.reason] for f in result.suspicious_frames
        ]
        frame_table = Table(rows, colWidths=[80, 60, 300])
        frame_table.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("BACKGROUND", (0, 0), (-1, 0), colors.whitesmoke),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
        ]))
        story.append(frame_table)

    doc.build(story)
    return buf.getvalue()


def build_csv(result: AnalysisResult) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)

    writer.writerow(["field", "value"])
    writer.writerow(["job_id", result.job_id])
    writer.writerow(["filename", result.filename])
    writer.writerow(["verdict", result.verdict.value if hasattr(result.verdict, "value") else result.verdict])
    writer.writerow(["ai_probability", f"{result.ai_probability:.4f}"])
    writer.writerow(["human_probability", f"{result.human_probability:.4f}"])
    writer.writerow(["confidence", f"{result.confidence:.4f}"])
    writer.writerow(["manipulation_score", f"{result.manipulation_score:.4f}"])
    writer.writerow(["faces_detected", result.faces_detected])
    writer.writerow(["duration_seconds", result.metadata.duration_seconds])
    writer.writerow(["resolution", f"{result.metadata.width}x{result.metadata.height}"])
    writer.writerow(["fps", result.metadata.fps])
    writer.writerow(["codec", result.metadata.codec])
    writer.writerow(["encoder", result.metadata.encoder or ""])
    writer.writerow([])

    writer.writerow(["detector", "ai_score", "confidence", "summary", "indicators"])
    for d in result.detectors:
        writer.writerow([d.name, f"{d.ai_score:.4f}", f"{d.confidence:.4f}", d.summary, " | ".join(d.indicators)])
    writer.writerow([])

    writer.writerow(["suspicious_frame_timestamp_s", "score", "reason"])
    for f in result.suspicious_frames:
        writer.writerow([f"{f.timestamp_seconds:.2f}", f"{f.score:.4f}", f.reason])

    return buf.getvalue()
