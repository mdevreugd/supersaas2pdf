"""Tests for supersaas2pdf.client."""

import datetime
from unittest.mock import patch, MagicMock

from SuperSaaS.Models.Schedule import Schedule

from supersaas2pdf.client import list_schedules, list_upcoming_dates, list_slots


@patch("supersaas2pdf.client.Client")
def test_list_schedules(mock_client_cls: MagicMock) -> None:
    fake_schedules = [
        Schedule({"id": 101, "name": "Yoga Class"}),
        Schedule({"id": 202, "name": "Tennis Court"}),
    ]
    mock_client_cls.instance().schedules.list.return_value = fake_schedules

    result = list_schedules()

    assert result == fake_schedules
    assert len(result) == 2
    assert result[0].id == 101
    assert result[0].name == "Yoga Class"
    assert result[1].id == 202
    assert result[1].name == "Tennis Court"
    mock_client_cls.instance().schedules.list.assert_called_once()


@patch("supersaas2pdf.client.Client")
def test_list_slots(mock_client_cls: MagicMock) -> None:
    mock_client_cls.instance().get.return_value = {
        "slots": [
            {
                "id": 500,
                "start": "2026-03-05T10:00",
                "finish": "2026-03-05T12:00",
                "title": "Morning Session",
                "capacity": 10,
                "bookings": [
                    {"id": 1, "slot_id": 500, "full_name": "Alice", "created_by": "alice@example.com"},
                    {"id": 2, "slot_id": 500, "full_name": "Bob", "created_by": "bob@example.com"},
                ],
            },
            {
                "id": 501,
                "start": "2026-03-05T14:00",
                "finish": "2026-03-05T16:00",
                "title": "Afternoon Session",
                "capacity": 5,
                "bookings": [
                    {"id": 3, "slot_id": 501, "full_name": "Charlie", "created_by": "charlie@example.com"},
                ],
            },
        ]
    }

    date = datetime.date(2026, 3, 5)
    slots = list_slots(schedule_id=101, date=date)

    assert len(slots) == 2
    assert slots[0].title == "Morning Session"
    assert len(slots[0].bookings) == 2
    assert slots[0].bookings[0].full_name == "Alice"
    assert slots[0].bookings[1].full_name == "Bob"
    assert slots[1].title == "Afternoon Session"
    assert len(slots[1].bookings) == 1
    assert slots[1].bookings[0].full_name == "Charlie"
    assert slots[0].bookings[0].data["created_by"] == "alice@example.com"

    mock_client_cls.instance().get.assert_called_once_with(
        "/range/101",
        {
            "from": "2026-03-05 00:00:00",
            "to": "2026-03-05 23:59:59",
            "slot": "true",
            "form": "true",
        },
    )


@patch("supersaas2pdf.client.Client")
def test_list_upcoming_dates(mock_client_cls: MagicMock) -> None:
    mock_client_cls.instance().get.return_value = {
        "slots": [
            {"id": 1, "start": "2026-03-05T10:00"},
            {"id": 2, "start": "2026-03-05T14:00"},
            {"id": 3, "start": "2026-03-12T10:00"},
        ]
    }

    dates = list_upcoming_dates(schedule_id=101)

    assert len(dates) == 2
    assert dates[0] == datetime.date(2026, 3, 5)
    assert dates[1] == datetime.date(2026, 3, 12)


@patch("supersaas2pdf.client.Client")
def test_list_upcoming_dates_empty(mock_client_cls: MagicMock) -> None:
    mock_client_cls.instance().get.return_value = {"slots": []}

    dates = list_upcoming_dates(schedule_id=101)

    assert dates == []


@patch("supersaas2pdf.client.Client")
def test_list_slots_empty(mock_client_cls: MagicMock) -> None:
    mock_client_cls.instance().get.return_value = {"slots": []}

    date = datetime.date(2026, 3, 5)
    slots = list_slots(schedule_id=101, date=date)

    assert slots == []
