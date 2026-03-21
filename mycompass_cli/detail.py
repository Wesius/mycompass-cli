from __future__ import annotations

import json

import httpx

from mycompass_cli.client import (
    JSON_OUTPUT,
    PERSONA_ID,
    USER_ID,
    api_get,
    get_client,
    strip_html,
)


def _resolve_index_id(
    client: httpx.Client, assignment_id: int,
) -> int | None:
    """Look up assignment_index_id from assignment_id."""
    result = api_get(
        client,
        "/api/DataDirect/AssignmentCenterAssignments/"
        "?format=json&filter=2"
        "&dateStart=8%2F1%2F2025&dateEnd=6%2F30%2F2026"
        f"&persona={PERSONA_ID}&statusList=&sectionList=",
    )
    if isinstance(result, list):
        for a in result:
            if a.get("assignment_id") == assignment_id:
                return a.get("assignment_index_id")
    return None


def run(assignment_id: int) -> None:
    """Show details for a specific assignment."""
    client = get_client()
    try:
        result = api_get(
            client, f"/api/assignment2/read/{assignment_id}/?format=json",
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

    # Resolve index ID and fetch student-specific data
    index_id = _resolve_index_id(client, assignment_id)
    student_data: dict = {}
    if index_id:
        try:
            student_data = api_get(
                client,
                f"/api/assignment2/UserAssignmentDetailsGetAllStudentData"
                f"?assignmentIndexId={index_id}"
                f"&studentUserId={USER_ID}&personaId={PERSONA_ID}",
            )
            if not isinstance(student_data, dict):
                student_data = {}
        except Exception:
            student_data = {}

    if JSON_OUTPUT:
        combined = {**data}
        if student_data:
            combined["StudentData"] = student_data
        print(json.dumps(combined, indent=2, default=str))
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
        class_name = (
            section.get("Name", "Unknown")
            if isinstance(section, dict)
            else "Unknown"
        )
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

    # Student-specific: grade, status, submissions
    grade_data = student_data.get("AssignmentGrade", {})
    if grade_data:
        grade = grade_data.get("Grade", "")
        comment = grade_data.get("GradedComment", "")
        missing = grade_data.get("Missing", False)
        late = grade_data.get("Late", False)
        exempt = grade_data.get("Exempt", False)
        incomplete = grade_data.get("Incomplete", False)
        collected = grade_data.get("Collected", False)
        submitted = grade_data.get("LastSubmitDate")

        flags = []
        if missing:
            flags.append("MISSING")
        if late:
            flags.append("LATE")
        if exempt:
            flags.append("EXEMPT")
        if incomplete:
            flags.append("INCOMPLETE")

        print()
        if grade:
            print(f"  Grade: {grade}/{max_points}")
        if comment:
            print(f"  Comment: {strip_html(comment)}")
        if flags:
            print(f"  Flags: {', '.join(flags)}")
        if submitted:
            print(f"  Last submitted: {submitted}")
        elif dropbox and not collected:
            print("  Status: Not yet submitted")

    submissions: list[dict] = student_data.get("SubmissionResults", [])
    if submissions:
        print()
        print(f"--- Submissions ({len(submissions)}) ---")
        for sub_item in submissions:
            filename = sub_item.get("FileName", "")
            submit_date = sub_item.get("LastSubmitDate", "")
            dl_url = sub_item.get("DownloadUrl", "")
            print(f"  {filename}")
            if submit_date:
                print(f"    Submitted: {submit_date}")
            if dl_url:
                print(f"    {dl_url}")

    # Teacher-provided attachments
    dl_items: list[dict] = data.get("DownloadItems") or []
    lk_items: list[dict] = data.get("LinkItems") or []

    if dl_items:
        print()
        print(f"--- Attachments ({len(dl_items)}) ---")
        for dl in dl_items:
            desc = dl.get("ShortDescription") or dl.get("FileName", "")
            url = dl.get("DownloadUrl", "")
            print(f"  {desc}")
            if url:
                print(f"    {url}")

    if lk_items:
        print()
        print(f"--- Links ({len(lk_items)}) ---")
        for lk in lk_items:
            desc = lk.get("ShortDescription", "")
            url = lk.get("Url", "")
            print(f"  {desc}")
            if url:
                print(f"    {url}")

    print()
    if long_desc and long_desc.strip():
        print("Description:")
        print(f"  {strip_html(long_desc)}")
    else:
        print("No detailed description.")
