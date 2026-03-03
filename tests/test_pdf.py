"""Tests for supersaas2pdf.pdf."""

from pathlib import Path

from supersaas2pdf.client import Booking, Slot
from supersaas2pdf.pdf import generate_pdf, generate_jpeg


def test_generate_pdf(tmp_path: Path) -> None:
    slots = [
        Slot(
            id=500,
            start="2026-03-05T10:00",
            finish="2026-03-05T12:00",
            title="Morning Session",
            capacity=10,
            bookings=[
                Booking(data={"full_name": "Alice", "field_1_r": "Category A"}),
                Booking(data={"full_name": "Bob", "field_1_r": "Category B"}),
            ],
        ),
        Slot(
            id=501,
            start="2026-03-05T14:00",
            finish="2026-03-05T16:00",
            title="Afternoon Session",
            capacity=5,
            bookings=[
                Booking(data={"full_name": "Charlie", "field_1_r": "Category A"}),
            ],
        ),
    ]
    labels = {
        "start": "Begintijd",
        "finish": "Eindtijd",
        "title": "Titel",
        "full_name": "Naam",
        "field_1_r": "Wapen categorie",
    }
    fields = ["full_name", "field_1_r"]
    output = tmp_path / "test.pdf"

    generate_pdf(slots, fields, labels, output)

    assert output.exists()
    assert output.stat().st_size > 0
    # Verify it's a valid PDF
    with open(output, "rb") as f:
        assert f.read(5) == b"%PDF-"


def test_generate_jpeg(tmp_path: Path) -> None:
    slots = [
        Slot(
            id=500,
            start="2026-03-05T10:00",
            finish="2026-03-05T12:00",
            title="Morning Session",
            capacity=10,
            bookings=[
                Booking(data={"full_name": "Alice", "field_1_r": "Category A"}),
                Booking(data={"full_name": "Bob", "field_1_r": "Category B"}),
            ],
        ),
    ]
    labels = {"full_name": "Naam", "field_1_r": "Wapen categorie"}
    fields = ["full_name", "field_1_r"]
    output = tmp_path / "test.jpeg"

    generate_jpeg(slots, fields, labels, output)

    assert output.exists()
    assert output.stat().st_size > 0
    # Verify it's a valid JPEG
    with open(output, "rb") as f:
        assert f.read(2) == b"\xff\xd8"
