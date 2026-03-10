from __future__ import annotations

import json

from mycompass_cli.client import JSON_OUTPUT, api_get, get_client, strip_html


def run_read(conversation_id: int) -> None:
    """Show full conversation thread."""
    client = get_client()
    convo = api_get(
        client,
        f"/api/message/conversation/{conversation_id}/?format=json",
    )
    if not isinstance(convo, dict):
        print("Conversation not found.")
        return

    if JSON_OUTPUT:
        print(json.dumps(convo, indent=2, default=str))
        return

    subject = convo.get("Subject") or "(no subject)"
    participants: list[dict] = convo.get("Participants") or []
    names = [p.get("Name") or "Unknown" for p in participants]
    messages: list[dict] = convo.get("Messages") or []

    print(f"Subject: {subject}")
    print(f"Participants: {', '.join(names)}")
    print(f"{'=' * 50}")

    for msg in messages:
        body = strip_html(msg.get("Body") or "")
        print(f"\n{body}\n")
        if len(messages) > 1:
            print(f"{'-' * 50}")


def run(limit: int = 10) -> None:
    """Show recent inbox messages."""
    client = get_client()
    result = api_get(
        client,
        f"/api/message/inbox/?format=json&pageNumber=1&pageSize={limit}",
    )
    conversations = result[:limit] if isinstance(result, list) else []

    if JSON_OUTPUT:
        print(json.dumps(conversations, indent=2, default=str))
        return

    if not conversations:
        print("No messages.")
        return

    for convo in conversations:
        subject = convo.get("Subject", "(no subject)")
        participants: list[dict] = convo.get("Participants") or []

        # Pick first non-group participant, fallback to first participant
        sender = "Unknown"
        for p in participants:
            if p.get("AssociationId") != 3:
                sender = p.get("Name", "Unknown")
                break
        else:
            if participants:
                sender = participants[0].get("Name", "Unknown")

        messages: list[dict] = convo.get("Messages") or []
        body_preview = ""
        if messages:
            raw_body = messages[0].get("Body", "")
            full_text = strip_html(raw_body)
            body_preview = full_text[:100]
            if len(full_text) > 100:
                body_preview += "..."

        convo_id = convo.get("ConversationId") or ""
        print(f"[{convo_id}] {subject}")
        print(f"  From: {sender}")
        if body_preview:
            print(f"    {body_preview}")
        print()
