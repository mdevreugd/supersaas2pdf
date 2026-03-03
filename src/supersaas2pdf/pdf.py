"""PDF and JPEG generation for registration tables."""

import datetime
import unicodedata
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle

pdfmetrics.registerFont(TTFont("Arial", "/System/Library/Fonts/Supplemental/Arial.ttf"))
pdfmetrics.registerFont(TTFont("Arial-Bold", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"))

from supersaas2pdf.client import Slot

HEADER_BG = colors.HexColor("#FF6D01")
ROW_EVEN = colors.HexColor("#FFF2CC")
ROW_ODD = colors.HexColor("#D9EAD3")


def _clean_text(text: str) -> str:
    """Strip invisible Unicode characters that fonts can't render."""
    return "".join(c for c in text if unicodedata.category(c)[0] != "C")


def _format_dt(iso: str) -> str:
    """Convert ISO datetime to 'D/M/YYYY HH:MM'."""
    dt = datetime.datetime.fromisoformat(iso)
    return f"{dt.day}/{dt.month}/{dt.year} {dt.strftime('%H:%M')}"


def _build_table(
    slots: list[Slot],
    fields: list[str],
    labels: dict[str, str],
) -> tuple[Table, list[tuple[int, int]]]:
    """Build the reportlab Table and return it with slot boundary info."""
    slot_header_labels = {
        "start": labels.get("start", "start"),
        "finish": labels.get("finish", "finish"),
        "title": labels.get("title", "title"),
    }
    header = [slot_header_labels["start"], slot_header_labels["finish"], slot_header_labels["title"]]
    header += [labels.get(f, f) for f in fields]

    rows: list[list[str]] = [header]
    slot_boundaries: list[tuple[int, int]] = []

    for slot in sorted(slots, key=lambda s: s.start):
        start = _format_dt(slot.start)
        finish = _format_dt(slot.finish)
        slot_start_row = len(rows)
        for b in slot.bookings:
            booking_values = [_clean_text(str(b.data.get(f, ""))) for f in fields]
            rows.append([start, finish, _clean_text(slot.title)] + booking_values)
        if len(rows) > slot_start_row:
            slot_boundaries.append((slot_start_row, len(rows) - 1))

    table = Table(rows, repeatRows=1)
    return table, slot_boundaries


def _apply_style(table: Table, slot_boundaries: list[tuple[int, int]]) -> None:
    """Apply the standard table style."""
    style_commands: list = [
        # Header
        ("BACKGROUND", (0, 0), (-1, 0), HEADER_BG),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.black),
        ("FONTNAME", (0, 0), (-1, 0), "Arial-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 10),
        # Body
        ("FONTNAME", (0, 1), (-1, -1), "Arial"),
        ("FONTSIZE", (0, 1), (-1, -1), 10),
        # Grid
        ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]

    for i, (start_row, end_row) in enumerate(slot_boundaries):
        bg = ROW_EVEN if i % 2 == 0 else ROW_ODD
        style_commands.append(("BACKGROUND", (0, start_row), (-1, end_row), bg))

    table.setStyle(TableStyle(style_commands))


def generate_pdf(
    slots: list[Slot],
    fields: list[str],
    labels: dict[str, str],
    output_path: Path,
) -> None:
    """Generate a landscape A4 PDF with the registration table."""
    table, slot_boundaries = _build_table(slots, fields, labels)
    _apply_style(table, slot_boundaries)

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=landscape(A4),
        leftMargin=10 * mm,
        rightMargin=10 * mm,
        topMargin=10 * mm,
        bottomMargin=10 * mm,
    )
    doc.build([table])


def generate_jpeg(
    slots: list[Slot],
    fields: list[str],
    labels: dict[str, str],
    output_path: Path,
    scale: int = 3,
) -> None:
    """Generate a cropped JPEG of the registration table."""
    table, slot_boundaries = _build_table(slots, fields, labels)
    _apply_style(table, slot_boundaries)

    # Measure the table
    padding = 4
    table_width, table_height = table.wrap(0, 0)
    page_w = table_width + padding * 2
    page_h = table_height + padding * 2

    # Draw table onto a tight canvas
    tight_pdf = output_path.with_suffix("._tmp.pdf")
    c = Canvas(str(tight_pdf), pagesize=(page_w, page_h))
    table.drawOn(c, padding, padding)
    c.save()

    # Convert to JPEG via pypdfium2
    pdf = pdfium.PdfDocument(str(tight_pdf))
    page = pdf[0]
    bitmap = page.render(scale=scale)
    pil_image = bitmap.to_pil().convert("RGB")
    pil_image.save(str(output_path), "JPEG", quality=95)
    pdf.close()

    tight_pdf.unlink()
