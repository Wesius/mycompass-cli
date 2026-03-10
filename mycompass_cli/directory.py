"""Search school directory for students, parents, faculty, and alumni."""

from __future__ import annotations

import json

from mycompass_cli.client import JSON_OUTPUT, api_get, get_client

DIRECTORIES = {
    "1306": "Students & Parents",
    "1116": "Faculty & Staff",
    "1115": "Alumni",
}


def run(directory_id: str | None = None, search_query: str = "") -> None:
    """Search a school directory or list available directories."""
    if not directory_id:
        if JSON_OUTPUT:
            print(json.dumps(DIRECTORIES, indent=2, default=str))
            return
        print("Available directories:")
        for did, name in DIRECTORIES.items():
            print(f"  {did}  {name}")
        return

    if directory_id not in DIRECTORIES:
        print(f"Unknown directory ID: {directory_id}")
        print("Available directories:")
        for did, name in DIRECTORIES.items():
            print(f"  {did}  {name}")
        return

    client = get_client()
    path = (
        f"/api/directory/directoryresultsget"
        f"?directoryId={directory_id}"
        f"&searchVal={search_query}"
        f"&facets="
        f"&searchAll=false"
    )
    data = api_get(client, path)
    results = data if isinstance(data, list) else []

    if JSON_OUTPUT:
        print(json.dumps(results, indent=2, default=str))
        return

    if not results:
        label = DIRECTORIES.get(directory_id) or directory_id
        print(f"No results in {label}.")
        return

    for person in results:
        first = person.get("FirstName") or ""
        last = person.get("LastName") or ""
        prefix = person.get("Prefix") or ""
        email = person.get("Email") or ""
        phone = person.get("OfficePhone") or ""
        grade = person.get("Grade") or ""
        dept = person.get("DepartmentDisplay") or ""
        grad_year = person.get("GradYear") or ""

        name_parts = [prefix, first, last]
        name = " ".join(p for p in name_parts if p)
        print(name)

        if email and person.get("PublishEmail"):
            print(f"  Email: {email}")
        if dept:
            print(f"  Department: {dept}")
        if grade:
            print(f"  Grade: {grade}")
        if grad_year:
            print(f"  Class of {grad_year}")
        if phone:
            print(f"  Phone: {phone}")
        print()
