import json
import sys
from pathlib import Path


def search_logs(keyword: str, log_file: Path) -> None:
    try:
        with log_file.open("r") as f:
            for line in f:
                try:
                    data = json.loads(line)
                    if keyword.lower() in line.lower():
                        print(json.dumps(data, indent=2))
                except json.JSONDecodeError:
                    continue
    except FileNotFoundError:
        print(f"Log file {log_file} not found.")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python search_logs.py <keyword> <log_file>")
        sys.exit(1)
    search_logs(sys.argv[1], Path(sys.argv[2]))
