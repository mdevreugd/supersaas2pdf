"""SuperSaaS API wrapper."""

import datetime
from dataclasses import dataclass, field

from SuperSaaS.Client import Client
from SuperSaaS.Models.Schedule import Schedule


@dataclass
class Booking:
    """A single registration/booking. All API fields are stored in `data`."""
    data: dict

    def __getattr__(self, name: str) -> object:
        if name != "data" and name in self.data:
            return self.data[name]
        raise AttributeError(f"Booking has no field '{name}'")


@dataclass
class Slot:
    id: int
    start: str
    finish: str
    title: str
    capacity: int
    bookings: list[Booking] = field(default_factory=list)


def list_schedules() -> list[Schedule]:
    """Fetch all schedules from the SuperSaaS account."""
    return Client.instance().schedules.list()


def get_field_labels(schedule_id: int) -> dict[str, str]:
    """Fetch field labels for a schedule. Returns a mapping of field key to label."""
    field_list = Client.instance().schedules.field_list(schedule_id)
    labels: dict[str, str] = {}
    for f in field_list:
        if hasattr(f, "name") and hasattr(f, "label"):
            labels[f.name] = f.label
    return labels


def list_upcoming_dates(schedule_id: int) -> list[datetime.date]:
    """Fetch upcoming event dates for a schedule."""
    client = Client.instance()

    now = datetime.datetime.now()
    to = now + datetime.timedelta(days=90)

    path = f"/range/{schedule_id}"
    query = {
        "from": now.strftime("%Y-%m-%d %H:%M:%S"),
        "to": to.strftime("%Y-%m-%d %H:%M:%S"),
    }
    raw = client.get(path, query)

    dates: list[datetime.date] = []
    for s in raw.get("slots", []):
        start = s.get("start", "")
        if start:
            dt = datetime.datetime.fromisoformat(start).date()
            if dt not in dates:
                dates.append(dt)

    return sorted(dates)


def list_slots(schedule_id: int, date: datetime.date) -> list[Slot]:
    """Fetch event slots with their registrations for a schedule on a given date."""
    client = Client.instance()

    start = datetime.datetime.combine(date, datetime.time.min)
    to = datetime.datetime.combine(date, datetime.time(23, 59, 59))

    path = f"/range/{schedule_id}"
    query = {
        "from": start.strftime("%Y-%m-%d %H:%M:%S"),
        "to": to.strftime("%Y-%m-%d %H:%M:%S"),
        "slot": "true",
        "form": "true",
    }
    raw = client.get(path, query)

    slots = []
    for s in raw.get("slots", []):
        bookings = [Booking(data=b) for b in s.get("bookings", [])]
        slots.append(Slot(
            id=s["id"],
            start=s.get("start", ""),
            finish=s.get("finish", ""),
            title=s.get("title", ""),
            capacity=s.get("capacity", 0),
            bookings=bookings,
        ))

    return slots
