"""View attendance records."""

from __future__ import annotations

import json
from urllib.parse import quote

from mycompass_cli.client import (
    JSON_OUTPUT,
    PERSONA_ID,
    SCHOOL_YEAR,
    USER_ID,
    api_get,
    get_client,
)


def run() -> None:
    """Print attendance summary for the current school year."""
    client = get_client()
    year_enc = quote(SCHOOL_YEAR)
    path = (
        f"/api/datadirect/ParentStudentUserAttendance/"
        f"?userId={USER_ID}"
        f"&personaId={PERSONA_ID}"
        f"&schoolYearLabel={year_enc}"
    )
    data = api_get(client, path)

    if JSON_OUTPUT:
        print(json.dumps(data, indent=2, default=str))
        return

    if not data:
        print("No attendance records.")
        return

    for record in data:
        category = record.get("category_description", "Unknown")
        count = record.get("excuse_count", 0)
        print(f"{category}: {count}")
