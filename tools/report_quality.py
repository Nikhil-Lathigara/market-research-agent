import re
from datetime import datetime
from pathlib import Path


TIMESTAMP_MARKER = re.compile(r"^<!-- generated_at: (.+) -->$")
GENERATED_LINE = re.compile(r"^\*\*Generated:\*\* (.+)$")
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
TABLE_SEPARATOR = re.compile(r"^\|[\s:|-]+\|$")
PLACEHOLDERS = {"[todo]", "todo", "tbd", "not provided", "not specified", "???"}


def stamp_report(report_text: str, generated_at: datetime) -> str:
    """Add a readable generation time and machine-readable timestamp to a report."""
    readable = generated_at.strftime("%B %d, %Y at %I:%M %p %Z").strip()
    marker = f"<!-- generated_at: {generated_at.isoformat(timespec='microseconds')} -->"
    lines = [
        line for line in report_text.splitlines()
        if not TIMESTAMP_MARKER.fullmatch(line.strip())
        and not GENERATED_LINE.fullmatch(line.strip())
    ]

    title_index = next(
        (index for index, line in enumerate(lines) if re.match(r"^#\s+", line)),
        -1,
    )
    insert_at = title_index + 1 if title_index >= 0 else 0
    while insert_at < len(lines) and not lines[insert_at].strip():
        del lines[insert_at]
    lines[insert_at:insert_at] = [f"**Generated:** {readable}", marker, ""]
    return "\n".join(lines).strip() + "\n"


def get_report_timestamp(report_text: str) -> datetime | None:
    for line in report_text.splitlines():
        match = TIMESTAMP_MARKER.fullmatch(line.strip())
        if match:
            return datetime.fromisoformat(match.group(1))
    return None


def get_readable_report_timestamp(report_text: str) -> str | None:
    for line in report_text.splitlines():
        match = GENERATED_LINE.fullmatch(line.strip())
        if match:
            return match.group(1)
    return None


def timestamped_report_path(report_path: Path, generated_at: datetime) -> Path:
    timestamp = generated_at.strftime("%Y%m%d_%H%M%S_%f")
    return report_path.with_name(f"{report_path.stem}_{timestamp}{report_path.suffix}")


def _table_cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def analyze_markdown_report(report_text: str) -> dict:
    """Check for empty report sections/fields and common Markdown structure errors."""
    issues: list[dict[str, str | int]] = []

    def add_issue(code: str, line_number: int, message: str) -> None:
        issues.append({"code": code, "line": line_number, "message": message})

    lines = report_text.splitlines()
    visible_lines = [
        "" if TIMESTAMP_MARKER.fullmatch(line.strip()) else line
        for line in lines
    ]

    if not any(line.strip() for line in visible_lines):
        add_issue("empty_report", 1, "The report contains no content.")
        return {"passed": False, "issue_count": len(issues), "issues": issues}

    headings: list[tuple[int, int]] = []
    for index, line in enumerate(visible_lines):
        heading_match = HEADING.match(line)
        if heading_match:
            level = len(heading_match.group(1))
            headings.append((index, level))
            if headings and len(headings) > 1:
                previous_level = headings[-2][1]
                if level > previous_level + 1:
                    add_issue(
                        "heading_level_jump",
                        index + 1,
                        f"Heading level jumps from H{previous_level} to H{level}.",
                    )

    if not any(level == 1 for _, level in headings):
        add_issue("missing_title", 1, "The report has no top-level (#) title.")

    for heading_index, (line_index, level) in enumerate(headings):
        next_heading_index = len(visible_lines)
        for later_index, later_level in headings[heading_index + 1:]:
            if later_level <= level:
                next_heading_index = later_index
                break
        has_content = any(
            line.strip()
            and not line.lstrip().startswith("<!--")
            and not line.strip().endswith("-->")
            and not HEADING.match(line)
            for line in visible_lines[line_index + 1:next_heading_index]
        )
        if not has_content:
            heading_text = HEADING.match(visible_lines[line_index]).group(2)
            add_issue(
                "empty_section",
                line_index + 1,
                f"Section '{heading_text}' has no content.",
            )

    fence_lines = [
        index + 1 for index, line in enumerate(visible_lines)
        if re.match(r"^\s*(```|~~~)", line)
    ]
    if len(fence_lines) % 2:
        add_issue(
            "unclosed_code_fence",
            fence_lines[-1],
            "A fenced code block is not closed.",
        )

    index = 0
    while index < len(visible_lines):
        line = visible_lines[index]
        if not line.lstrip().startswith("|"):
            index += 1
            continue

        table_start = index
        table_lines = []
        while index < len(visible_lines) and visible_lines[index].lstrip().startswith("|"):
            table_lines.append(visible_lines[index])
            index += 1

        if len(table_lines) < 2 or not TABLE_SEPARATOR.fullmatch(table_lines[1].strip()):
            add_issue(
                "invalid_table_separator",
                table_start + 2,
                "Markdown table is missing a valid separator row.",
            )
            continue

        expected_columns = len(_table_cells(table_lines[0]))
        for offset, table_line in enumerate(table_lines):
            line_number = table_start + offset + 1
            cells = _table_cells(table_line)
            if len(cells) != expected_columns:
                add_issue(
                    "inconsistent_table_columns",
                    line_number,
                    f"Table row has {len(cells)} columns; expected {expected_columns}.",
                )
            if offset == 1:
                continue
            for cell_index, cell in enumerate(cells, start=1):
                if not cell:
                    add_issue(
                        "empty_table_cell",
                        line_number,
                        f"Table cell {cell_index} is empty.",
                    )
                elif cell.lower().strip("*_` ") in PLACEHOLDERS:
                    add_issue(
                        "placeholder_value",
                        line_number,
                        f"Table cell {cell_index} contains a placeholder value.",
                    )

    for line_number, line in enumerate(visible_lines, start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith("|"):
            continue
        if stripped.lower().strip("*_` ") in PLACEHOLDERS:
            add_issue(
                "placeholder_value",
                line_number,
                "The report contains a placeholder value.",
            )

    return {
        "passed": not issues,
        "issue_count": len(issues),
        "issues": issues,
    }
