"""generate_okf — programmatically generates OKF index.md files for bundles."""

import argparse
import logging
from pathlib import Path

from okf_cli.logging_config import setup_logging
from okf_cli.okf import parse_markdown_file

logger = logging.getLogger(__name__)

# Reserved filenames that should not appear as concept entries in an index.
_RESERVED_FILENAMES = {"index.md", "log.md"}


def _collect_md_entries(directory: Path) -> list[tuple[str, str]]:
    """Return (relative_link, description) pairs for non-reserved .md files."""
    entries: list[tuple[str, str]] = []
    for filepath in sorted(directory.iterdir()):
        if not filepath.is_file() or filepath.suffix != ".md":
            continue
        if filepath.name in _RESERVED_FILENAMES:
            continue

        frontmatter, _ = parse_markdown_file(filepath)
        default_title = (
            filepath.stem.replace("-", " ").replace("_", " ").title()
        )
        title = frontmatter.get("title", default_title)
        description = frontmatter.get("description", "")
        link = filepath.name

        entry_text = f"[{title}]({link})"
        if description:
            entry_text += f" - {description}"
        entries.append((link, entry_text))

    return entries


def _collect_subdir_entries(directory: Path) -> list[tuple[str, str]]:
    """Return (relative_link, description) pairs for subdirectories."""
    entries: list[tuple[str, str]] = []
    for child in sorted(directory.iterdir()):
        if not child.is_dir() or child.name.startswith("."):
            continue

        title = child.name.replace("-", " ").replace("_", " ").title()
        description = ""

        # Try to read description from the subdirectory's own index.md
        sub_index = child / "index.md"
        if sub_index.exists():
            frontmatter, _ = parse_markdown_file(sub_index)
            title = frontmatter.get("title", title)
            description = frontmatter.get("description", "")

        link = f"{child.name}/"
        entry_text = f"[{title}]({link})"
        if description:
            entry_text += f" - {description}"
        entries.append((link, entry_text))

    return entries


def _links_already_present(body: str, entries: list[tuple[str, str]]) -> set[str]:
    """Return the set of relative links that are already referenced in the body."""
    present: set[str] = set()
    for link, _ in entries:
        # Match both (link) and (./link) forms
        if f"]({link})" in body or f"](/{link})" in body or f"](.\u002f{link})" in body:
            present.add(link)
    return present


def _generate_bundle_index(directory: Path) -> None:
    """Create or update an OKF index.md for *directory*.

    If the index.md already exists, new links for markdown files and
    subdirectories that are not yet referenced are appended.  If it does
    not exist, a fresh index conforming to OKF §6 is written.
    """
    index_path = directory / "index.md"

    md_entries = _collect_md_entries(directory)
    subdir_entries = _collect_subdir_entries(directory)

    if index_path.exists():
        # --- update mode: append missing links ---
        existing_content = index_path.read_text(encoding="utf-8")
        _, body = parse_markdown_file(index_path)

        present = _links_already_present(body, md_entries + subdir_entries)

        new_md = [(link, text) for link, text in md_entries if link not in present]
        new_dirs = [
            (link, text)
            for link, text in subdir_entries
            if link not in present
        ]

        if not new_md and not new_dirs:
            logger.info("Index %s is already up to date.", index_path)
            return

        additions: list[str] = []
        if new_md:
            additions.append("\n# Documents\n")
            for _, text in new_md:
                additions.append(f"* {text}")

        if new_dirs:
            additions.append("\n# Subdirectories\n")
            for _, text in new_dirs:
                additions.append(f"* {text}")

        updated = existing_content.rstrip() + "\n" + "\n".join(additions) + "\n"
        index_path.write_text(updated, encoding="utf-8")
        total_new = len(new_md) + len(new_dirs)
        logger.info(
            "Updated %s with %d new entries.", index_path, total_new
        )

    else:
        # --- create mode: write a new index.md from scratch ---
        title = directory.name.replace("-", " ").replace("_", " ").title()
        lines = [f"# {title}\n"]

        if md_entries:
            lines.append("\n# Documents\n")
            for _, text in md_entries:
                lines.append(f"* {text}")

        if subdir_entries:
            lines.append("\n# Subdirectories\n")
            for _, text in subdir_entries:
                lines.append(f"* {text}")

        index_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        logger.info("Created %s", index_path)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Generate OKF-compliant index.md files for knowledge bundles. "
            "Creates a new index or updates an existing one with links to "
            "markdown files and subdirectories."
        ),
    )
    parser.add_argument(
        "brain_dir",
        type=Path,
        help="Root directory of the knowledge bundle to index.",
    )
    parser.add_argument(
        "--recursive",
        "-r",
        action="store_true",
        help="Recursively generate index.md files for all subdirectories.",
    )
    parser.add_argument(
        "--log-file",
        metavar="PATH",
        help="Optional path for a rotating log file.",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable DEBUG-level logging.",
    )
    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()

    log_file = Path(args.log_file) if args.log_file else None
    setup_logging(
        log_file=log_file,
        level=logging.DEBUG if args.verbose else logging.INFO,
    )

    brain_dir: Path = args.brain_dir.resolve()

    if not brain_dir.exists() or not brain_dir.is_dir():
        logger.error("Directory %s does not exist or is not a directory.", brain_dir)
        raise SystemExit(1)

    if args.recursive:
        # Walk bottom-up so child indexes are written before their parents
        # can discover them.
        dirs_to_process: list[Path] = []
        for dirpath in brain_dir.rglob("*"):
            if dirpath.is_dir() and not any(
                part.startswith(".") for part in dirpath.relative_to(brain_dir).parts
            ):
                dirs_to_process.append(dirpath)

        # Sort by depth (deepest first) for bottom-up processing.
        dirs_to_process.sort(key=lambda p: len(p.parts), reverse=True)
        for d in dirs_to_process:
            _generate_bundle_index(d)

    # Always process the root directory itself.
    _generate_bundle_index(brain_dir)


if __name__ == "__main__":
    main()
