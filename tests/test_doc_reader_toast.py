"""Regression checks for contextual Reader export and actual export paths."""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DOC_READER = REPO_ROOT / "frontend/src/components/DocReaderModal.tsx"
APP = REPO_ROOT / "frontend/src/App.tsx"
EXPORT = REPO_ROOT / "frontend/src/views/ExportView.tsx"
PY_BRIDGE = REPO_ROOT / "src/docharvest/gui/bridge.py"


def test_doc_reader_no_res_file_reference():
    text = DOC_READER.read_text(encoding="utf-8")
    assert "res.file" not in text


def test_doc_reader_uses_contextual_export():
    reader = DOC_READER.read_text(encoding="utf-8")
    assert "onOpenExport(domain)" in reader
    assert "pyApi.exportDoc(" not in reader
    app = APP.read_text(encoding="utf-8")
    assert "setReaderTarget(null); handleOpenExportFromStudio(domain)" in app


def test_export_view_reports_only_confirmed_path():
    text = EXPORT.read_text(encoding="utf-8")
    assert "res.file" not in text
    assert "res.success && res.path" in text
    assert "lastExport.path" in text


def test_bridge_export_doc_returns_path_field():
    text = PY_BRIDGE.read_text(encoding="utf-8")
    method = text.index("def export_doc")
    assert '"path"' in text[method:method + 8000]
