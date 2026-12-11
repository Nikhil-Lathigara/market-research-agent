import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import tools.report_finalization as report_finalization


def test_finalization_checks_and_exports_report(monkeypatch, tmp_path):
    report_path = tmp_path / "final_market_research_report.md"
    report_path.write_text("# Final Report\n\nReport contents.\n", encoding="utf-8")
    export_calls = []

    def export_report(**kwargs):
        export_calls.append(kwargs)
        return {
            "status": "exported",
            "document_url": "https://docs.google.com/document/d/example/edit",
            "pdf_path": str(tmp_path / "final_market_research_report_20261209.pdf"),
        }

    monkeypatch.setattr(
        report_finalization,
        "export_markdown_to_google_docs",
        export_report,
    )

    quality_result, export_result = report_finalization.finalize_report(report_path)

    saved_quality = json.loads(
        (tmp_path / "report_quality.json").read_text(encoding="utf-8")
    )
    assert quality_result["passed"] is True
    assert saved_quality == quality_result
    assert export_result["status"] == "exported"
    assert export_calls == [{"report_path": report_path, "export_pdf": True}]

