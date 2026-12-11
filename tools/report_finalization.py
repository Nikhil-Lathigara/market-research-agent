import json
from pathlib import Path

from tools.export_docs import export_markdown_to_google_docs
from tools.report_quality import analyze_markdown_report


def finalize_report(report_path: Path) -> tuple[dict, dict]:
    """Run final Markdown checks and export the report to Google Docs and PDF."""
    report_text = report_path.read_text(encoding="utf-8")
    quality_result = analyze_markdown_report(report_text)
    quality_path = report_path.with_name("report_quality.json")
    quality_path.write_text(
        json.dumps(quality_result, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    export_result = export_markdown_to_google_docs(
        report_path=report_path,
        export_pdf=True,
    )
    return quality_result, export_result

