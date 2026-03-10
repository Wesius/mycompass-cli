"""Calendar command: show schedule, assignments, and events for a date range."""

from __future__ import annotations

import json
from datetime import datetime, timedelta

import httpx

from mycompass_cli.client import (
    EXCLUDED_CLASSES,
    EXCLUDED_TYPES,
    JSON_OUTPUT,
    USER_ID,
    api_get,
    api_post,
    get_client,
    strip_html,
)


def _get_calendar_filters(
    client: httpx.Client,
    start: str,
    end: str,
) -> dict[str, str]:
    """Fetch calendar list and build filter strings for each calendar type."""
    path = (
        f"/api/mycalendar/list/"
        f"?startDate={start}&endDate={end}"
        f"&settingsTypeId=1&calendarSetId=1&recentFilterSave=false"
    )
    cals = api_get(client, path)
    if not isinstance(cals, list):
        return {}

    filters: dict[str, str] = {}
    for cal in cals:
        preset_type = cal.get("PresetTypeId", 0)
        if not cal.get("Selected"):
            continue
        sub_filters = cal.get("Filters") or []
        selected = [str(f["CalendarId"]) for f in sub_filters if f.get("Selected")]
        if selected:
            key = str(preset_type)
            existing = filters.get(key, "")
            combined = ",".join(selected)
            filters[key] = f"{existing},{combined}" if existing else combined
        elif cal.get("CalendarId"):
            key = str(preset_type)
            existing = filters.get(key, "")
            cid = str(cal["CalendarId"])
            filters[key] = f"{existing},{cid}" if existing else cid

    return filters


def _fetch_schedule(
    client: httpx.Client,
    start: str,
    end: str,
) -> list[dict]:
    body = {
        "bulkURL": "mycalendar/schedule",
        "startDate": start,
        "endDate": end,
        "scheduleString": f"{USER_ID}_2",
        "recentSave": False,
    }
    result = api_post(client, "/api/mycalendar/schedule", body)
    return result if isinstance(result, list) else []


def _fetch_assignments(
    client: httpx.Client,
    start: str,
    end: str,
    filter_string: str,
) -> list[dict]:
    if not filter_string:
        return []
    body = {
        "bulkURL": "mycalendar/assignments",
        "startDate": start,
        "endDate": end,
        "filterString": filter_string,
        "recentSave": False,
    }
    result = api_post(client, "/api/mycalendar/assignments", body)
    return result if isinstance(result, list) else []


def _parse_date(date_str: str) -> datetime | None:
    for fmt in ("%m/%d/%Y %I:%M %p", "%m/%d/%Y %I:%M:%S %p", "%m/%d/%Y %H:%M:%S"):
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    try:
        return datetime.strptime(date_str.split(" ")[0], "%m/%d/%Y")
    except ValueError:
        return None


def _format_date_range(start_dt: datetime, end_dt: datetime) -> tuple[str, str]:
    return (
        start_dt.strftime("%m/%d/%Y"),
        end_dt.strftime("%m/%d/%Y"),
    )


def _is_excluded(item: dict) -> bool:
    group = item.get("GroupName") or item.get("Title") or ""
    atype = item.get("AssignmentType") or ""
    return any(ex in group for ex in EXCLUDED_CLASSES) or atype in EXCLUDED_TYPES


def run(date_str: str | None = None, days: int = 7) -> None:
    """Show calendar for a date range (default: 7 days from given date)."""
    if date_str:
        try:
            start_dt = datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            print(f"Invalid date format: {date_str}. Use YYYY-MM-DD.")
            return
    else:
        start_dt = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

    end_dt = start_dt + timedelta(days=days)
    start_fmt, end_fmt = _format_date_range(start_dt, end_dt)

    client = get_client()
    filters = _get_calendar_filters(client, start_fmt, end_fmt)
    schedule = _fetch_schedule(client, start_fmt, end_fmt)
    assign_filter = filters.get("4", "")
    assignments = _fetch_assignments(client, start_fmt, end_fmt, assign_filter)

    # Group everything by date
    by_date: dict[str, dict[str, list]] = {}
    for item in schedule:
        sd = item.get("StartDate") or ""
        dt = _parse_date(sd)
        if not dt:
            continue
        day_key = dt.strftime("%Y-%m-%d")
        if day_key not in by_date:
            by_date[day_key] = {"schedule": [], "assignments": []}
        by_date[day_key]["schedule"].append(item)

    for item in assignments:
        if _is_excluded(item):
            continue
        dd = item.get("DateDue") or ""
        dt = _parse_date(dd)
        if not dt:
            continue
        day_key = dt.strftime("%Y-%m-%d")
        if day_key not in by_date:
            by_date[day_key] = {"schedule": [], "assignments": []}
        by_date[day_key]["assignments"].append(item)

    if JSON_OUTPUT:
        payload = {"start": start_fmt, "end": end_fmt, "days": by_date}
        print(json.dumps(payload, indent=2, default=str))
        return

    if not by_date:
        print("No calendar events found for this period.")
        return

    for day_key in sorted(by_date.keys()):
        day_dt = datetime.strptime(day_key, "%Y-%m-%d")
        print(f"\n{'=' * 50}")
        print(f"  {day_dt.strftime('%A, %B %d, %Y')}")
        print(f"{'=' * 50}")

        data = by_date[day_key]

        all_day = [s for s in data["schedule"] if s.get("AllDay")]
        timed = [s for s in data["schedule"] if not s.get("AllDay")]
        timed.sort(key=lambda s: _parse_date(s.get("StartDate", "")) or day_dt)

        if all_day:
            for item in all_day:
                title = item.get("Title") or "Untitled"
                print(f"  ** {title}")

        if timed:
            print()
            for item in timed:
                title = item.get("Title") or "Untitled"
                sd = _parse_date(item.get("StartDate", ""))
                ed = _parse_date(item.get("EndDate", ""))
                time_str = ""
                if sd:
                    time_str = sd.strftime("%-I:%M%p").lower()
                    if ed:
                        time_str += f"-{ed.strftime('%-I:%M%p').lower()}"
                att = item.get("AttendanceDesc") or ""
                att_str = f" [{att}]" if att and att != "--" else ""
                print(f"  {time_str:18s} {title}{att_str}")

        if data["assignments"]:
            print("\n  Assignments due:")
            for a in data["assignments"]:
                title = strip_html(a.get("Title") or "Untitled")
                group = a.get("GroupName") or ""
                atype = a.get("AssignmentType") or ""
                aid = a.get("AssignmentId") or ""
                type_str = f" ({atype})" if atype else ""
                print(f"    [{aid}] {group}: {title}{type_str}")
