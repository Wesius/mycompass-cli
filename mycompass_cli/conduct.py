"""View conduct/infraction summary."""

from __future__ import annotations

import json
from urllib.parse import quote

from mycompass_cli.client import (
    JSON_OUTPUT,
    LEVEL_NUM,
    PERSONA_ID,
    SCHOOL_YEAR,
    USER_ID,
    api_get,
    get_client,
)


def run() -> None:
    """Print conduct summary for the current school year."""
    client = get_client()
    year_enc = quote(SCHOOL_YEAR)
    path = (
        f"/api/datadirect/ParentStudentUserConduct/"
        f"?studentUserId={USER_ID}"
        f"&viewerPersonaId={PERSONA_ID}"
        f"&schoolYearLabel={year_enc}"
        f"&levelNum={LEVEL_NUM}"
    )
    data = api_get(client, path)

    if JSON_OUTPUT:
        print(json.dumps(data, indent=2, default=str))
        return

    if not data:
        print("No conduct issues.")
        return

    record = data[0] if isinstance(data, list) else data
    total = record.get("infraction_total") or 0
    points = record.get("infraction_points_total") or 0
    label = record.get("total_points_label", "Total points")

    if total == 0:
        print("No conduct issues.")
    else:
        print(f"Infractions: {total}")
        print(f"Points: {points}")
        print(f"({label})")
