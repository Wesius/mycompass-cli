from __future__ import annotations

import json

from mycompass_cli.client import (
    EXCLUDED_CLASSES,
    EXCLUDED_TYPES,
    JSON_OUTPUT,
    api_get,
    get_client,
    strip_html,
)

SECTIONS = [
    "Missing",
    "Overdue",
    "DueToday",
    "DueTomorrow",
    "DueThisWeek",
    "DueNextWeek",
    "DueAfterNextWeek",
]

SECTION_LABELS = {
    "Missing": "Missing",
    "Overdue": "Overdue",
    "DueToday": "Due Today",
    "DueTomorrow": "Due Tomorrow",
    "DueThisWeek": "Due This Week",
    "DueNextWeek": "Due Next Week",
    "DueAfterNextWeek": "Due After Next Week",
}


def _filter_assignments(assignments: list[dict]) -> list[dict]:
    return [
        a
        for a in assignments
        if a.get("GroupName", "") not in EXCLUDED_CLASSES
        and a.get("AssignmentType", "") not in EXCLUDED_TYPES
    ]


def _print_assignment(a: dict) -> None:
    name = strip_html(a.get("ShortDescription", ""))
    group = a.get("GroupName", "")
    atype = a.get("AssignmentType", "")
    points = a.get("MaxPoints") or 0
    due = a.get("DateDue", "")
    aid = a.get("AssignmentId", "")
    print(f"  {name}")
    print(f"    {group} | {atype} | {points} pts | Due: {due} | ID: {aid}")


def run() -> None:
    client = get_client()
    response = api_get(
        client,
        "/api/assignment2/StudentAssignmentCenterGet?displayByDueDate=true",
    )
    if not isinstance(response, dict):
        print("Unexpected response")
        return
    data: dict[str, list[dict]] = response

    total = 0
    output_lines: list[tuple[str, list[dict]]] = []

    for section in SECTIONS:
        raw = data.get(section, [])
        filtered = _filter_assignments(raw)
        if filtered:
            output_lines.append((section, filtered))
            total += len(filtered)

    if JSON_OUTPUT:
        result = {
            SECTION_LABELS.get(section, section): assignments
            for section, assignments in output_lines
        }
        print(json.dumps(result, indent=2, default=str))
        return

    if total == 0:
        print("No upcoming assignments.")
        return

    for section, assignments in output_lines:
        label = SECTION_LABELS.get(section, section)
        print(f"\n--- {label} ({len(assignments)}) ---")
        for a in assignments:
            _print_assignment(a)
