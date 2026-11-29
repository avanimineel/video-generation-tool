import os
from urllib.parse import unquote
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from app.services.translation_service import translation_service
from app.services.translation_training import load_accepted_pairs, promote_chosen_line, run_training, training_status

router = APIRouter(prefix="/api/training", tags=["training"])


class ChoiceRequest(BaseModel):
    source_text: str = ""
    english: str = ""
    domain: str = "general"
    earlier_lines: list[str] = []


class ChooseRequest(BaseModel):
    source_text: str
    english: str
    domain: str = "general"
    project_id: str = ""
    start_sec: float = 0
    end_sec: float = 0


class SectionNoteRequest(BaseModel):
    source_text: str = ""
    english: str = ""
    domain: str = "general"
    earlier_lines: list[str] = []


class KeepSectionNoteRequest(BaseModel):
    project_id: str
    caption_id: str = ""
    source_text: str = ""
    spoken_text: str = ""
    note: str
    start_sec: float = 0
    end_sec: float = 0


@router.get("")
def get_training_status():
    return training_status()


@router.post("/choices")
def caption_choices(req: ChoiceRequest):
    return {"options": translation_service.caption_choices(req.source_text, req.english, req.domain, req.earlier_lines)}


@router.post("/section-note")
def suggest_section_note(req: SectionNoteRequest):
    try:
        result = translation_service.suggest_section_note(
            req.source_text,
            req.english,
            domain=req.domain,
            earlier_lines=req.earlier_lines,
        )
    except ValueError as exc:
        status = 400 if "source line" in str(exc).lower() else 503
        raise HTTPException(status_code=status, detail=str(exc)) from exc
    return result


@router.post("/section-note/keep")
def keep_section_note(req: KeepSectionNoteRequest):
    from app.services.caption_mappings import save_section_note
    try:
        example = save_section_note(req.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"success": True, "note": example.get("note") or ""}


@router.post("/choose")
def choose_line(req: ChooseRequest):
    taught = promote_chosen_line(
        req.source_text,
        req.english,
        domain=req.domain,
        project_id=req.project_id,
        start_sec=req.start_sec,
        end_sec=req.end_sec,
    )
    return {
        "taught": taught,
        "detail": "This section was saved for new videos." if taught else "This wording stays on the video only. It was not taught because it misses the medical meaning.",
    }


class SceneCardBody(BaseModel):
    subject: str = ""
    action: str = ""
    setting: str = ""
    entities: list[str] = []


class AcceptSceneRequest(BaseModel):
    lines: list[str]
    card: SceneCardBody
    project_id: str = ""


@router.get("/scene-cards")
def scene_card_status():
    from app.services.paper_purple_scenes import load_accepted_cards
    return {"accepted": len(load_accepted_cards(1000))}


@router.post("/scene-cards")
def keep_scene_card(req: AcceptSceneRequest):
    from app.services.paper_purple_scenes import accept_scene
    try:
        saved = accept_scene(req.lines, req.card.model_dump(), req.project_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return saved


class TrainLookRequest(BaseModel):
    project_id: str
    look_id: str


@router.post("/look")
def train_look_job(req: TrainLookRequest):
    from app.services.look_training import train_project_look
    try:
        return train_project_look(req.project_id, req.look_id)
    except LookupError:
        raise HTTPException(status_code=404, detail="That video is not on this server.") from None
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


_VIDEO_EXT = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi"}


async def _save_look_upload(request: Request):
    from app.core.config import settings

    raw_name = request.headers.get("x-filename", "video.mp4")
    try:
        name = os.path.basename(unquote(raw_name)) or "video.mp4"
    except Exception:
        name = os.path.basename(raw_name) or "video.mp4"
    ext = os.path.splitext(name)[1].lower()
    if ext not in _VIDEO_EXT:
        raise ValueError("Upload a video file.")
    folder = settings.projects_dir / "look_uploads"
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / f"{uuid4().hex[:10]}_{name}"
    size = 0
    with dest.open("wb") as handle:
        async for chunk in request.stream():
            size += len(chunk)
            handle.write(chunk)
    if size == 0:
        dest.unlink(missing_ok=True)
        raise ValueError("That video file is empty.")
    return dest


@router.post("/look-upload")
async def train_look_upload(request: Request, look_id: str, domain: str = "general"):
    """Train one look from an uploaded video. The open editor project is left alone."""
    import asyncio

    from app.services.look_training import train_media
    from app.services.project_manager import project_domain

    try:
        path = await _save_look_upload(request)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    try:
        return await asyncio.to_thread(train_media, str(path), look_id, project_domain(domain))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/run")
def run_training_job():
    report = run_training(load_accepted_pairs())
    return {
        "promoted": report.promoted,
        "reason": report.reason,
        "accepted_pairs": report.accepted_pairs,
        "train_count": report.train_count,
        "holdout_count": report.holdout_count,
        "baseline_errors": report.baseline_errors,
        "candidate_errors": report.candidate_errors,
        "promoted_pairs": report.promoted_pairs,
    }
