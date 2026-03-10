"""Resource board: list and view school resource tiles."""

from __future__ import annotations

import json

from mycompass_cli.client import JSON_OUTPUT, api_get, get_client, strip_html

# Tile names are embedded in images, so we hardcode the mapping.
RESOURCES: dict[str, dict] = {
    "25031": {
        "name": "Academic Software",
        "type": "faq",
        "categories": [4572, 5164, 4569, 5165, 5166],
    },
    "6373": {"name": "Calendar & Schedules", "type": "page"},
    "32622": {"name": "College Counseling", "type": "page"},
    "28363": {
        "name": "Naviance",
        "type": "link",
        "url": "https://ransomeverglades.myschoolapp.com/ftpimages/748/download/download_6780497.pdf",
    },
    "15207": {"name": "Course Requests", "type": "page"},
    "18560": {
        "name": "Dell + Cannon Archives",
        "type": "link",
        "url": "https://www.ransomeverglades.org/page/news-and-events/publications",
    },
    "24602": {
        "name": "Diversity, Equity & Inclusion",
        "type": "link",
        "url": "https://www.ransomeverglades.org/page/about/diversity-equity-and-inclusion",
    },
    "36795": {"name": "Explorer Externship Program", "type": "link"},
    "8604": {"name": "Forms", "type": "page"},
    "6377": {"name": "Handbooks & Policies", "type": "page"},
    "11321": {
        "name": "Libraries",
        "type": "link",
        "url": "https://ransomeverglades.libguides.com/c.php?g=958312&p=6918625",
    },
    "6560": {
        "name": "Lunch Menu",
        "type": "link",
        "url": "https://www.sagedining.com/menus/ransomeverglades",
    },
    "28867": {"name": "Peer Tutoring & Student Support", "type": "page"},
    "28804": {
        "name": "Photos",
        "type": "link",
        "url": "https://ransomeverglades.canto.com/v/REPhotoPortal",
    },
    "15162": {"name": "RE Branding", "type": "page"},
    "20369": {"name": "Student Activities", "type": "link"},
    "29333": {"name": "Student Government Association", "type": "link"},
    "36570": {"name": "Wellness", "type": "page"},
    "8491": {
        "name": "Student Travel",
        "type": "faq",
        "categories": [2236],
    },
    "20522": {"name": "RE Technology", "type": "page"},
}


def run(resource_id: str | None = None) -> None:
    """List resources or show detail for a specific resource tile."""
    if not resource_id:
        _list_resources()
        return
    _show_detail(resource_id)


def _list_resources() -> None:
    if JSON_OUTPUT:
        print(json.dumps(RESOURCES, indent=2, default=str))
        return

    print("School Resources:\n")
    for rid, info in RESOURCES.items():
        rtype = info["type"]
        if rtype == "link":
            tag = "[link]"
        elif rtype == "faq":
            tag = "[view]"
        else:
            tag = "[page]"
        url = info.get("url", "")
        url_str = f"  -> {url}" if url else ""
        print(f"  {rid:>6s}  {tag:6s}  {info['name']}{url_str}")
    print("\nUse 'school resources <id>' to view [view] items.")
    print("[page] items have CMS content; open in portal.")


def _show_detail(resource_id: str) -> None:
    info = RESOURCES.get(resource_id)
    if not info:
        print(f"Unknown resource ID: {resource_id}")
        return

    rtype = info["type"]

    if rtype == "link":
        url = info.get("url", "(no URL)")
        if JSON_OUTPUT:
            data = {
                "id": resource_id,
                "name": info["name"],
                "type": rtype,
                "url": url,
            }
            print(json.dumps(data, indent=2, default=str))
            return
        print(f"{info['name']}")
        print(f"  Link: {url}")
        return

    if rtype == "page":
        portal_url = (
            f"https://ransomeverglades.myschoolapp.com/app/student"
            f"?svcid=edu#resourceboarddetail/{resource_id}"
        )
        if JSON_OUTPUT:
            data = {
                "id": resource_id,
                "name": info["name"],
                "type": rtype,
                "url": portal_url,
            }
            print(json.dumps(data, indent=2, default=str))
            return
        print(f"{info['name']}")
        print("  This resource has CMS content. Open in portal:")
        print(f"  {portal_url}")
        return

    # FAQ-based resources
    categories: list[int] = info.get("categories") or []
    if not categories:
        print(f"{info['name']}: no viewable content.")
        return

    client = get_client()

    all_categories: dict[str, list] = {}
    for cat_id in categories:
        try:
            items = api_get(
                client,
                f"/api/faq/forresourceboard/?format=json&categoryId={cat_id}",
            )
        except Exception:
            continue
        if isinstance(items, list) and items:
            all_categories[str(cat_id)] = items

    if JSON_OUTPUT:
        data = {
            "id": resource_id,
            "name": info["name"],
            "type": rtype,
            "categories": all_categories,
        }
        print(json.dumps(data, indent=2, default=str))
        return

    print(f"{'=' * 50}")
    print(f"  {info['name']}")
    print(f"{'=' * 50}")

    for _cat_id, items in all_categories.items():
        cat_name = items[0].get("CategoryName") or ""
        parts = cat_name.split("|")
        section = parts[-1].strip() if len(parts) > 2 else cat_name

        print(f"\n--- {section} ({len(items)} items) ---")

        for item in items:
            question = item.get("Question") or ""
            answer = strip_html(item.get("Answer") or "")
            if len(answer) > 200:
                answer = answer[:200] + "..."
            print(f"\n  {question}")
            if answer:
                print(f"    {answer}")
