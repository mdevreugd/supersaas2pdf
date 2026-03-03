"""CLI entry point for supersaas2pdf."""

import argparse
import datetime
import re
from pathlib import Path

import yaml

from supersaas2pdf.config import load_config
from supersaas2pdf.client import list_schedules, list_upcoming_dates, list_slots, get_field_labels, Slot
from supersaas2pdf.pdf import generate_pdf, generate_jpeg


def print_schedules(schedules: list) -> None:
    """Print a numbered list of schedules."""
    print(f"{'#':<4} {'ID':<12} {'Name'}")
    print(f"{'---':<4} {'---':<12} {'---'}")
    for i, schedule in enumerate(schedules, 1):
        print(f"{i:<4} {schedule.id:<12} {schedule.name}")


def pick_schedule(schedules: list) -> object:
    """Prompt the user to pick a schedule by number."""
    while True:
        try:
            choice = int(input(f"\nPick a schedule (1-{len(schedules)}): "))
            if 1 <= choice <= len(schedules):
                return schedules[choice - 1]
            print(f"Please enter a number between 1 and {len(schedules)}.")
        except ValueError:
            print("Please enter a valid number.")


DEFAULT_FIELDS = ["full_name"]
SEP = "    "


def _format_dt(iso: str) -> str:
    """Convert ISO datetime like '2026-03-05T19:30' to 'D/M/YYYY HH:MM'."""
    dt = datetime.datetime.fromisoformat(iso)
    return f"{dt.day}/{dt.month}/{dt.year} {dt.strftime('%H:%M')}"


def show_slots(slots: list[Slot], fields: list[str], labels: dict[str, str]) -> None:
    """Print a flat table of registrations with slot and booking fields."""
    if not slots:
        print("No events found.")
        return

    slot_labels = {
        "start": labels.get("start", "start"),
        "finish": labels.get("finish", "finish"),
        "title": labels.get("title", "title"),
    }
    header_names = [slot_labels["start"], slot_labels["finish"], slot_labels["title"]]
    header_names += [labels.get(f, f) for f in fields]
    header = SEP.join(header_names)
    print(header)
    print("-" * len(header))

    for slot in sorted(slots, key=lambda s: s.start):
        start = _format_dt(slot.start)
        finish = _format_dt(slot.finish)
        for b in slot.bookings:
            booking_values = [str(b.data.get(f, "")) for f in fields]
            print(SEP.join([start, finish, slot.title] + booking_values))


def pick_fields(slots: list[Slot], labels: dict[str, str]) -> list[str]:
    """Collect available booking fields from slots and let the user pick."""
    available: list[str] = []
    for slot in slots:
        for b in slot.bookings:
            for key in b.data:
                if key not in available:
                    available.append(key)

    if not available:
        return DEFAULT_FIELDS

    print(f"\n{'#':<4} {'Field':<20} {'Label'}")
    print(f"{'---':<4} {'---':<20} {'---'}")
    for i, f in enumerate(available, 1):
        label = labels.get(f, "")
        print(f"{i:<4} {f:<20} {label}")

    while True:
        raw = input(f"\nPick fields (comma-separated, e.g. 1,3,5): ").strip()
        try:
            indices = [int(x.strip()) for x in raw.split(",")]
            if all(1 <= idx <= len(available) for idx in indices):
                return [available[idx - 1] for idx in indices]
            print(f"Please enter numbers between 1 and {len(available)}.")
        except ValueError:
            print("Please enter valid numbers separated by commas.")


def pick_date(dates: list[datetime.date]) -> datetime.date:
    """Print upcoming dates and prompt the user to pick one."""
    print(f"\n{'#':<4} {'Date'}")
    print(f"{'---':<4} {'---'}")
    for i, d in enumerate(dates, 1):
        print(f"{i:<4} {d.strftime('%A %d/%m/%Y')}")

    while True:
        try:
            choice = int(input(f"\nPick a date (1-{len(dates)}): "))
            if 1 <= choice <= len(dates):
                return dates[choice - 1]
            print(f"Please enter a number between 1 and {len(dates)}.")
        except ValueError:
            print("Please enter a valid number.")


def export(
    schedule_name: str,
    schedule_id: int,
    date: datetime.date,
    fields: list[str],
    output_dir: Path,
) -> None:
    """Fetch registrations and export PDF + JPEG for one schedule and date."""
    labels = get_field_labels(schedule_id)
    slots = list_slots(schedule_id, date)

    has_bookings = any(slot.bookings for slot in slots)
    if not has_bookings:
        print(f"  No registrations for {date.strftime('%d/%m/%Y')}, skipping.")
        return

    show_slots(slots, fields, labels)

    safe_name = re.sub(r"[^\w\-]+", "_", schedule_name).strip("_")
    filename = f"{safe_name}_{date.isoformat()}.pdf"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / filename

    generate_pdf(slots, fields, labels, output_path)
    print(f"  PDF saved to {output_path}")

    jpeg_path = output_path.with_suffix(".jpeg")
    generate_jpeg(slots, fields, labels, jpeg_path)
    print(f"  JPEG saved to {jpeg_path}")


def run_batch(config_path: Path, output_dir_override: str | None = None) -> None:
    """Run batch export from a YAML config file."""
    with open(config_path) as f:
        cfg = yaml.safe_load(f)

    output_dir = Path(output_dir_override or cfg.get("output_dir", "output"))

    for entry in cfg.get("schedules", []):
        name = entry["name"]
        schedule_id = entry["schedule_id"]
        fields = entry.get("fields", DEFAULT_FIELDS)

        print(f"\n{'='*60}")
        print(f"{name} (ID: {schedule_id})")
        print(f"{'='*60}")

        dates = list_upcoming_dates(schedule_id)
        if not dates:
            print("  No upcoming events found.")
            continue

        date = dates[0]
        print(f"\n  {date.strftime('%A %d/%m/%Y')}:")
        export(name, schedule_id, date, fields, output_dir)


def run_interactive(args: argparse.Namespace) -> None:
    """Run the interactive CLI flow."""
    schedules = list_schedules()

    if not schedules:
        print("No schedules found.")
        return

    print_schedules(schedules)
    schedule = pick_schedule(schedules)

    if args.date:
        date = args.date
    else:
        dates = list_upcoming_dates(schedule.id)
        if not dates:
            print("No upcoming events found.")
            return
        date = pick_date(dates)

    labels = get_field_labels(schedule.id)
    slots = list_slots(schedule.id, date)

    has_bookings = any(slot.bookings for slot in slots)
    if not has_bookings:
        print(f"No registrations found for {schedule.name} on {date.strftime('%d/%m/%Y')}.")
        return

    if args.fields:
        fields = args.fields
    else:
        fields = pick_fields(slots, labels)

    output_dir = Path(args.output_dir)
    export(schedule.name, schedule.id, date, fields, output_dir)


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch SuperSaaS registrations.")
    parser.add_argument(
        "--batch",
        type=str,
        metavar="CONFIG",
        help="Run batch export from a YAML config file",
    )
    parser.add_argument(
        "--date",
        type=lambda s: datetime.date.fromisoformat(s),
        help="Date to show registrations for (YYYY-MM-DD)",
    )
    parser.add_argument(
        "--fields",
        type=lambda s: [f.strip() for f in s.split(",")],
        default=None,
        help="Comma-separated booking fields to display (default: full_name)",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="output",
        help="Directory for PDF output (default: output/)",
    )
    args = parser.parse_args()

    load_config()

    if args.batch:
        run_batch(Path(args.batch), args.output_dir if args.output_dir != "output" else None)
    else:
        run_interactive(args)


if __name__ == "__main__":
    main()
