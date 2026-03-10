from __future__ import annotations

import json
from datetime import date, datetime, timedelta

import httpx

from mycompass_cli.client import JSON_OUTPUT, PERSONA_ID, USER_ID, api_get, get_client


def _format_time(t: str) -> str:
    """Convert 24h or ISO time string to 'h:MM AM/PM' format."""
    for fmt in ("%I:%M %p", "%H:%M", "%Y-%m-%dT%H:%M:%S"):
        try:
            dt = datetime.strptime(t.strip(), fmt)
            return dt.strftime("%-I:%M %p")
        except ValueError:
            continue
    return t.strip()


def _get_day_label(client: httpx.Client, d: date) -> str:
    """Fetch the day type label (e.g. 'EVEN periods - Day 4') for a given date."""
    date_str = d.strftime("%-m/%-d/%Y")
    path = (
        f"/api/schedule/ScheduleCurrentDayAnnouncmentParentStudent/"
        f"?mydayDate={date_str}&viewerId={USER_ID}&viewerPersonaId={PERSONA_ID}"
    )
    items = api_get(client, path)
    if isinstance(items, list):
        for item in items:
            label = item.get("DayLabel", "")
            if label:
                return label
    return ""


def _get_schedule(client: httpx.Client, d: date) -> list[dict]:
    """Fetch the schedule items for a given date."""
    date_str = d.strftime("%-m/%-d/%Y")
    path = (
        f"/api/schedule/MyDayCalendarStudentList/"
        f"?scheduleDate={date_str}&personaId={PERSONA_ID}"
    )
    items = api_get(client, path)
    return items if isinstance(items, list) else []


def run(target_date: str | None = None) -> None:
    """Print the schedule for a single day."""
    if target_date:
        try:
            d = date.fromisoformat(target_date)
        except ValueError:
            print("Invalid date format. Use YYYY-MM-DD.")
            return
    else:
        d = date.today()

    client = get_client()

    day_label = _get_day_label(client, d)
    items = _get_schedule(client, d)

    if JSON_OUTPUT:
        payload = {"date": d.isoformat(), "day_label": day_label, "schedule": items}
        print(json.dumps(payload, indent=2, default=str))
        return

    header = d.strftime("%A, %B %-d, %Y")
    if day_label:
        header += f" - {day_label}"
    print(header)
    print("-" * len(header))

    if not items:
        print("No classes scheduled.")
        return

    for item in items:
        start = _format_time(item.get("MyDayStartTime", ""))
        end = _format_time(item.get("MyDayEndTime", ""))
        course = item.get("CourseTitle", "Unknown")
        block = item.get("Block", "")
        canceled = item.get("CanceledInd", False)
        teacher = item.get("Contact", "")
        building = item.get("BuildingName", "")
        room = item.get("RoomNumber", "")

        line = f"  {start} - {end}  {course}"
        if block:
            line += f" ({block})"
        if canceled:
            line += " [CANCELED]"
        print(line)

        location_parts = []
        if teacher:
            location_parts.append(teacher)
        loc = f"{building} {room}".strip()
        if loc:
            location_parts.append(loc)
        if location_parts:
            print(f"    {' | '.join(location_parts)}")


def run_week() -> None:
    """Print the schedule for the rest of the work week (today through Friday)."""
    today = date.today()
    friday_offset = 4 - today.weekday()  # 4 = Friday
    if friday_offset < 0:
        print("No remaining weekdays this week.")
        return

    if JSON_OUTPUT:
        client = get_client()
        week_data = []
        for i in range(friday_offset + 1):
            d = today + timedelta(days=i)
            if d.weekday() >= 5:
                continue
            day_label = _get_day_label(client, d)
            items = _get_schedule(client, d)
            entry = {"date": d.isoformat(), "day_label": day_label, "schedule": items}
            week_data.append(entry)
        print(json.dumps(week_data, indent=2, default=str))
        return

    first = True
    for i in range(friday_offset + 1):
        d = today + timedelta(days=i)
        if d.weekday() >= 5:  # skip weekends
            continue
        if not first:
            print()
        run(d.isoformat())
        first = False
