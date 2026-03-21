"""Download a file from the school portal to disk."""

from __future__ import annotations

import sys
from pathlib import Path

import httpx

from mycompass_cli.client import BASE_URL, get_client


def run(url_path: str, dest_dir: str | None = None) -> None:
    """Download a file given its URL path.

    Accepts /ftpimages/... paths, /app/file/DropBoxFile?... paths,
    or bare filenames like download_123.pdf.
    """
    if not url_path.startswith("/"):
        url_path = f"/ftpimages/748/download/{url_path}"

    client = get_client()

    try:
        resp = client.get(url_path)
    except Exception as exc:
        print(f"Download failed: {exc}", file=sys.stderr)
        sys.exit(1)

    if resp.status_code == 401 or resp.status_code == 403:
        from mycompass_cli.client import authenticate

        cookies = authenticate()
        client.cookies = httpx.Cookies(cookies)
        resp = client.get(url_path)

    if resp.status_code != 200:
        print(
            f"Download failed: HTTP {resp.status_code}",
            file=sys.stderr,
        )
        sys.exit(1)

    filename = url_path.rsplit("/", 1)[-1].split("?")[0]

    content_disp = resp.headers.get("content-disposition", "")
    if "filename=" in content_disp:
        parts = content_disp.split("filename=")
        if len(parts) > 1:
            extracted = parts[1].strip().strip('"').strip("'")
            if extracted:
                filename = extracted

    if not filename or filename == "DropBoxFile":
        content_type = resp.headers.get("content-type", "")
        ext = ".bin"
        if "pdf" in content_type:
            ext = ".pdf"
        elif "jpeg" in content_type or "jpg" in content_type:
            ext = ".jpg"
        elif "png" in content_type:
            ext = ".png"
        elif "docx" in content_type:
            ext = ".docx"
        filename = f"submission{ext}"

    out_dir = Path(dest_dir) if dest_dir else Path.home() / "Downloads"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / filename

    out_path.write_bytes(resp.content)
    size_kb = len(resp.content) / 1024
    print(f"Downloaded: {out_path} ({size_kb:.1f} KB)")
    print(f"  Source: {BASE_URL}{url_path}")
