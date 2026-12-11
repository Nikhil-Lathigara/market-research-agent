import sys
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from tools.report_quality import (
    analyze_markdown_report,
    get_readable_report_timestamp,
    get_report_timestamp,
    stamp_report,
    timestamped_report_path,
)


def test_report_timestamp_is_readable_and_round_trips():
    generated_at = datetime(2026, 12, 9, 8, 35, tzinfo=timezone.utc)

    report = stamp_report("# Market Report\n\nContent.", generated_at)

    assert "**Generated:** December 09, 2026 at 08:35 AM UTC" in report
    assert get_readable_report_timestamp(report) == "December 09, 2026 at 08:35 AM UTC"
    assert get_report_timestamp(report) == generated_at
    assert stamp_report(report, generated_at).count("**Generated:**") == 1


def test_timestamped_report_path_keeps_original_name(tmp_path):
    generated_at = datetime(2026, 12, 9, 8, 35, tzinfo=timezone.utc)

    path = timestamped_report_path(tmp_path / "report.md", generated_at)

    assert path.parent == tmp_path
    assert path.name.startswith("report_20261209_083500_")
    assert path.suffix == ".md"


def test_report_quality_detects_empty_fields_and_formatting_errors():
    report = (
        "# Report\n\n"
        "## Empty section\n\n"
        "## Next section\n\n"
        "#### Skipped heading level\n"
        "TBD\n\n"
        "| Name | Price |\n"
        "| --- | --- |\n"
        "| Product | |\n\n"
        "```python\nprint('unclosed')\n"
    )

    result = analyze_markdown_report(report)
    codes = {issue["code"] for issue in result["issues"]}

    assert result["passed"] is False
    assert {
        "empty_section",
        "heading_level_jump",
        "placeholder_value",
        "empty_table_cell",
        "unclosed_code_fence",
    }.issubset(codes)


def test_valid_report_has_no_quality_issues():
    report = (
        "# Report\n\n"
        "## Overview\n\n"
        "All sections are populated.\n\n"
        "| Name | Status |\n"
        "| --- | --- |\n"
        "| Product | Complete |\n"
    )

    assert analyze_markdown_report(report) == {
        "passed": True,
        "issue_count": 0,
        "issues": [],
    }

