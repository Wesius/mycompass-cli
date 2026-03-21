"""View a single topic's full content with its downloads and links."""

from __future__ import annotations

import json

from mycompass_cli.client import JSON_OUTPUT, api_get, get_client, strip_html

CONTENT_TYPE_LABELS = {
    2: "Link",
    3: "Download",
    58: "Assignment",
    165: "Audio",
    167: "Video",
    250: "Text",
    433: "Bulletin Board",
}


def run(section_id: int, topic_index_id: int) -> None:
    """Show full detail for a specific topic within a class section."""
    client = get_client()

    info_list = api_get(
        client,
        f"/api/datadirect/SectionInfoView/"
        f"?format=json&sectionId={section_id}&associationId=1",
    )
    if not isinstance(info_list, list) or not info_list:
        print("Class not found.")
        return

    lead_section_id = info_list[0].get("Id")
    if not lead_section_id:
        print("Class not found.")
        return

    group_name = info_list[0].get("GroupName", "Unknown")

    topics = api_get(
        client,
        f"/api/datadirect/sectiontopicsget/{lead_section_id}/"
        f"?format=json&active=true&future=false"
        f"&expired=false&sharedTopics=false",
    )
    if not isinstance(topics, list):
        print("Could not load topics.")
        return

    topic = None
    for t in topics:
        if t.get("TopicIndexID") == topic_index_id:
            topic = t
            break

    if not topic:
        print(f"Topic {topic_index_id} not found in {group_name}.")
        print("Available topics:")
        for t in topics:
            print(f"  {t.get('TopicIndexID')}  {t.get('Name', 'Untitled')}")
        return

    topic_id = topic.get("TopicID")

    # Primary content source: topiccontentget (has all inline content items)
    content_items: list[dict] = []
    if topic_id:
        try:
            content_items = api_get(
                client,
                f"/api/datadirect/topiccontentget/{topic_id}/"
                f"?format=json&index_id={topic_index_id}"
                f"&id={topic_index_id}",
            )
            if not isinstance(content_items, list):
                content_items = []
        except Exception:
            content_items = []

    if JSON_OUTPUT:
        data = {
            "class": group_name,
            "topic": topic,
            "content": content_items,
        }
        print(json.dumps(data, indent=2, default=str))
        return

    name = topic.get("Name", "Untitled")
    desc = strip_html(topic.get("Description") or "")
    author = topic.get("TopicAuthorShare", "")
    publish = topic.get("PublishDate", "")

    print(f"{name}")
    print(f"  Class: {group_name}")
    if author:
        print(f"  Author: {author}")
    if publish:
        print(f"  Published: {publish}")

    if desc:
        print()
        print("Description:")
        for line in desc.splitlines():
            stripped = line.strip()
            if stripped:
                print(f"  {stripped}")

    # Filter out topic thumbnails (ContentId 404) and empty placeholders
    content_items = [
        c for c in content_items
        if c.get("ContentId") != 404 and c.get("ContentItemId")
    ]

    if content_items:
        # Group by content type
        downloads = [c for c in content_items if c.get("ContentId") == 3]
        links = [c for c in content_items if c.get("ContentId") == 2]
        other = [
            c for c in content_items
            if c.get("ContentId") not in (2, 3)
        ]

        if downloads:
            print()
            print(f"--- Content ({len(downloads)} files) ---")
            for dl in downloads:
                title = (
                    dl.get("ShortDescription")
                    or dl.get("LongDescription")
                    or dl.get("FriendlyFileName")
                    or "Untitled"
                )
                filename = dl.get("FileName", "")
                file_path = dl.get("FilePath", "")
                url = f"{file_path}{filename}" if file_path and filename else ""
                print(f"  {title}")
                if url:
                    print(f"    {url}")

        if links:
            print()
            print(f"--- Links ({len(links)}) ---")
            for link in links:
                title = (
                    link.get("ShortDescription")
                    or link.get("Headline")
                    or "Untitled"
                )
                url = link.get("Url", "")
                print(f"  {title}")
                if url:
                    print(f"    {url}")

        if other:
            print()
            print(f"--- Other ({len(other)}) ---")
            for item in other:
                ctype = CONTENT_TYPE_LABELS.get(
                    item.get("ContentId", 0), "Item",
                )
                title = (
                    item.get("ShortDescription")
                    or item.get("Headline")
                    or item.get("LongDescription")
                    or "Untitled"
                )
                print(f"  [{ctype}] {title}")
                url = item.get("Url", "")
                if url:
                    print(f"    {url}")

    if not content_items and not desc:
        print("\n  No content for this topic.")
