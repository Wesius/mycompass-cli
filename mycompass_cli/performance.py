"""View performance records (report cards and awards)."""

from __future__ import annotations

import json
from collections import defaultdict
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
    """Print performance records for the current school year."""
    client = get_client()
    year_enc = quote(SCHOOL_YEAR)
    path = (
        f"/api/datadirect/ParentStudentUserPerformance/"
        f"?userId={USER_ID}"
        f"&personaId={PERSONA_ID}"
        f"&schoolYearLabel={year_enc}"
    )
    data = api_get(client, path)

    if not isinstance(data, list):
        data = [data] if isinstance(data, dict) else []

    if JSON_OUTPUT:
        print(json.dumps(data, indent=2, default=str))
        return

    if not data:
        print("No performance records.")
        return

    grouped: dict[str, list[dict]] = defaultdict(list)
    for record in data:
        ptype = record.get("performance_type", "Other")
        grouped[ptype].append(record)

    if "Report" in grouped:
        print("Report Cards:")
        for r in grouped["Report"]:
            desc = r.get("performance_description", "")
            term = r.get("Term")
            suffix = f" ({term})" if term else ""
            print(f"  {desc}{suffix}")

    if "Awards" in grouped:
        if "Report" in grouped:
            print()
        print("Awards:")
        for r in grouped["Awards"]:
            desc = r.get("performance_description", "")
            term = r.get("Term")
            suffix = f" ({term})" if term else ""
            print(f"  {desc}{suffix}")

    for ptype, records in grouped.items():
        if ptype in ("Report", "Awards"):
            continue
        print(f"\n{ptype}:")
        for r in records:
            desc = r.get("performance_description", "")
            term = r.get("Term")
            suffix = f" ({term})" if term else ""
            print(f"  {desc}{suffix}")
