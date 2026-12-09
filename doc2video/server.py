"""Minimal web UI: upload a file, watch progress, download the results.

Jobs run in a background thread and their state is kept in <data>/jobs/<id>/job.json.
Intended for local or trusted-network use; there is no authentication.
"""

from __future__ import annotations

import json
import re
import threading
import traceback
import uuid
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from . import __version__
from .config import Settings
from .ingest import SUPPORTED_EXTENSIONS

STATIC = Path(__file__).resolve().parent / "static"
MEDIA_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm", ".m4a", ".mp3", ".wav"}
TRANSCRIPT_EXTENSIONS = {".srt", ".vtt", ".json"}
MAX_UPLOAD_BYTES = 2 * 1024**3


def _safe_name(name: str | None, fallback: str) -> str:
    stem = Path(name or fallback).name
    clean = re.sub(r"[^\w.\-]+", "_", stem).strip("._")
    return clean[:120] or fallback


def create_app(data_dir: Path, *, mock: bool = False) -> FastAPI:
    jobs_dir = data_dir / "jobs"
    jobs_dir.mkdir(parents=True, exist_ok=True)
    lock = threading.Lock()
    app = FastAPI(title="doc2video", version=__version__)

    def job_dir(job_id: str) -> Path:
        if not re.fullmatch(r"[0-9a-f]{12}", job_id):
            raise HTTPException(404, "job not found")
        path = jobs_dir / job_id
        if not (path / "job.json").is_file():
            raise HTTPException(404, "job not found")
        return path

    def read_job(job_id: str) -> dict[str, Any]:
        return json.loads((job_dir(job_id) / "job.json").read_text(encoding="utf-8"))

    def write_job(path: Path, **patch: Any) -> None:
        with lock:
            file = path / "job.json"
            state = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
            state.update(patch, updated_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
            tmp = file.with_suffix(".tmp")
            tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(file)

    def run_job(path: Path, kind: str, source: Path, settings: Settings, options: dict[str, Any]) -> None:
        def progress(percent: int, message: str) -> None:
            write_job(path, progress=percent, message=message)

        write_job(path, status="running")
        try:
            if kind == "report":
                from .pipeline import make_report_video

                result = make_report_video(source, path / "out", settings, style=options.get("style", ""),
                                           audience=options.get("audience", ""), progress=progress)
            else:
                from .interview import process_interview

                result = process_interview(source, path / "out", settings, transcript=options.get("transcript"),
                                           keep_original=options.get("keep_original", True),
                                           burn=options.get("burn", False), progress=progress)
            files = sorted(p.name for p in (path / "out").iterdir()
                           if p.is_file() and p.suffix in {".mp4", ".m4a", ".srt", ".ass", ".md", ".json"})
            write_job(path, status="done", progress=100, message="done", result=result, files=files)
        except Exception as exc:  # noqa: BLE001 - surface any failure to the UI
            (path / "error.log").write_text(traceback.format_exc(), encoding="utf-8")
            write_job(path, status="error", message=str(exc)[:500])

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(STATIC / "index.html")

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        settings = Settings.from_env()
        return {"ok": True, "version": __version__, "mock": mock, "target_lang": settings.target_lang}

    @app.post("/api/jobs")
    async def create_job(
        file: UploadFile = File(...),
        kind: str = Form("report"),
        lang: str = Form(""),
        source_lang: str = Form(""),
        style: str = Form(""),
        audience: str = Form(""),
        burn: bool = Form(False),
        keep_original: bool = Form(True),
        transcript: UploadFile | None = File(None),
    ) -> dict[str, Any]:
        if kind not in {"report", "interview"}:
            raise HTTPException(400, "kind must be report or interview")
        name = _safe_name(file.filename, "upload")
        allowed = SUPPORTED_EXTENSIONS if kind == "report" else MEDIA_EXTENSIONS
        if Path(name).suffix.lower() not in allowed:
            raise HTTPException(400, f"unsupported file type for {kind}: {Path(name).suffix}")
        job_id = uuid.uuid4().hex[:12]
        path = jobs_dir / job_id
        (path / "in").mkdir(parents=True)
        source = path / "in" / name
        size = 0
        with source.open("wb") as out:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_UPLOAD_BYTES:
                    raise HTTPException(413, "file too large")
                out.write(chunk)
        options: dict[str, Any] = {"style": style, "audience": audience, "burn": burn, "keep_original": keep_original}
        if transcript is not None and transcript.filename:
            tname = _safe_name(transcript.filename, "transcript.srt")
            if Path(tname).suffix.lower() not in TRANSCRIPT_EXTENSIONS:
                raise HTTPException(400, "transcript must be .srt, .vtt or .json")
            options["transcript"] = path / "in" / tname
            options["transcript"].write_bytes(await transcript.read())
        settings = Settings.from_env()
        if lang:
            settings = replace(settings, target_lang=lang)
        if source_lang:
            settings = replace(settings, source_lang=source_lang)
        if mock:
            settings = settings.with_mock()
        write_job(path, id=job_id, kind=kind, input=name, status="queued", progress=0, message="queued",
                  created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        threading.Thread(target=run_job, args=(path, kind, source, settings, options), daemon=True).start()
        return read_job(job_id)

    @app.get("/api/jobs")
    def list_jobs() -> dict[str, Any]:
        items = []
        for path in sorted(jobs_dir.iterdir(), reverse=True):
            if (path / "job.json").is_file():
                items.append(json.loads((path / "job.json").read_text(encoding="utf-8")))
        items.sort(key=lambda j: j.get("created_at", ""), reverse=True)
        return {"jobs": items[:50]}

    @app.get("/api/jobs/{job_id}")
    def get_job(job_id: str) -> dict[str, Any]:
        return read_job(job_id)

    @app.get("/api/jobs/{job_id}/files/{name}")
    def get_file(job_id: str, name: str) -> FileResponse:
        job = read_job(job_id)
        if name not in (job.get("files") or []):
            raise HTTPException(404, "file not found")
        return FileResponse(job_dir(job_id) / "out" / name, filename=name)

    return app
