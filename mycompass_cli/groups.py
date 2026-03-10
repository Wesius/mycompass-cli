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

ACTIVITY_DURATION = "185173"
ADVISORY_DURATION = "185174"


def _fetch_groups(client, endpoint: str, duration: str) -> list:
    """Fetch a group type from the API."""
    year_encoded = quote(SCHOOL_YEAR)
    path = (
        f"/api/datadirect/{endpoint}"
        f"?userId={USER_ID}"
        f"&schoolYearLabel={year_encoded}"
        f"&memberLevel=3"
        f"&persona={PERSONA_ID}"
        f"&durationId={duration}"
    )
    result = api_get(client, path)
    return result if isinstance(result, list) else []


def _fetch_community_groups(client) -> list:
    """Fetch community groups (no schoolYearLabel param)."""
    path = (
        f"/api/datadirect/ParentStudentUserCommunityGroupsGet"
        f"?userId={USER_ID}"
        f"&memberLevel=3"
        f"&persona={PERSONA_ID}"
        f"&durationId=0"
    )
    result = api_get(client, path)
    return result if isinstance(result, list) else []


def _print_group(group: dict) -> None:
    """Print a single group entry."""
    name = group.get("GroupName") or group.get("sectionidentifier") or "Unknown"
    teacher = (
        group.get("LeadTeacher")
        or group.get("OwnersName")
        or group.get("groupownername")
        or ""
    )

    print(f"  {name}")
    if teacher:
        print(f"    Teacher/Owner: {teacher}")


def run() -> None:
    """List student groups (activity, advisory, community)."""
    client = get_client()

    activity = _fetch_groups(
        client, "ParentStudentUserActivityGroupsGet", ACTIVITY_DURATION
    )
    advisory = _fetch_groups(
        client, "ParentStudentUserAdvisoryGroupsGet", ADVISORY_DURATION
    )
    community = _fetch_community_groups(client)

    if JSON_OUTPUT:
        data = {
            "activity": activity,
            "advisory": advisory,
            "community": community,
        }
        print(json.dumps(data, indent=2, default=str))
        return

    sections = [
        ("Activity Groups", activity),
        ("Advisory Groups", advisory),
    ]

    found_any = False

    for label, groups in sections:
        if groups:
            found_any = True
            print(f"{label}:")
            for g in groups:
                _print_group(g)
            print()

    if community:
        found_any = True
        print("Community Groups:")
        for g in community:
            _print_group(g)
        print()

    if not found_any:
        print("No groups found.")
