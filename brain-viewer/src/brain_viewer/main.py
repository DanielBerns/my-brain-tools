import logging
import sys
from contextlib import asynccontextmanager
from typing import Any, AsyncGenerator, Dict, Optional

import structlog
from fastapi import Depends, FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from .config import config
from .database import Document, SessionLocal, Tag
from .ingest import ingest_all

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

file_handler = logging.FileHandler("brain_viewer.log")
logging.basicConfig(
    format="%(message)s",
    handlers=[file_handler, logging.StreamHandler(sys.stdout)],
    level=logging.INFO,
)

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    logger.info("startup", message="Initializing database and ingesting documents")
    ingest_all()
    yield
    logger.info("shutdown", message="Shutting down server")


app = FastAPI(lifespan=lifespan)

BRAIN_DIR = config.get_brain_dir()
app.mount("/files", StaticFiles(directory=str(BRAIN_DIR)), name="files")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/api/search")
def search_documents(
    q: Optional[str] = Query(None),
    tag: Optional[str] = Query(None),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    logger.info("search_query", query=q, tag=tag)

    if not q and not tag:
        return {"results": []}

    try:
        if q and tag:
            safe_q = q.strip().replace('"', '""')
            match_query = f'"{safe_q}"*'
            sql = """
                SELECT fts.path, fts.title, fts.type, fts.description, fts.tags, snippet(document_fts, 5, '<b>', '</b>', '...', 10) as snippet
                FROM document_fts fts
                JOIN documents d ON fts.rowid = d.id
                JOIN document_tag dt ON d.id = dt.document_id
                JOIN tags t ON dt.tag_id = t.id
                WHERE document_fts MATCH :match_query AND t.name = :tag
                ORDER BY rank
                LIMIT 50
            """
            result = db.execute(
                text(sql), {"match_query": match_query, "tag": tag.strip()}
            )
        elif q:
            safe_q = q.strip().replace('"', '""')
            match_query = f'"{safe_q}"*'
            sql = """
                SELECT path, title, type, description, tags, snippet(document_fts, 5, '<b>', '</b>', '...', 10) as snippet
                FROM document_fts 
                WHERE document_fts MATCH :match_query
                ORDER BY rank
                LIMIT 50
            """
            result = db.execute(text(sql), {"match_query": match_query})
        elif tag:
            sql = """
                SELECT d.path, d.title, d.type, d.description, d.tags, '' as snippet
                FROM documents d
                JOIN document_tag dt ON d.id = dt.document_id
                JOIN tags t ON dt.tag_id = t.id
                WHERE t.name = :tag
                LIMIT 50
            """
            result = db.execute(text(sql), {"tag": tag.strip()})

        items = []
        for row in result:
            items.append(
                {
                    "path": row.path,
                    "title": row.title or row.path,
                    "type": row.type,
                    "description": row.description,
                    "tags": [t.strip() for t in row.tags.split(",")]
                    if row.tags
                    else [],
                    "snippet": row.snippet,
                }
            )
        return {"results": items}
    except Exception as e:
        logger.error("search_error", error=str(e), q=q, tag=tag)
        return {"results": []}


@app.get("/api/tags")
def get_tags(db: Session = Depends(get_db)) -> Dict[str, Any]:
    logger.info("fetch_tags")
    tags = [tag.name for tag in db.query(Tag).order_by(Tag.name).all()]
    return {"tags": tags}


def dict_to_sorted_array(node: Dict[str, Any]) -> Dict[str, Any]:
    if "children" in node:
        children = list(node["children"].values())
        children.sort(
            key=lambda x: (0 if x["type"] == "folder" else 1, x["name"].lower())
        )
        for child in children:
            dict_to_sorted_array(child)
        node["children"] = children
    return node


@app.get("/api/tree")
def get_tree(db: Session = Depends(get_db)) -> Dict[str, Any]:
    logger.info("fetch_tree")
    docs = db.query(Document).all()
    tree = {"name": "root", "type": "folder", "children": {}}

    for doc in docs:
        parts = doc.path.split("/")
        current = tree
        for i, part in enumerate(parts):
            if i == len(parts) - 1:
                current["children"][part] = {  # type: ignore
                    "name": part,
                    "title": doc.title or part,
                    "type": "file",
                    "path": doc.path,
                }
            else:
                if part not in current["children"]:
                    current["children"][part] = {  # type: ignore
                        "name": part,
                        "type": "folder",
                        "children": {},
                    }
                current = current["children"][part]  # type: ignore

    return {"tree": dict_to_sorted_array(tree)}


@app.get("/api/document")
def get_document(path: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    logger.info("fetch_document", path=path)
    doc = db.query(Document).filter(Document.path == path).first()
    if not doc:
        return {"error": "Not found"}
    return {"title": doc.title, "type": doc.type, "html_content": doc.html_content}
