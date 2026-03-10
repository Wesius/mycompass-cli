# mycompass-cli

CLI for Blackbaud MyCompass school portals (myschoolapp.com). Provides read-only access to assignments, schedules, grades, messages, and more.

## Installation

```bash
uv pip install git+https://github.com/wesgr/mycompass-cli.git
```

Or clone and install locally:
```bash
git clone https://github.com/wesgr/mycompass-cli.git
cd mycompass-cli
uv pip install -e .
```

## Setup

Set environment variables:
```bash
export SCHOOL_EMAIL="your-email@school.org"
export SCHOOL_PASSWORD="your-password"
```

On first run, Playwright will open a browser for authentication and cache the session.

## Usage

```bash
# Run as module
python -m mycompass_cli <command>

# Or if installed
mycompass <command>
```

### Commands

| Command | Description |
|---------|-------------|
| `assignments` | List upcoming assignments |
| `schedule [YYYY-MM-DD]` | Show daily schedule |
| `week` | Show schedule for rest of week |
| `calendar [YYYY-MM-DD] [--days N]` | Show calendar view |
| `conduct` | Show conduct/infractions |
| `attendance` | Show attendance summary |
| `classes` | List enrolled classes with details |
| `messages [limit]` | Show recent portal messages |
| `read <conversation-id>` | Read full message thread |
| `detail <assignment-id>` | Show assignment details |
| `performance` | Show report cards and awards |
| `classpage <section-id> [--roster]` | Show class page details |
| `directory [dir-id] [search]` | Search school directory |
| `groups` | List activity, advisory, community groups |
| `news [limit]` | Show recent school news |
| `resources [id]` | List/view school resource board |
| `profile` | Show student profile and grade history |

### Examples

```bash
# See what's due
python -m mycompass_cli assignments

# Check tomorrow's schedule
python -m mycompass_cli schedule 2026-03-11

# View a specific assignment
python -m mycompass_cli detail 24250074

# Read messages
python -m mycompass_cli messages 10
python -m mycompass_cli read 12345
```

## Configuration

Edit `client.py` to customize:
- `SCHOOL_YEAR` - Academic year label
- `EXCLUDED_CLASSES` - Classes to hide from assignment list
- `EXCLUDED_TYPES` - Assignment types to hide

## License

MIT
