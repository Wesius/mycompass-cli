from __future__ import annotations

import json
import re

from mycompass_cli.client import JSON_OUTPUT, api_get, get_client, strip_html


def run(section_id: int, show_roster: bool = False) -> None:
    """Show class page details for a given sectionId."""
    client = get_client()

    # 1. Get section info (and the leadSectionId)
    info_list = api_get(
        client,
        f"/api/datadirect/SectionInfoView/"
        f"?format=json&sectionId={section_id}&associationId=1",
    )
    if not isinstance(info_list, list) or not info_list:
        print("Class not found.")
        return

    info = info_list[0]
    lead_section_id = info.get("Id")
    if not lead_section_id:
        print("Class not found.")
        return

    group_name = info.get("GroupName", "Unknown")
    block = info.get("Block", "")
    room = info.get("Room", "")
    level = info.get("Level", "")
    teacher = info.get("Teacher", "")
    teacher_email = ""
    description_html = info.get("Description", "")

    # 2. Text/Description (instructor info)
    text_list = api_get(
        client,
        f"/api/text/forsection/{lead_section_id}/"
        f"?format=json&contextLabelId=2",
    )
    instructor_text = ""
    if isinstance(text_list, list) and text_list:
        long_text = text_list[0].get("LongText", "")
        if long_text:
            instructor_text = strip_html(long_text)

    # Try to extract teacher email from instructor text or description
    if instructor_text:
        email_match = re.search(
            r"[\w.+-]+@ransomeverglades\.org",
            instructor_text,
        )
        if email_match:
            teacher_email = email_match.group(0)
    if not teacher_email and description_html:
        email_match = re.search(
            r"[\w.+-]+@ransomeverglades\.org",
            description_html,
        )
        if email_match:
            teacher_email = email_match.group(0)

    # 3. Topics
    topics = api_get(
        client,
        f"/api/datadirect/sectiontopicsget/{lead_section_id}/"
        f"?format=json&active=true&future=false"
        f"&expired=false&sharedTopics=false",
    )

    # 4. Links
    links = api_get(
        client,
        f"/api/link/forsection/{lead_section_id}/"
        f"?format=json&editMode=false&active=false"
        f"&future=false&expired=false&contextLabelId=2",
    )

    # 5. Downloads
    downloads = api_get(
        client,
        f"/api/download/forsection/{lead_section_id}/"
        f"?format=json&editMode=false&active=false"
        f"&future=false&expired=false&contextLabelId=2",
    )

    # 6. Roster (only if requested) — uses SectionRosterGet for extra detail
    roster = None
    if show_roster:
        roster = api_get(
            client,
            f"/api/datadirect/SectionRosterGet/{section_id}/"
            f"?format=json",
        )

    # --json output
    if JSON_OUTPUT:
        data = {
            "info": info,
            "instructor_text": instructor_text,
            "topics": topics if isinstance(topics, list) else [],
            "links": links if isinstance(links, list) else [],
            "downloads": downloads if isinstance(downloads, list) else [],
        }
        if show_roster:
            data["roster"] = roster if isinstance(roster, list) else []
        print(json.dumps(data, indent=2, default=str))
        return

    # Header
    header = group_name
    if block:
        header += f" ({block})"
    print(header)
    parts = []
    if room:
        parts.append(f"Room: {room}")
    if level:
        parts.append(level)
    parts.append("2025-2026")
    print(f"  {' | '.join(parts)}")

    teacher_line = f"  Teacher: {teacher}"
    if teacher_email:
        teacher_line += f" ({teacher_email})"
    print(teacher_line)

    # Instructor info section
    if instructor_text:
        print()
        print("--- Instructor Info ---")
        for line in instructor_text.splitlines():
            stripped = line.strip()
            if stripped:
                print(f"  {stripped}")

    if isinstance(topics, list) and topics:
        print()
        print(f"--- Topics ({len(topics)}) ---")
        for topic in topics:
            name = topic.get("Name", "Untitled")
            topic_idx = topic.get("TopicIndexID", "")
            desc = strip_html(topic.get("Description", ""))
            print(f"  [{topic_idx}] {name}")
            if desc:
                truncated = desc[:150]
                if len(desc) > 150:
                    truncated += "..."
                print(f"    {truncated}")

    if isinstance(links, list) and links:
        print()
        print(f"--- Links ({len(links)}) ---")
        for link in links:
            short_desc = link.get("ShortDescription", "Untitled")
            url = link.get("Url", "")
            print(f"  {short_desc}")
            if url:
                print(f"    {url}")

    if isinstance(downloads, list) and downloads:
        print()
        print(f"--- Downloads ({len(downloads)}) ---")
        for dl in downloads:
            desc = dl.get("Description", "Untitled")
            filename = dl.get("FileName", "")
            url = dl.get("DownloadUrl", "")
            display = desc
            if filename:
                display += f" ({filename})"
            print(f"  {display}")
            if url:
                print(f"    {url}")

    if show_roster and isinstance(roster, list) and roster:
        print()
        print(f"--- Roster ({len(roster)}) ---")
        for member in roster:
            name = member.get("name") or "Unknown"
            nick = member.get("nickName")
            if nick and nick != member.get("firstName"):
                name += f' "{nick}"'
            email = member.get("email", "")
            teacher_type = member.get("teacherType")
            grad_year = member.get("gradYear")
            wireless = member.get("wireless")
            home_phone = member.get("homePhone")

            line = f"  {name}"
            if teacher_type:
                line += f" ({teacher_type})"
            elif grad_year:
                line += f" '{grad_year[-2:]}"
            print(line)
            if email:
                print(f"    Email: {email}")
            if wireless:
                print(f"    Cell: {wireless}")
            if home_phone:
                print(f"    Home: {home_phone}")
