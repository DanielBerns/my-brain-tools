import argparse
import subprocess
from datetime import datetime, timedelta
from pathlib import Path


def run_git_log(path: Path) -> list[tuple[str, str]]:
    """
    Get git history for the given directory path.
    Returns a list of tuples: (date_string, commit_message)
    """
    result = subprocess.run(
        ["git", "log", "--format=%cI|%s", "--", str(path)],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return []

    logs = []
    for line in result.stdout.strip().split("\n"):
        if not line:
            continue
        parts = line.split("|", 1)
        if len(parts) == 2:
            logs.append((parts[0], parts[1]))
    return logs


def is_stale(logs: list[tuple[str, str]], days: int) -> bool:
    if not logs:
        return True
    latest_date_str = logs[0][0]
    latest_date = datetime.fromisoformat(latest_date_str)
    # Make 'now' timezone-aware if the git log timestamp is timezone-aware
    now = datetime.now(latest_date.tzinfo)
    return (now - latest_date) > timedelta(days=days)


def write_log_md(path: Path, logs: list[tuple[str, str]]) -> None:
    """
    Generates or updates the log.md file in the given path based on Git history.
    Format follows OKF_SPEC.md.
    """
    # Group logs by date (YYYY-MM-DD)
    grouped: dict[str, list[str]] = {}
    for date_str, msg in logs:
        dt = datetime.fromisoformat(date_str)
        day_str = dt.strftime("%Y-%m-%d")
        if day_str not in grouped:
            grouped[day_str] = []
        # Avoid duplicate messages on the same day if possible, or just append
        grouped[day_str].append(msg)

    log_md_path = path / "log.md"
    with log_md_path.open("w", encoding="utf-8") as f:
        f.write("# Directory Update Log\n\n")
        for day_str in sorted(grouped.keys(), reverse=True):
            f.write(f"## {day_str}\n")
            for msg in grouped[day_str]:
                f.write(f"* **Update**: {msg}\n")
            f.write("\n")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Check for stale OKF bundles and generate log.md."
    )
    parser.add_argument(
        "--days", type=int, default=30, help="Days of inactivity to consider stale"
    )
    parser.add_argument(
        "--path", type=str, default=".", help="Root path of the OKF repository"
    )
    args = parser.parse_args()

    root_path = Path(args.path).resolve()
    stale_folders: list[tuple[Path, str]] = []

    # Verify this is a git repository
    if not (root_path / ".git").exists():
        print(
            "Error: The specified path is not a Git repository. Git history is required."
        )
        return

    print(f"Scanning {root_path} for bundles...")

    # Find all OKF bundles (directories containing markdown files, ignoring node_modules, etc)
    EXCLUDE_DIRS = {"scripts", "dist", "node_modules", "venv", "__pycache__"}

    # We collect all unique directories containing markdown files
    md_dirs: set[Path] = set()
    for md_file in root_path.rglob("*.md"):
        if md_file.name == "log.md":
            continue
        if any(part in EXCLUDE_DIRS or part.startswith(".") for part in md_file.parts):
            continue
        md_dirs.add(md_file.parent)

    for dirpath in md_dirs:
        logs = run_git_log(dirpath)
        if not logs:
            continue

        # Generate the log.md based on git history
        write_log_md(dirpath, logs)

        # Check if the folder is stale
        if is_stale(logs, args.days):
            stale_folders.append((dirpath, logs[0][0] if logs else "No history"))

    if stale_folders:
        print(f"\n--- Stale Bundles (No updates in {args.days} days) ---")
        for folder, last_date in stale_folders:
            rel = folder.relative_to(root_path)
            print(f"- {rel} (Last update: {last_date})")
    else:
        print(f"\nNo stale bundles found older than {args.days} days.")


if __name__ == "__main__":
    main()
