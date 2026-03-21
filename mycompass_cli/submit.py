"""Submit file(s) to an assignment dropbox via agent-browser."""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

from mycompass_cli.client import (
    BASE_URL,
    PERSONA_ID,
    api_get,
    get_client,
)

AB_TIMEOUT = 30
LOGIN_POLL_LIMIT = 40


def _resolve_index_id(client, assignment_id: int) -> int | None:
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


def _ab(
    args: list[str], *, timeout: int = AB_TIMEOUT,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["agent-browser", *args],
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def _ab_check(args: list[str], *, timeout: int = AB_TIMEOUT) -> str:
    r = _ab(args, timeout=timeout)
    if r.returncode != 0:
        msg = r.stderr.strip() or r.stdout.strip() or "agent-browser failed"
        raise RuntimeError(msg)
    return r.stdout.strip()


def _snapshot_has(text: str) -> bool:
    r = _ab(["snapshot", "-i"])
    return text.lower() in r.stdout.lower()


def _ensure_authenticated() -> None:
    """Open the portal and log in via Google OAuth if needed."""
    from mycompass_cli.client import EMAIL, PASSWORD

    _ab_check(["open", f"{BASE_URL}/app/student?svcid=edu"])
    time.sleep(8)

    for _ in range(LOGIN_POLL_LIMIT):
        r = _ab(["get", "url"])
        url = r.stdout.strip()

        if "/app/student" in url and "#login" not in url:
            return

        snap = _ab(["snapshot", "-i"]).stdout

        if 'textbox "Email"' in snap or 'button "Next"' in snap:
            if "accounts.google.com" not in url:
                _ab(["fill", "@e1", EMAIL])
                _ab(["click", "@e3"])
                time.sleep(5)
                continue

        if "button \"Ransom Everglades" in snap:
            _ab(["click", "@e1"])
            time.sleep(5)
            continue

        if 'textbox "Enter your email"' in snap:
            _ab(["fill", "@e2", EMAIL.split("@")[0]])
            _ab(["click", "@e4"])
            time.sleep(5)
            continue

        if 'textbox "Enter your password"' in snap:
            _ab(["fill", "@e1", PASSWORD])
            _ab(["click", "@e2"])
            time.sleep(10)
            continue

        time.sleep(2)

    raise RuntimeError("Could not authenticate to school portal")


def _navigate_to_dropbox(aiid: int) -> None:
    url = f"{BASE_URL}/lms-assignment/assignment/assignment-student-view/{aiid}"
    _ab_check(["open", url])
    time.sleep(10)

    if not _snapshot_has("drag a file"):
        raise RuntimeError(
            f"Dropbox form did not load for assignment index {aiid}. "
            "You may need to re-authenticate."
        )


def _upload_and_submit(file_paths: list[Path]) -> None:
    for path in file_paths:
        print(f"  Uploading {path.name}...", file=sys.stderr)
        _ab_check(["upload", 'input[type="file"]', str(path)])
        time.sleep(3)

    if not _snapshot_has(file_paths[0].name):
        raise RuntimeError("File does not appear in dropbox after upload")

    print("  Submitting...", file=sys.stderr)
    # Find and click the Submit button
    snap = _ab(["snapshot", "-i"]).stdout
    for line in snap.splitlines():
        if "Submit assignment" in line and "[ref=" in line:
            ref = line.split("[ref=")[1].split("]")[0]
            _ab_check(["click", f"@{ref}"])
            break
    else:
        raise RuntimeError("Submit button not found")

    time.sleep(2)

    # Confirm dialog
    snap = _ab(["snapshot", "-i"]).stdout
    for line in snap.splitlines():
        if '"Yes"' in line and "[ref=" in line:
            ref = line.split("[ref=")[1].split("]")[0]
            _ab_check(["click", f"@{ref}"])
            break
    else:
        raise RuntimeError("Confirmation dialog not found")

    time.sleep(3)

    if not _snapshot_has("resubmit"):
        raise RuntimeError("Submission may have failed — 'Resubmit' button not found")


def run(assignment_id: int, file_paths: list[str]) -> None:
    paths = []
    for fp in file_paths:
        path = Path(fp).resolve()
        if not path.exists():
            print(f"File not found: {fp}", file=sys.stderr)
            sys.exit(1)
        paths.append(path)

    print("Resolving assignment...", file=sys.stderr)
    client = get_client()
    aiid = _resolve_index_id(client, assignment_id)
    if not aiid:
        print(
            f"Could not resolve assignment index for {assignment_id}.",
            file=sys.stderr,
        )
        sys.exit(1)

    print(f"Assignment {assignment_id} → index {aiid}", file=sys.stderr)
    print("Launching browser...", file=sys.stderr)

    try:
        _ensure_authenticated()
        _navigate_to_dropbox(aiid)
        _upload_and_submit(paths)
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    fnames = ", ".join(p.name for p in paths)
    print(f"Submitted {len(paths)} file(s): {fnames}")
