from __future__ import annotations

import json
from urllib.parse import quote

from mycompass_cli.client import (
    DURATION_ID,
    JSON_OUTPUT,
    PERSONA_ID,
    SCHOOL_YEAR,
    USER_ID,
    api_get,
    get_client,
)


def run() -> None:
    """List current classes."""
    client = get_client()
    year_encoded = quote(SCHOOL_YEAR)
    path = (
        f"/api/datadirect/ParentStudentUserClassesGet"
        f"?userId={USER_ID}"
        f"&schoolYearLabel={year_encoded}"
        f"&memberLevel=3"
        f"&persona={PERSONA_ID}"
        f"&durationList={DURATION_ID}"
        f"&markingPeriodId="
    )
    result = api_get(client, path)
    classes = result if isinstance(result, list) else []

    if JSON_OUTPUT:
        print(json.dumps(classes, indent=2, default=str))
        return

    if not classes:
        print("No classes found.")
        return

    for cls in classes:
        name = cls.get("sectionidentifier", "Unknown")
        teacher = cls.get("groupownername", "Unknown")
        email = cls.get("groupowneremail", "")
        room = cls.get("room", "")
        due_today = cls.get("assignmentduetoday", 0)
        active_today = cls.get("assignmentactivetoday", 0)
        overdue = cls.get("OverdueCount", 0)

        print(f"{name}")
        print(f"  Teacher: {teacher}" + (f" ({email})" if email else ""))
        if room:
            print(f"  Room: {room}")
        print(f"  Due today: {due_today}  Active: {active_today}  Overdue: {overdue}")
        print()
