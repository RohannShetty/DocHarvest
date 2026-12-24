"""Regression checks for the server-owned batch capture UI."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STUDIO = ROOT / "frontend/src/views/CaptureStudio/index.tsx"
STREAM = ROOT / "frontend/src/views/CaptureStudio/hooks/useCaptureStream.ts"
API = ROOT / "frontend/src/lib/bridge.ts"


def test_capture_studio_has_run_batch_button():
    text = STUDIO.read_text(encoding="utf-8")
    assert "Run Batch" in text
    assert "controller.start(sources, config.getApiOptions(), activeMode)" in text


def test_capture_studio_has_cancel_batch_button():
    text = STUDIO.read_text(encoding="utf-8")
    assert "Cancel Batch" in text
    assert "controller.cancel()" in text


def test_capture_studio_submits_one_server_owned_batch():
    stream = STREAM.read_text(encoding="utf-8")
    assert 'mode === "batch" ? await pyApi.startBatch(urls, options)' in stream
    assert "pyApi.cancelCapture(job.id)" in stream
    api = API.read_text(encoding="utf-8")
    assert "start_batch(urls, options)" in api
