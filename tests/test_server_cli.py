import time

import pytest

from conftest import requires_ffmpeg
from doc2video.cli import main
from doc2video.demo import sample_document

fastapi = pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from doc2video.server import create_app  # noqa: E402


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DOC2VIDEO_WIDTH", "640")
    monkeypatch.setenv("DOC2VIDEO_HEIGHT", "360")
    return TestClient(create_app(tmp_path / "data", mock=True))


def test_health_and_index(client):
    assert client.get("/api/health").json()["mock"] is True
    assert "doc2video" in client.get("/").text


def test_rejects_wrong_file_type(client):
    res = client.post("/api/jobs", data={"kind": "report"}, files={"file": ("x.exe", b"MZ")})
    assert res.status_code == 400


def test_unknown_job_and_file(client):
    assert client.get("/api/jobs/zzz").status_code == 404
    assert client.get("/api/jobs/000000000000/files/..%2F..%2Fjob.json").status_code == 404


@requires_ffmpeg
def test_report_job_runs(client):
    data = sample_document().read_bytes()
    job = client.post("/api/jobs", data={"kind": "report", "lang": "ja"}, files={"file": ("sample.md", data)}).json()
    for _ in range(120):
        job = client.get(f"/api/jobs/{job['id']}").json()
        if job["status"] in {"done", "error"}:
            break
        time.sleep(0.5)
    assert job["status"] == "done", job
    assert "video.mp4" in job["files"]
    res = client.get(f"/api/jobs/{job['id']}/files/video.mp4")
    assert res.status_code == 200 and len(res.content) > 10_000
    assert client.get(f"/api/jobs/{job['id']}/files/plan.json").status_code == 200
    assert client.get(f"/api/jobs/{job['id']}/files/narration.wav").status_code == 404  # not listed


def test_cli_plan_only(tmp_path, capsys):
    assert main(["report", str(sample_document()), "-o", str(tmp_path / "o"), "--mock", "--plan-only"]) == 0
    assert '"plan_source": "fallback"' in capsys.readouterr().out


def test_cli_reports_errors_without_traceback(tmp_path, capsys):
    assert main(["report", str(tmp_path / "missing.xlsx"), "--mock"]) == 1
    err = capsys.readouterr().err
    assert "error: unsupported file type" in err and "Traceback" not in err
