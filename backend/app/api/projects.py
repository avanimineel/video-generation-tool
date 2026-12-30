from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.core.models import ProjectState
from app.services.project_manager import project_manager, same_project_content

router = APIRouter(prefix="/api/projects", tags=["projects"])

class CreateProjectRequest(BaseModel):
    name: str
    aspect_ratio: str = "9:16"
    source_media_path: Optional[str] = None
    domain_profile: str = "general"

class RenameProjectRequest(BaseModel):
    new_name: str

class RelinkMediaRequest(BaseModel):
    new_source_path: str

@router.get("/overlay-styles")
def overlay_style_catalog(domain: str = "general"):
    from app.services.overlay_styles import (
        default_look,
        finishes_for_domain,
        finish_from_styles,
        load_creator_preset,
        look_from_styles,
        looks_for_domain,
        recommended_ids,
        styles_for_domain,
    )
    preset = load_creator_preset(domain)
    saved = preset.get("styles") or []
    return {
        "domain": domain,
        "styles": styles_for_domain(domain),
        "recommended": recommended_ids(domain),
        "preset": preset,
        "looks": looks_for_domain(domain),
        "finishes": finishes_for_domain(domain),
        "default_look": look_from_styles(saved) or default_look(domain),
        "default_finish": finish_from_styles(saved, look_from_styles(saved) or default_look(domain)),
    }


@router.get("")
async def list_projects():
    return {'projects': project_manager.list_projects()}

@router.post("")
async def create_project(req: CreateProjectRequest):
    project = project_manager.create_project(req.name, req.aspect_ratio, req.source_media_path, req.domain_profile)
    return project

class BulkDownloadRequest(BaseModel):
    project_ids: list[str]

@router.post('/bulk/download')
def bulk_download(req: BulkDownloadRequest):
    import json, tempfile, zipfile, re
    from pathlib import Path
    from fastapi.responses import FileResponse
    from starlette.background import BackgroundTask
    from app.core.config import settings
    ids=list(dict.fromkeys(req.project_ids))
    if not ids:raise HTTPException(400,'Select at least one project.')
    states=[]
    for pid in ids:
        if not re.fullmatch(r'[A-Za-z0-9_-]+',pid):raise HTTPException(400,'Invalid project identifier')
        state=project_manager.get_project(pid)
        if not state:raise HTTPException(404,'Selected project is unavailable')
        from app.services.auto_jobs import active
        if active(pid):raise HTTPException(409,'Wait for selected projects to finish processing.')
        states.append(state)
    handle=tempfile.NamedTemporaryFile(suffix='.zip',delete=False);target=Path(handle.name);handle.close()
    try:
        with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_STORED,allowZip64=True) as archive:
            for state in states:
                root=(settings.projects_dir/state.id).resolve()
                archive.writestr(state.id+'/project-state.json',state.model_dump_json(indent=2))
                for path in root.rglob('*'):
                    if path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root) and not any(part.startswith('.') for part in path.relative_to(root).parts):
                        archive.write(path,state.id+'/'+path.relative_to(root).as_posix())
                source=Path(state.source_media_path or '')
                if source.is_file() and not source.is_symlink() and not source.resolve().is_relative_to(root):
                    archive.write(source,state.id+'/source/'+source.name)
            archive.writestr('README.txt','Saved project edits, local assets, and existing exports. No new MP4 render is started by this download. Source paths may need relinking on another computer.')
        return FileResponse(target,filename='selected-projects.zip',media_type='application/zip',background=BackgroundTask(target.unlink,missing_ok=True))
    except Exception:
        target.unlink(missing_ok=True);raise

@router.get("/{project_id}")
async def get_project(project_id: str):
    state = project_manager.get_project(project_id)
    if not state:
        raise HTTPException(status_code=404, detail="Project not found")
    _recover_stale_making(state)
    from app.services.shortform_pipeline import fill_story_run

    return fill_story_run(state)

@router.put("/{project_id}")
async def save_project(project_id: str, state: ProjectState):
    if state.id != project_id:
        state.id = project_id
    from app.services.auto_jobs import active
    if active(project_id):raise HTTPException(status_code=409,detail='Automatic editing is running. Saved results are protected from stale browser state.')
    latest = project_manager.get_project(project_id)
    if not latest:raise HTTPException(404, 'Project not found')
    from app.services.shortform_pipeline import carry_storyline
    state.ai_ingestion = carry_storyline(dict(state.ai_ingestion or {}), latest.ai_ingestion or {})
    if ((latest.ai_ingestion or {}).get("compare") or {}).get("making"):
        state.graphics = latest.graphics
    project_manager.save_project(state)
    from app.services.overlay_styles import save_creator_preset
    save_creator_preset(state)
    return {'success': True, 'updated_at': state.updated_at}

@router.post("/{project_id}/autosave")
async def autosave_project(project_id: str, state: ProjectState):
    if state.id != project_id:
        state.id = project_id
    from app.services.auto_jobs import active
    if active(project_id):raise HTTPException(status_code=409,detail='Automatic editing is running. Saved results are protected from stale browser state.')
    latest=project_manager.get_project(project_id)
    if not latest:
        raise HTTPException(status_code=404, detail="Project not found or has been deleted.")
    if state.updated_at <= latest.updated_at and same_project_content(state, latest):
        return {'success': True, 'autosaved_at': latest.updated_at, 'subject_masks': {}}
    if state.updated_at != latest.updated_at:
        raise HTTPException(status_code=409,detail='A newer project version is saved. Reload it before editing.')
    from app.services.shortform_pipeline import carry_storyline
    state.ai_ingestion = carry_storyline(dict(state.ai_ingestion or {}), latest.ai_ingestion or {})
    making = ((latest.ai_ingestion or {}).get("compare") or {}).get("making")
    if making:
        state.graphics = latest.graphics
    from starlette.concurrency import run_in_threadpool
    from app.services.subject_layers import prepare_subject_layers
    await run_in_threadpool(prepare_subject_layers,state,state.graphics)
    current=project_manager.get_project(project_id)
    if not current or current.updated_at != latest.updated_at:
        raise HTTPException(status_code=409,detail='Project changed while preparing speaker masks. Reload before saving.')
    project_manager.save_project(state)
    masks={g.id:{k:g.parameters[k] for k in ('subject_mask','subject_mask_error') if k in g.parameters} for g in state.graphics if g.parameters.get('title_style') in ('behind_subject', 'cards_broll')}
    return {'success': True, 'autosaved_at': state.updated_at, 'subject_masks': masks}

class StorylineRequest(BaseModel):
    action: str = "update"
    story: str = ""
    why: str = ""
    beats: list = []
    name: str = ""
    version_id: str = ""
    guidance: str = ""
    keep_cuts: bool = False


@router.post("/{project_id}/storyline")
async def update_storyline(project_id: str, req: StorylineRequest):
    """Save a named story, open one already saved, or apply its pictures to this video."""
    from starlette.concurrency import run_in_threadpool
    from app.services.auto_jobs import active
    from app.services.shortform_pipeline import drop_story, focus_story, refresh_storyline, store_story

    if active(project_id):
        raise HTTPException(status_code=409, detail="Automatic editing is running. Wait for it to finish, then try the story again.")
    state = project_manager.get_project(project_id)
    if not state:
        raise HTTPException(status_code=404, detail="Project not found")
    action = str(req.action or "update").strip().lower()
    if action == "cancel":
        _cancel_scene_job(project_id)
        ingestion = dict(state.ai_ingestion or {})
        document = dict(ingestion.get("compare") or {})
        document["making"] = 0
        ingestion["compare"] = document
        state.ai_ingestion = ingestion
        from app.services.shortform_pipeline import fill_story_run, stamp_story_run

        stamp_story_run(state)
        project_manager.save_project(state)
        project = project_manager.get_project(project_id)
        return fill_story_run(project) if project else project

    try:
        if action in {"retry", "rerun_cuts"}:
            if _scene_job_running(project_id):
                raise HTTPException(status_code=409, detail="Pictures for this story are still being made.")
            keep_cuts = bool(req.keep_cuts or action == "rerun_cuts")
            await run_in_threadpool(lambda: refresh_storyline(state, scenes=False, guidance=str(req.guidance or "").strip(), keep_cuts=keep_cuts))
            from app.services.compare_tracks import drop_look_overlays

            drop_look_overlays(state)
            document = (state.ai_ingestion or {}).get("compare") or {}
            waiting = 0
            for beat in document.get("beats") or []:
                online = beat.get("online") or {}
                if online.get("show") and (online.get("rows") or online.get("subject") or online.get("action") or online.get("words")):
                    waiting += 1
            ingestion = dict(state.ai_ingestion or {})
            ingestion["errors"] = []
            if ingestion.get("status") in {"needs_configuration", "needs_review", "needs_attention"}:
                ingestion["status"] = "completed"
            document["making"] = waiting
            ingestion["compare"] = document
            state.ai_ingestion = ingestion
        elif action == "retry_failed":
            if _scene_job_running(project_id):
                raise HTTPException(status_code=409, detail="Pictures for this story are still being made.")
            ingestion = dict(state.ai_ingestion or {})
            document = dict(ingestion.get("compare") or {})
            waiting = 0
            beats = []
            for beat in document.get("beats") or []:
                row = dict(beat)
                online = dict(row.get("online") or {})
                has_brief = bool(online.get("rows") or online.get("subject") or online.get("action") or online.get("words"))
                done = bool(online.get("move_path") and (online.get("media_path") or online.get("look") == "kinetic"))
                if online.get("show") and has_brief and not done:
                    online["note"] = ""
                    waiting += 1
                row["online"] = online
                beats.append(row)
            document["beats"] = beats
            document["making"] = waiting
            ingestion["compare"] = document
            ingestion["errors"] = []
            if ingestion.get("status") in {"needs_configuration", "needs_review", "needs_attention"}:
                ingestion["status"] = "completed"
            state.ai_ingestion = ingestion
            from app.services.shortform_pipeline import stamp_story_run

            stamp_story_run(state, status="running" if waiting else "")
        elif action == "delete":
            await run_in_threadpool(drop_story, state, str(req.version_id or "").strip())
        elif action == "open":
            await run_in_threadpool(focus_story, state, str(req.version_id or "").strip(), False)
        elif action == "apply" and req.version_id and not req.beats:
            await run_in_threadpool(focus_story, state, str(req.version_id or "").strip(), True)
        else:
            await run_in_threadpool(
                store_story,
                state,
                req.story,
                req.why,
                req.beats or [],
                action not in {"save", "open"},
                req.name,
            )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    project_manager.save_project(state)
    project = project_manager.get_project(project_id)
    making = ((getattr(project, "ai_ingestion", None) or {}).get("compare") or {}).get("making") if project else 0
    if action in {"retry", "rerun_cuts", "retry_failed"} and making:
        _make_scenes_later(project_id)
    from app.services.shortform_pipeline import fill_story_run

    return fill_story_run(project) if project else project


import threading as _threading

_scene_lock = _threading.Lock()
_scene_jobs: dict[str, _threading.Event] = {}


def _scene_job_running(project_id: str) -> bool:
    with _scene_lock:
        return project_id in _scene_jobs


def _cancel_scene_job(project_id: str) -> bool:
    with _scene_lock:
        event = _scene_jobs.get(project_id)
        if event is not None:
            event.set()
            return True
    return False


def _recover_stale_making(state) -> bool:
    """Clear stale compare.making left behind after a backend restart when no worker is live."""
    project_id = str(getattr(state, "id", "") or "")
    if not project_id:
        return False
    ingestion = getattr(state, "ai_ingestion", None)
    if not isinstance(ingestion, dict):
        return False
    compare = ingestion.get("compare")
    if not isinstance(compare, dict) or not int(compare.get("making") or 0):
        return False
    if _scene_job_running(project_id):
        return False
    from app.services.auto_jobs import active

    if active(project_id):
        return False
    updated_ingestion = dict(ingestion)
    updated_compare = dict(compare)
    updated_compare["making"] = 0
    updated_ingestion["compare"] = updated_compare
    errors = list(updated_ingestion.get("errors") or [])
    interrupted_msg = "The backend restarted before every scene finished. Click Retry failed scenes to finish the remaining scenes."
    if interrupted_msg not in errors:
        errors.append(interrupted_msg)
    updated_ingestion["errors"] = errors
    state.ai_ingestion = updated_ingestion
    from app.services.shortform_pipeline import stamp_story_run

    stamp_story_run(state, status="needs_attention")
    try:
        project_manager.save_project(state)
    except Exception:
        pass
    return True


def _save_scene_progress(current, place: bool = False):
    """Save finished scenes. A newer browser save must not drop them."""
    from app.services.project_manager import ProjectConflict

    try:
        project_manager.save_project(current)
        return current
    except ProjectConflict:
        latest = project_manager.get_project(current.id)
        if latest is None:
            raise
        worker = dict(getattr(current, "ai_ingestion", None) or {})
        kept = dict(latest.ai_ingestion or {})
        if worker.get("compare"):
            kept["compare"] = worker["compare"]
        worker_story = worker.get("storyline") if isinstance(worker.get("storyline"), dict) else {}
        latest_story = kept.get("storyline") if isinstance(kept.get("storyline"), dict) else {}
        if len(worker_story.get("versions") or []) >= len(latest_story.get("versions") or []):
            kept["storyline"] = worker_story
        current.captions = latest.captions
        current.graphics = latest.graphics
        current.settings = latest.settings
        current.name = latest.name
        current.ai_ingestion = kept
        current.updated_at = latest.updated_at
        if place:
            from app.services.compare_tracks import place_made_scenes
            place_made_scenes(current)
        project_manager.save_project(current)
        return current


def _make_scenes_later(project_id: str) -> None:
    """Make each still and animation after the story is already saved."""
    with _scene_lock:
        if project_id in _scene_jobs:
            return
        cancel_event = _threading.Event()
        _scene_jobs[project_id] = cancel_event

    def _run():
        from app.services.compare_tracks import place_made_scenes, produce_scenes

        current = project_manager.get_project(project_id)
        if current is None:
            with _scene_lock:
                _scene_jobs.pop(project_id, None)
            return

        def _keep():
            nonlocal current
            from app.services.compare_tracks import place_made_scenes
            place_made_scenes(current)
            current = _save_scene_progress(current, place=True)

        try:
            produce_scenes(current, after=_keep, should_cancel=cancel_event.is_set)
            place_made_scenes(current)
        finally:
            try:
                from app.services.compare_tracks import place_made_scenes

                place_made_scenes(current)
                latest = dict(getattr(current, "ai_ingestion", None) or {})
                compare = dict(latest.get("compare") or {})
                compare["making"] = 0
                latest["compare"] = compare
                current.ai_ingestion = latest
                from app.services.shortform_pipeline import stamp_story_run

                stamp_story_run(current)
                current = _save_scene_progress(current, place=True)
            except Exception as exc:
                print(f"Scene pictures for {project_id} could not be saved: {exc}")
            with _scene_lock:
                if _scene_jobs.get(project_id) is cancel_event:
                    _scene_jobs.pop(project_id, None)

    _threading.Thread(target=_run, name=f"scenes-{project_id}", daemon=True).start()


class CompareRequest(BaseModel):
    action: str = "build"
    index: int = 0
    section: str = ""
    track: str = ""
    subject: str = ""
    picture_action: str = ""
    motion: str = ""
    words: str = ""
    rows: Optional[list] = None
    at_word: int = 0
    prompt: str = ""
    animation_prompt: str = ""
    overlay_layout: str = ""


@router.post("/{project_id}/compare")
async def compare_tracks(project_id: str, req: CompareRequest):
    """Build both readings, mark a row, place the chosen pictures, or teach the next video."""
    from starlette.concurrency import run_in_threadpool
    from app.services.auto_jobs import active
    from app.services.compare_tracks import accept_rejected_picture, apply_choices, build_compare, choose, discard_rejected_picture, divide_scene, drop_media, make_move, make_picture, merge_scenes, save_prompts, save_scene, save_scene_layout, teach

    if active(project_id):
        raise HTTPException(status_code=409, detail="Automatic editing is running. Wait for it to finish, then compare again.")
    state = project_manager.get_project(project_id)
    if not state:
        raise HTTPException(status_code=404, detail="Project not found")
    action = str(req.action or "build").strip().lower()
    try:
        if action == "build":
            await run_in_threadpool(build_compare, state)
        elif action == "choose":
            await run_in_threadpool(choose, state, req.index, req.section, req.track)
        elif action == "scene":
            await run_in_threadpool(
                save_scene,
                state,
                req.index,
                {
                    "subject": req.subject,
                    "action": req.picture_action,
                    "motion": req.motion,
                    "words": req.words,
                    **({"rows": req.rows} if req.rows is not None else {}),
                },
            )
        elif action == "picture":
            await run_in_threadpool(
                make_picture,
                state,
                req.index,
                {
                    "subject": req.subject,
                    "action": req.picture_action,
                    "motion": req.motion,
                    "words": req.words,
                    **({"rows": req.rows} if req.rows is not None else {}),
                },
            )
            from app.services.compare_tracks import place_made_scenes
            await run_in_threadpool(place_made_scenes, state)
        elif action == "move":
            await run_in_threadpool(make_move, state, req.index)
            from app.services.compare_tracks import place_made_scenes
            await run_in_threadpool(place_made_scenes, state)
        elif action == "delete":
            await run_in_threadpool(drop_media, state, req.index, req.track, req.section)
        elif action == "apply":
            await run_in_threadpool(apply_choices, state)
        elif action == "teach":
            await run_in_threadpool(teach, state)
        elif action == "merge":
            await run_in_threadpool(merge_scenes, state, req.index)
        elif action == "divide":
            await run_in_threadpool(divide_scene, state, req.index, req.at_word)
        elif action == "prompts":
            await run_in_threadpool(save_prompts, state, req.index, req.prompt, req.animation_prompt)
        elif action == "accept_rejected":
            await run_in_threadpool(accept_rejected_picture, state, req.index)
            from app.services.compare_tracks import place_made_scenes
            await run_in_threadpool(place_made_scenes, state)
        elif action == "discard_rejected":
            await run_in_threadpool(discard_rejected_picture, state, req.index)
        elif action == "layout":
            await run_in_threadpool(save_scene_layout, state, req.index, req.overlay_layout)
        else:
            raise HTTPException(status_code=400, detail="Choose build, choose, scene, picture, move, delete, apply, teach, merge, divide, prompts, accept_rejected, discard_rejected, or layout.")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    project_manager.save_project(state)
    project = project_manager.get_project(project_id)
    from app.services.shortform_pipeline import fill_story_run

    if project:
        fill_story_run(project)
    return {"project": project, "compare": (project.ai_ingestion or {}).get("compare") or {}}


@router.get("/{project_id}/nano-banana-queue")
async def get_nano_banana_queue(project_id: str):
    """List unfinished or rejected scenes ready for the Nano Banana (Ultra) + Remotion finish step."""
    from app.services.nano_banana_pipeline import export_nano_banana_queue, pending_nano_banana_scenes

    state = project_manager.get_project(project_id)
    if not state:
        raise HTTPException(status_code=404, detail="Project not found")
    export_nano_banana_queue(state)
    scenes = pending_nano_banana_scenes(state)
    return {"project_id": project_id, "pending_count": len(scenes), "scenes": scenes}


class RemotionRequest(BaseModel):
    action: str = "still"


@router.post("/{project_id}/remotion")
async def render_project_remotion(project_id: str, req: RemotionRequest):
    """Draw the saved composition. This does not replace the burned-in export."""
    import threading
    from starlette.concurrency import run_in_threadpool
    from app.services.remotion_render import render_remotion

    state = project_manager.get_project(project_id)
    if not state:
        raise HTTPException(status_code=404, detail="Project not found")
    action = str(req.action or "still").strip().lower()
    if action not in {"still", "video"}:
        raise HTTPException(status_code=400, detail="Choose still or video.")
    if action == "video":
        def run():
            try:
                render_remotion(state, "video")
            except ValueError:
                pass
            project_manager.save_project(state)

        threading.Thread(target=run, daemon=True).start()
        return {"status": "started", "kind": "video"}
    try:
        ready = await run_in_threadpool(render_remotion, state, "still")
    except ValueError as exc:
        project_manager.save_project(state)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    project_manager.save_project(state)
    return ready


@router.post("/{project_id}/rename")
async def rename_project(project_id: str, req: RenameProjectRequest):
    updated = project_manager.rename_project(project_id, req.new_name)
    if not updated:
        raise HTTPException(status_code=404, detail="Project not found")
    return updated

@router.post("/{project_id}/relink")
async def relink_media(project_id: str, req: RelinkMediaRequest):
    updated = project_manager.relink_media(project_id, req.new_source_path)
    if not updated:
        raise HTTPException(status_code=404, detail="Project not found")
    return updated

class BulkDeleteProjectsRequest(BaseModel):
    project_ids: list[str]

@router.post("/bulk-delete")
async def bulk_delete_projects_endpoint(req: BulkDeleteProjectsRequest):
    res = project_manager.bulk_delete_projects(req.project_ids)
    return res

@router.delete("/{project_id}")
async def delete_project_endpoint(project_id: str):
    success = project_manager.delete_project(project_id)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to delete project")
    return {"success": True, "project_id": project_id}

@router.post('/{project_id}/quality-preview')
def create_quality_preview(project_id: str):
    from app.services.quality_preview import start
    project=project_manager.get_project(project_id)
    if not project:raise HTTPException(404,'Project not found')
    try:return start(project)
    except ValueError as e:raise HTTPException(422,str(e))

@router.get('/{project_id}/quality-preview')
def quality_preview_status(project_id: str):
    from app.services.quality_preview import status
    if not project_manager.get_project(project_id):raise HTTPException(404,'Project not found')
    return status(project_id)

@router.get('/{project_id}/quality-preview/{revision}/video')
def quality_preview_video(project_id: str, revision: str):
    import re
    from fastapi.responses import FileResponse
    from app.core.config import settings
    if not project_manager.get_project(project_id) or not re.fullmatch(r'[a-f0-9]{16}',revision):raise HTTPException(404,'Preview not found')
    path=settings.projects_dir/project_id/'quality'/revision/'preview.mp4'
    if not path.exists():raise HTTPException(404,'Preview not ready')
    return FileResponse(path,media_type='video/mp4',filename='documentary-style-preview.mp4')

@router.get('/{project_id}/media-coverage')
def get_media_coverage(project_id: str):
    from app.services.high_density_media_service import calculate_media_coverage
    if not project_manager.get_project(project_id):
        raise HTTPException(404, 'Project not found')
    return calculate_media_coverage(project_id)

@router.post('/{project_id}/maximize-media-density')
def maximize_project_media_density(project_id: str):
    from app.services.high_density_media_service import maximize_media_density
    if not project_manager.get_project(project_id):
        raise HTTPException(404, 'Project not found')
    try:
        return maximize_media_density(project_id, target_coverage=0.85)
    except Exception as e:
        raise HTTPException(500, str(e))

