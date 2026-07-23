# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "pyyaml",
# ]
# ///

import argparse
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml # type: ignore


def get_current_timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_markdown_file(filepath: Path) -> tuple[dict, str]:
    try:
        content = filepath.read_text(encoding="utf-8")
    except Exception as e:
        print(f"Error reading {filepath}: {e}")
        sys.exit(1)

    frontmatter: dict[str, str] = {}
    body = content

    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= 3:
            try:
                frontmatter = yaml.safe_load(parts[1]) or {}
            except yaml.YAMLError as e:
                print(f"Error parsing YAML in {filepath}: {e}")
                sys.exit(1)
            body = parts[2]

    return frontmatter, body


def write_markdown_file(filepath: Path, frontmatter: dict, body: str) -> None:
    # Ensure tags is a list if it exists and is empty
    if "tags" in frontmatter and not frontmatter["tags"]:
        frontmatter["tags"] = []

    # Sort keys for consistent output, keeping 'type', 'title', 'description' at top
    order = ["type", "title", "description", "resource", "tags", "timestamp"]
    ordered_fm = {}
    for k in order:
        if k in frontmatter:
            ordered_fm[k] = frontmatter.pop(k)
    # Add remaining keys
    for k in sorted(frontmatter.keys()):
        ordered_fm[k] = frontmatter[k]

    # Convert to yaml string
    # We use default_flow_style=False for block style, but tags can be flow style (e.g. [tag1, tag2])

    class CustomDumper(yaml.SafeDumper):
        pass

    def list_representer(dumper, data):
        return dumper.represent_sequence("tag:yaml.org,2002:seq", data, flow_style=True)

    CustomDumper.add_representer(list, list_representer)

    yaml_str = yaml.dump(
        ordered_fm, Dumper=CustomDumper, default_flow_style=False, sort_keys=False
    )

    content = f"---\n{yaml_str}---\n{body.lstrip('\n')}"

    try:
        filepath.parent.mkdir(parents=True, exist_ok=True)
        filepath.write_text(content, encoding="utf-8")
        print(f"Successfully wrote {filepath}")
    except Exception as e:
        print(f"Error writing {filepath}: {e}")
        sys.exit(1)


def handle_create(args: argparse.Namespace) -> None:
    # Determine the type, with fallback to environment variable, then default
    default_type = os.environ.get("OKF_DEFAULT_TYPE", "Concept")
    concept_type = args.type or default_type

    # Check if creating a bundle (directory) or standalone file
    target_path = Path(args.path)

    if args.bundle or not target_path.suffix == ".md":
        # Create as bundle
        target_path.mkdir(parents=True, exist_ok=True)
        file_path = target_path / "index.md"
        print(f"Creating new OKF bundle at {target_path}/")
    else:
        # Create as standalone concept
        file_path = target_path
        print(f"Creating new OKF concept at {file_path}")

    if file_path.exists() and not args.force:
        print(f"Error: {file_path} already exists. Use --force to overwrite.")
        sys.exit(1)

    title_str = str(args.title) if args.title else target_path.name.replace("-", " ").replace("_", " ").title()
    frontmatter = {
        "type": concept_type,
        "title": title_str,
        "description": args.description or "",
        "tags": args.tags or [],
        "timestamp": get_current_timestamp()
    }
    
    body = "\n# " + title_str + "\n\n"
    write_markdown_file(file_path, frontmatter, body)


def handle_tag(args: argparse.Namespace) -> None:
    filepath = Path(args.path)
    if not filepath.exists():
        print(f"Error: File {filepath} does not exist.")
        sys.exit(1)

    frontmatter, body = parse_markdown_file(filepath)

    # Normalize tags to a list
    current_tags = frontmatter.get("tags", [])
    if isinstance(current_tags, str):
        current_tags = [t.strip() for t in current_tags.split(",") if t.strip()]
    elif current_tags is None:
        current_tags = []

    if args.tag_action == "list":
        print("Tags:", ", ".join(current_tags) if current_tags else "(none)")
        return

    updated = False
    if args.tag_action == "add":
        for tag in args.tags:
            if tag not in current_tags:
                current_tags.append(tag)
                updated = True

    elif args.tag_action == "remove":
        for tag in args.tags:
            if tag in current_tags:
                current_tags.remove(tag)
                updated = True

    if updated:
        frontmatter["tags"] = current_tags
        frontmatter["timestamp"] = get_current_timestamp()
        write_markdown_file(filepath, frontmatter, body)
        print(f"Updated tags for {filepath}: {', '.join(current_tags)}")
    else:
        print(f"No changes made to tags for {filepath}.")


def handle_validate(args: argparse.Namespace) -> None:
    target = Path(args.path)
    if not target.exists():
        print(f"Error: Path {target} does not exist.")
        sys.exit(1)

    files_to_check = []
    if target.is_dir():
        for filepath in target.rglob("*.md"):
            if any(
                part.startswith(".") or part in ["node_modules", "__pycache__"]
                for part in filepath.parts
            ):
                continue
            files_to_check.append(filepath)
    else:
        if target.suffix == ".md":
            files_to_check.append(target)

    valid_count = 0
    invalid_files = []

    for filepath in files_to_check:
        try:
            content = filepath.read_text(encoding="utf-8")
            if not content.startswith("---"):
                invalid_files.append(
                    (filepath, "Missing YAML frontmatter block at start of file")
                )
                continue

            parts = content.split("---", 2)
            if len(parts) < 3:
                invalid_files.append((filepath, "Unclosed YAML frontmatter block"))
                continue

            try:
                fm = yaml.safe_load(parts[1]) or {}
            except yaml.YAMLError as e:
                invalid_files.append((filepath, f"YAML parse error: {e}"))
                continue

            if "type" not in fm or not fm["type"]:
                invalid_files.append(
                    (filepath, "Missing required 'type' field in frontmatter")
                )
                continue

            valid_count += 1
        except Exception as e:
            invalid_files.append((filepath, f"Error reading file: {e}"))

    print(f"Validation complete. Checked {len(files_to_check)} files.")
    print(f"Valid: {valid_count}")
    print(f"Invalid: {len(invalid_files)}")

    if invalid_files:
        print("\nInvalid files:")
        for path, reason in invalid_files:
            print(f"  - {path}: {reason}")
        sys.exit(1)
    else:
        print("\nAll files are OKF compliant!")


def handle_search(args: argparse.Namespace) -> None:
    target = Path(args.path)
    if not target.exists() or not target.is_dir():
        print(f"Error: Path {target} does not exist or is not a directory.")
        sys.exit(1)

    search_tags = set(args.tag) if args.tag else set()
    search_type = args.type.lower() if args.type else None

    matches = []

    for filepath in target.rglob("*.md"):
        if any(
            part.startswith(".") or part in ["node_modules", "__pycache__"]
            for part in filepath.parts
        ):
            continue
        try:
            fm, _ = parse_markdown_file(filepath)

            file_tags = fm.get("tags", [])
            if isinstance(file_tags, str):
                file_tags = [t.strip() for t in file_tags.split(",") if t.strip()]
            elif file_tags is None:
                file_tags = []

            file_type = fm.get("type", "").lower()

            match_tag = True
            if search_tags:
                match_tag = search_tags.issubset(set(file_tags))

            match_type = True
            if search_type:
                match_type = file_type == search_type

            if match_tag and match_type:
                matches.append((filepath, fm))
        except Exception:
            pass

    print(f"Found {len(matches)} matching documents:\n")
    for filepath, fm in matches:
        title = fm.get("title", filepath.name)
        doc_type = fm.get("type", "Unknown")
        tags = fm.get("tags", [])
        if isinstance(tags, list):
            tags_str = ", ".join(tags)
        else:
            tags_str = str(tags)

        print(f"[{doc_type}] {title}")
        print(f"  Path: {filepath}")
        if tags_str:
            print(f"  Tags: {tags_str}")
        print()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="OKF Manager - A CLI tool for managing Open Knowledge Format bundles."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # CREATE command
    create_parser = subparsers.add_parser(
        "create", help="Create a new OKF bundle or concept."
    )
    create_parser.add_argument(
        "path", help="Path to create the bundle/concept. E.g., work/my_project"
    )
    create_parser.add_argument(
        "--type",
        "-t",
        help="Type of the concept (e.g., Project, Playbook). Can also be set via OKF_DEFAULT_TYPE env var.",
    )
    create_parser.add_argument(
        "--title",
        help="Title for the frontmatter. Defaults to the directory/file name if omitted.",
    )
    create_parser.add_argument("--description", "-d", help="Short description.")
    create_parser.add_argument("--tags", nargs="*", default=[], help="List of tags.")
    create_parser.add_argument(
        "--bundle",
        "-b",
        action="store_true",
        help="Force creation as a bundle (directory + index.md) even if path has an extension.",
    )
    create_parser.add_argument(
        "--force", "-f", action="store_true", help="Overwrite existing files."
    )

    # TAG command
    tag_parser = subparsers.add_parser(
        "tag", help="Manage tags for an existing OKF concept."
    )
    tag_subparsers = tag_parser.add_subparsers(dest="tag_action", required=True)

    # tag add
    tag_add_parser = tag_subparsers.add_parser("add", help="Add tags to a concept.")
    tag_add_parser.add_argument("path", help="Path to the .md file.")
    tag_add_parser.add_argument("tags", nargs="+", help="Tags to add.")

    # tag remove
    tag_remove_parser = tag_subparsers.add_parser(
        "remove", help="Remove tags from a concept."
    )
    tag_remove_parser.add_argument("path", help="Path to the .md file.")
    tag_remove_parser.add_argument("tags", nargs="+", help="Tags to remove.")

    # tag list
    tag_list_parser = tag_subparsers.add_parser("list", help="List tags for a concept.")
    tag_list_parser.add_argument("path", help="Path to the .md file.")

    # VALIDATE command
    validate_parser = subparsers.add_parser(
        "validate", help="Validate OKF compliance of a bundle or project."
    )
    validate_parser.add_argument(
        "path",
        default=".",
        nargs="?",
        help="Path to a directory or .md file to validate.",
    )

    # SEARCH command
    search_parser = subparsers.add_parser(
        "search", help="Search OKF concepts by tag or type."
    )
    search_parser.add_argument(
        "path",
        default=".",
        nargs="?",
        help="Directory to search within (defaults to current dir).",
    )
    search_parser.add_argument(
        "--tag",
        action="append",
        help="Tag to search for. Can be used multiple times for AND logic.",
    )
    search_parser.add_argument(
        "--type", "-t", help="Type to search for (case-insensitive)."
    )

    args = parser.parse_args()

    if args.command == "create":
        handle_create(args)
    elif args.command == "tag":
        handle_tag(args)
    elif args.command == "validate":
        handle_validate(args)
    elif args.command == "search":
        handle_search(args)


if __name__ == "__main__":
    main()
