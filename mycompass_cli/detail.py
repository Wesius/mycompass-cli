from __future__ import annotations

import json

import httpx

from mycompass_cli.client import JSON_OUTPUT, api_get, get_client, strip_html


def run(assignment_id: int) -> None:
    """Show details for a specific assignment."""
    client = get_client()
    try:
        result = api_get(
            client, f"/api/assignment2/read/{assignment_id}/?format=json"
        )
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 404:
            print("Assignment not found.")
            return
        raise
    data: dict = result if isinstance(result, dict) else {}

    if not data or "ShortDescription" not in data:
        print("Assignment not found.")
        return

    if JSON_OUTPUT:
        print(json.dumps(data, indent=2, default=str))
        return

    title = strip_html(data.get("ShortDescription", "Untitled"))
    long_desc = data.get("LongDescription", "")
    assign_type = data.get("AssignmentType", "Unknown")
    max_points = data.get("MaxPoints", 0)
    extra_credit = data.get("ExtraCredit", False)
    inc_gradebook = data.get("IncGradeBook", False)
    on_paper = data.get("OnPaperSubmission", False)
    dropbox = data.get("DropboxInd", False)

    section_links: list[dict] = data.get("SectionLinks", [])
    class_name = "Unknown"
    assign_date = ""
    due_date = ""
    due_time = ""
    if section_links:
        link = section_links[0]
        section = link.get("Section", {})
        class_name = section.get("Name", "Unknown") if isinstance(section, dict) else "Unknown"  # noqa: E501
        assign_date = link.get("AssignmentDate", "")
        due_date = link.get("DueDate", "")
        due_time = link.get("DueTime", "")

    print(f"{title}")
    print(f"  Class: {class_name}")
    print(f"  Type: {assign_type}")
    print(f"  Points: {max_points}{' (Extra Credit)' if extra_credit else ''}")
    print(f"  Assigned: {assign_date}")
    print(f"  Due: {due_date}" + (f" at {due_time}" if due_time else ""))
    print(f"  In Gradebook: {'Yes' if inc_gradebook else 'No'}")
    sub = "Dropbox" if dropbox else ("On Paper" if on_paper else "None")
    print(f"  Submission: {sub}")
    print()

    if long_desc and long_desc.strip():
        print("Description:")
        print(f"  {strip_html(long_desc)}")
    else:
        print("No detailed description.")
