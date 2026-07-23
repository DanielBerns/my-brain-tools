from pathlib import Path
from typing import Any, Dict, Tuple

import markdown  # type: ignore
import structlog
import yaml  # type: ignore
from sqlalchemy import text

from .config import config
from .database import Document, SessionLocal, Tag, init_db

logger = structlog.get_logger()

BRAIN_DIR = config.get_brain_dir()

# Exclude directories that shouldn't be indexed
EXCLUDE_DIRS = {
    ".git",
    ".venv",
    ".gemini",
    "node_modules",
    "__pycache__",
    "dist",
    "static",
    "templates",
}


def parse_markdown_file(filepath: Path) -> Tuple[Dict[str, Any], str, str]:
    content = filepath.read_text(encoding="utf-8")

    frontmatter: Dict[str, Any] = {}
    body = content

    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= 3:
            try:
                frontmatter = yaml.safe_load(parts[1]) or {}
            except yaml.YAMLError as e:
                logger.error("yaml_parse_error", file=str(filepath), error=str(e))
            body = parts[2].strip()

    # Render frontmatter as HTML table
    html_fm = ""
    if frontmatter:
        html_fm = '<table class="metadata-table">\n'
        for k, v in frontmatter.items():
            if v:  # Only show non-empty fields
                html_fm += f"<tr><th>{str(k).title()}</th><td>{v}</td></tr>\n"
        html_fm += "</table>\n<hr/>\n"

    # Convert body to HTML for viewing
    html_content = html_fm + markdown.markdown(
        body, extensions=["fenced_code", "tables"]
    )

    return frontmatter, body, html_content


def ingest_all() -> None:
    logger.info("ingest_started", directory=str(BRAIN_DIR))
    init_db()

    with SessionLocal() as session:
        # Clear existing data for a full sync
        session.execute(text("DELETE FROM document_tag"))
        session.query(Document).delete()
        session.query(Tag).delete()
        session.commit()

        tags_cache: Dict[str, Tag] = {}

        count = 0
        for filepath in BRAIN_DIR.rglob("*.md"):
            # Skip excluded dirs
            if any(part in EXCLUDE_DIRS for part in filepath.parts):
                continue

            rel_path = filepath.relative_to(BRAIN_DIR).as_posix()

            try:
                fm, body, html = parse_markdown_file(filepath)

                raw_tags = fm.get("tags", [])
                if isinstance(raw_tags, str):
                    tag_list = [t.strip() for t in raw_tags.split(",") if t.strip()]
                elif isinstance(raw_tags, list):
                    tag_list = []
                    for t in raw_tags:
                        if isinstance(t, str):
                            tag_list.extend(
                                [x.strip() for x in t.split(",") if x.strip()]
                            )
                        else:
                            tag_list.append(str(t).strip())
                else:
                    tag_list = []

                # Deduplicate tags
                tag_list = list(dict.fromkeys(tag_list))

                tags_str = ", ".join(tag_list)

                doc = Document(
                    path=rel_path,
                    title=fm.get("title", ""),
                    type=fm.get("type", ""),
                    description=fm.get("description", ""),
                    tags=tags_str,
                    content=body,
                    html_content=html,
                )

                for tag_name in tag_list:
                    if tag_name not in tags_cache:
                        tag_obj = session.query(Tag).filter_by(name=tag_name).first()
                        if not tag_obj:
                            tag_obj = Tag(name=tag_name)
                            session.add(tag_obj)
                        tags_cache[tag_name] = tag_obj
                    doc.tags_rel.append(tags_cache[tag_name])

                session.add(doc)
                count += 1
            except Exception as e:
                logger.error("file_ingest_error", file=rel_path, error=str(e))

        session.commit()
        logger.info("ingest_completed", total_documents=count)


if __name__ == "__main__":
    ingest_all()
