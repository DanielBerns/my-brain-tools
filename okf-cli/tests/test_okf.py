"""Tests for okf_cli.okf — core markdown parsing and writing utilities."""

from okf_cli.okf import (
    get_current_timestamp,
    parse_markdown_file,
    write_markdown_file,
)

# ---------------------------------------------------------------------------
# get_current_timestamp
# ---------------------------------------------------------------------------


def test_get_current_timestamp_format() -> None:
    ts = get_current_timestamp()
    # Must match ISO 8601 UTC: YYYY-MM-DDTHH:MM:SSZ
    assert len(ts) == 20
    assert ts.endswith("Z")
    assert ts[4] == "-"
    assert ts[7] == "-"
    assert ts[10] == "T"


# ---------------------------------------------------------------------------
# parse_markdown_file
# ---------------------------------------------------------------------------


def test_parse_markdown_file_with_frontmatter(tmp_path) -> None:  # type: ignore[no-untyped-def]
    md_file = tmp_path / "test.md"
    md_file.write_text(
        "---\ntype: Concept\ntitle: Test\ntags: [python]\n---\n\n# Test\n",
        encoding="utf-8",
    )
    fm, body = parse_markdown_file(md_file)

    assert fm["type"] == "Concept"
    assert fm["title"] == "Test"
    assert fm["tags"] == ["python"]
    assert "# Test" in body


def test_parse_markdown_file_without_frontmatter(tmp_path) -> None:  # type: ignore[no-untyped-def]
    md_file = tmp_path / "plain.md"
    md_file.write_text("# Just a heading\n", encoding="utf-8")
    fm, body = parse_markdown_file(md_file)

    assert fm == {}
    assert "# Just a heading" in body


def test_parse_markdown_file_empty(tmp_path) -> None:  # type: ignore[no-untyped-def]
    md_file = tmp_path / "empty.md"
    md_file.write_text("", encoding="utf-8")
    fm, body = parse_markdown_file(md_file)

    assert fm == {}
    assert body == ""


# ---------------------------------------------------------------------------
# write_markdown_file / round-trip
# ---------------------------------------------------------------------------


def test_write_markdown_file_roundtrip(tmp_path) -> None:  # type: ignore[no-untyped-def]
    md_file = tmp_path / "roundtrip.md"
    frontmatter = {
        "type": "Project",
        "title": "My Project",
        "description": "A test project.",
        "tags": ["python", "test"],
        "timestamp": "2026-01-01T00:00:00Z",
    }
    body = "\n# My Project\n\nSome content.\n"

    write_markdown_file(md_file, frontmatter.copy(), body)

    assert md_file.exists()
    fm_back, body_back = parse_markdown_file(md_file)

    assert fm_back["type"] == "Project"
    assert fm_back["title"] == "My Project"
    assert fm_back["tags"] == ["python", "test"]
    assert "Some content." in body_back


def test_write_markdown_file_key_order(tmp_path) -> None:  # type: ignore[no-untyped-def]
    """'type' should always appear before 'title' in the written frontmatter."""
    md_file = tmp_path / "order.md"
    write_markdown_file(
        md_file,
        {
            "title": "Order Test",
            "type": "Concept",
            "tags": [],
            "timestamp": "2026-01-01T00:00:00Z",
        },
        "\n# Order Test\n",
    )
    raw = md_file.read_text(encoding="utf-8")
    type_pos = raw.index("type:")
    title_pos = raw.index("title:")
    assert type_pos < title_pos


def test_write_markdown_file_creates_parent_dirs(tmp_path) -> None:  # type: ignore[no-untyped-def]
    md_file = tmp_path / "nested" / "dir" / "file.md"
    write_markdown_file(
        md_file,
        {
            "type": "Concept",
            "title": "Nested",
            "tags": [],
            "timestamp": "2026-01-01T00:00:00Z",
        },
        "\n# Nested\n",
    )
    assert md_file.exists()
