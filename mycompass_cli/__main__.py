"""MyCompass CLI entry point. Run with: python -m mycompass_cli <command>"""

from __future__ import annotations

import sys

import httpx


def main() -> None:
    try:
        _dispatch()
    except KeyboardInterrupt:
        sys.exit(130)
    except httpx.HTTPStatusError as exc:
        print(
            f"HTTP {exc.response.status_code}: {exc.response.reason_phrase}",
            file=sys.stderr,
        )
        sys.exit(1)


def _dispatch() -> None:
    import mycompass_cli.client as _client

    if "--json" in sys.argv:
        _client.JSON_OUTPUT = True
        sys.argv.remove("--json")

    commands = {
        "assignments": "List upcoming assignments",
        "schedule": "Show daily schedule [YYYY-MM-DD]",
        "week": "Show schedule for rest of week",
        "calendar": "Show calendar view [YYYY-MM-DD] [--days N]",
        "conduct": "Show conduct/infractions",
        "attendance": "Show attendance summary",
        "classes": "List enrolled classes with details",
        "messages": "Show recent portal messages [limit]",
        "read": "Read full message thread <conversation-id>",
        "detail": "Show assignment details <assignment-id>",
        "performance": "Show report cards and awards",
        "classpage": "Show class page details <section-id> [--roster]",
        "directory": "Search school directory [dir-id] [search]",
        "groups": "List activity, advisory, community groups",
        "news": "Show recent school news [limit]",
        "resources": "List/view school resource board [id]",
        "profile": "Show student profile and grade history",
        "topic": "Show topic detail <section-id> <topic-index-id>",
        "download": "Download a file <url-path> [--dir DIR]",
        "submit": "Submit file(s) to dropbox <assignment-id> <file>...",
    }

    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print("Usage: school <command> [args]\n")
        print("Commands:")
        for cmd, desc in commands.items():
            print(f"  {cmd:14s} {desc}")
        sys.exit(0)

    cmd = sys.argv[1].lower()

    if cmd == "assignments":
        from mycompass_cli.assignments import run
        run()
    elif cmd == "schedule":
        from mycompass_cli.schedule import run
        run(sys.argv[2] if len(sys.argv) > 2 else None)
    elif cmd == "week":
        from mycompass_cli.schedule import run_week
        run_week()
    elif cmd == "calendar":
        date_arg = None
        days = 7
        args = sys.argv[2:]
        skip_next = False
        for i, arg in enumerate(args):
            if skip_next:
                skip_next = False
                continue
            if arg == "--days" and i + 1 < len(args):
                try:
                    days = int(args[i + 1])
                except ValueError:
                    print(
                        "Invalid --days value. Provide an integer.",
                        file=sys.stderr,
                    )
                    sys.exit(1)
                skip_next = True
            elif not arg.startswith("-") and date_arg is None:
                date_arg = arg
        from mycompass_cli.calendar import run
        run(date_arg, days)
    elif cmd == "conduct":
        from mycompass_cli.conduct import run
        run()
    elif cmd == "attendance":
        from mycompass_cli.attendance import run
        run()
    elif cmd == "classes":
        from mycompass_cli.classes import run
        run()
    elif cmd == "messages":
        from mycompass_cli.messages import run
        if len(sys.argv) > 2:
            try:
                limit = int(sys.argv[2])
            except ValueError:
                print(
                    "Invalid limit. Provide an integer.",
                    file=sys.stderr,
                )
                sys.exit(1)
        else:
            limit = 10
        run(limit)
    elif cmd == "read":
        if len(sys.argv) < 3:
            print(
                "Usage: school read <conversation-id>",
                file=sys.stderr,
            )
            sys.exit(1)
        try:
            convo_id = int(sys.argv[2])
        except ValueError:
            print(
                "Invalid conversation ID. Provide an integer.",
                file=sys.stderr,
            )
            sys.exit(1)
        from mycompass_cli.messages import run_read
        run_read(convo_id)
    elif cmd == "detail":
        if len(sys.argv) < 3:
            print(
                "Usage: school detail <assignment-id>",
                file=sys.stderr,
            )
            sys.exit(1)
        try:
            assignment_id = int(sys.argv[2])
        except ValueError:
            print(
                "Invalid assignment ID. Provide an integer.",
                file=sys.stderr,
            )
            sys.exit(1)
        from mycompass_cli.detail import run
        run(assignment_id)
    elif cmd == "performance":
        from mycompass_cli.performance import run
        run()
    elif cmd == "classpage":
        if len(sys.argv) < 3:
            print(
                "Usage: school classpage <section-id> [--roster]",
                file=sys.stderr,
            )
            sys.exit(1)
        try:
            section_id = int(sys.argv[2])
        except ValueError:
            print(
                "Invalid section ID. Provide an integer.",
                file=sys.stderr,
            )
            sys.exit(1)
        show_roster = "--roster" in sys.argv[3:]
        from mycompass_cli.classpage import run
        run(section_id, show_roster=show_roster)
    elif cmd == "directory":
        dir_id: str | None = None
        search_query = ""
        if len(sys.argv) > 2:
            try:
                int(sys.argv[2])
                dir_id = sys.argv[2]
                search_query = " ".join(sys.argv[3:])
            except ValueError:
                search_query = " ".join(sys.argv[2:])
        from mycompass_cli.directory import run
        run(dir_id, search_query)
    elif cmd == "groups":
        from mycompass_cli.groups import run
        run()
    elif cmd == "news":
        if len(sys.argv) > 2:
            try:
                news_limit = int(sys.argv[2])
            except ValueError:
                print(
                    "Invalid limit. Provide an integer.",
                    file=sys.stderr,
                )
                sys.exit(1)
        else:
            news_limit = 10
        from mycompass_cli.news import run
        run(news_limit)
    elif cmd == "resources":
        res_id = sys.argv[2] if len(sys.argv) > 2 else None
        from mycompass_cli.resources import run
        run(res_id)
    elif cmd == "profile":
        from mycompass_cli.profile import run
        run()
    elif cmd == "topic":
        if len(sys.argv) < 4:
            print(
                "Usage: school topic <section-id> <topic-index-id>",
                file=sys.stderr,
            )
            sys.exit(1)
        try:
            t_section_id = int(sys.argv[2])
            t_topic_index_id = int(sys.argv[3])
        except ValueError:
            print(
                "Invalid IDs. Provide integers.",
                file=sys.stderr,
            )
            sys.exit(1)
        from mycompass_cli.topic import run
        run(t_section_id, t_topic_index_id)
    elif cmd == "download":
        if len(sys.argv) < 3:
            print(
                "Usage: school download <url-path> [--dir DIR]",
                file=sys.stderr,
            )
            sys.exit(1)
        dl_path = sys.argv[2]
        dl_dir = None
        if "--dir" in sys.argv:
            dir_idx = sys.argv.index("--dir")
            if dir_idx + 1 < len(sys.argv):
                dl_dir = sys.argv[dir_idx + 1]
            else:
                print(
                    "--dir requires a directory path.",
                    file=sys.stderr,
                )
                sys.exit(1)
        from mycompass_cli.download_file import run
        run(dl_path, dl_dir)
    elif cmd == "submit":
        if len(sys.argv) < 4:
            print(
                "Usage: school submit <assignment-id> <file> [file...]",
                file=sys.stderr,
            )
            sys.exit(1)
        try:
            submit_aid = int(sys.argv[2])
        except ValueError:
            print(
                "Invalid assignment ID. Provide an integer.",
                file=sys.stderr,
            )
            sys.exit(1)
        submit_files = sys.argv[3:]
        from mycompass_cli.submit import run
        run(submit_aid, submit_files)
    else:
        print(f"Unknown command: {cmd}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
