from __future__ import annotations

import json

from mycompass_cli.client import JSON_OUTPUT, USER_ID, api_get, get_client


def run() -> None:
    """Show student profile, grade history, and account info."""
    client = get_client()

    context = api_get(client, "/api/webapp/context")
    if not isinstance(context, dict):
        print("Could not load profile context.")
        return

    user = context.get("UserInfo") or {}
    first = user.get("NickName") or user.get("FirstName") or ""
    middle = user.get("MiddleName") or ""
    last = user.get("LastName") or ""
    display = user.get("StudentDisplay") or f"{first} {last}"
    gender = user.get("GenderDesc") or ""
    student_info = user.get("StudentInfo") or {}
    grad_year = student_info.get("GradYear") or ""
    insert_date = user.get("InsertDate") or ""

    # Restrictions
    hold = api_get(
        client,
        f"/api/HoldGroup/ActiveUserRestrictionMessages"
        f"?restrictionType=AccessingGrades"
        f"&studentId={USER_ID}&format=1",
    )

    # Profile tabs
    tabs = api_get(
        client,
        f"/api/user/profiletabs?showuserid={USER_ID}&personaId=2",
    )

    # Grade history
    grades = api_get(client, "/api/datadirect/StudentGradeLevelList/")

    calendars = context.get("Calendars")
    groups = context.get("Groups")

    if JSON_OUTPUT:
        data = {
            "user_info": user,
            "restrictions": hold if isinstance(hold, dict) else {},
            "profile_tabs": tabs if isinstance(tabs, list) else [],
            "grade_history": grades if isinstance(grades, list) else [],
            "calendars": calendars if isinstance(calendars, list) else [],
            "group_count": len(groups) if isinstance(groups, list) else 0,
        }
        print(json.dumps(data, indent=2, default=str))
        return

    print(display)
    parts = []
    if first and middle:
        parts.append(f"Full name: {first} {middle} {last}")
    if gender:
        parts.append(f"Gender: {gender}")
    if grad_year:
        parts.append(f"Class of {grad_year}")
    if insert_date:
        parts.append(f"Account created: {insert_date}")
    for p in parts:
        print(f"  {p}")

    if isinstance(hold, dict) and hold.get("IsRestricted"):
        print("\n  ** GRADE RESTRICTION ACTIVE **")

    if isinstance(tabs, list) and tabs:
        enabled = [t["Key"] for t in tabs if t.get("Value")]
        disabled = [t["Key"] for t in tabs if not t.get("Value")]
        print(f"\n  Tabs enabled: {', '.join(enabled)}")
        if disabled:
            print(f"  Tabs disabled: {', '.join(disabled)}")

    if isinstance(grades, list) and grades:
        print("\nGrade History:")
        for g in grades:
            level = g.get("GradeLevel", "")
            year = g.get("SchoolYearLabel", "")
            current = " (current)" if g.get("CurrentInd") else ""
            dorm = g.get("AllDorms", "")
            advisors = g.get("AdvisorsOnProfile", "")
            emails = g.get("AdvisorsEmailOnProfile", "")

            print(f"\n  {level} — {year}{current}")
            if dorm:
                print(f"    Dorm: {dorm}")
            if advisors:
                print(f"    Advisors: {advisors}")
            if emails:
                print(f"    Emails: {emails}")

    if isinstance(calendars, list) and calendars:
        print(f"\nSchool Calendars ({len(calendars)}):")
        for cal in calendars:
            title = cal.get("title", "")
            vid = cal.get("view_id", "")
            print(f"  [{vid}] {title}")

    if isinstance(groups, list):
        print(f"\nEnrolled groups: {len(groups)}")
