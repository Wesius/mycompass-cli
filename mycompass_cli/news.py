"""View featured school news articles."""

from __future__ import annotations

import json

from mycompass_cli.client import JSON_OUTPUT, api_get, get_client, strip_html


def run(limit: int = 10) -> None:
    """Show featured news articles."""
    client = get_client()
    data = api_get(client, "/api/News/FeaturedNewsGet/?format=json")
    articles = data[:limit] if isinstance(data, list) else []

    if JSON_OUTPUT:
        print(json.dumps(articles, indent=2, default=str))
        return

    if not articles:
        print("No news articles.")
        return

    for article in articles:
        title = article.get("Name") or "(no title)"
        blurb = article.get("BriefDescription") or ""
        date = article.get("PublishDateDisplay") or article.get("PublishDate") or ""

        if blurb:
            blurb = strip_html(blurb)
            if len(blurb) > 200:
                blurb = blurb[:200] + "..."

        print(f"{title}")
        if date:
            print(f"  {date}")
        if blurb:
            print(f"  {blurb}")
        print()
