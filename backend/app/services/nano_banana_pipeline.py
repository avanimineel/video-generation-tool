"""Nano Banana (Ultra) fallback & completion pipeline for unfinished or rejected story scenes.

Provides two sanctioned paths:
1. Automatic API fallback (`nano_banana_still`) inside `make_picture()` whenever free Flux slows down,
   fails, or fails vision QA (uses Nano Banana / Gemini image models when the saved Gemini key has image quota).
2. Queue export & import (`export_nano_banana_queue` / `apply_nano_banana_results`) so an Antigravity Ultra
   session running the `nano-banana-finish` skill can finish any remaining stills with built-in Nano Banana
   and automatically render all missing Remotion animations with face-safe overlay layouts.
"""
from __future__ import annotations

import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

NANO_BANANA_MODELS = (
    "nano-banana-pro-preview",
    "gemini-3.1-flash-image",
    "gemini-2.5-flash-image",
    "gemini-3-pro-image",
)


def _under_test() -> bool:
    return bool(os.environ.get("PYTEST_CURRENT_TEST")) and os.environ.get("LOOK_MODELS_LIVE") != "1"


def nano_banana_still(prompt: str, output_path: Path, references=None, look: str = "") -> tuple:
    """Try Google Nano Banana / Gemini image models directly as a fallback when free Flux fails or is rejected."""
    if _under_test():
        return None, ""
    from app.services import look_models

    run = look_models._run_state()
    if run and run.get("gemini_image_error"):
        return None, str(run["gemini_image_error"])
    keys = look_models._google_keys()
    if not keys:
        return None, "No Google Gemini key is saved for Nano Banana."
    try:
        from google import genai
        from google.genai import types
    except Exception:
        return None, "Google GenAI SDK is not available."

    clean_prompt = look_models.compact_still_prompt(prompt, look, limit=1200) if look else " ".join(str(prompt or "").split())
    contents = []
    for ref in list(references or [])[:4]:
        file = Path(str(ref))
        if not file.is_file():
            continue
        mime = "image/jpeg" if file.suffix.lower() in {".jpg", ".jpeg"} else "image/png"
        try:
            contents.append(types.Part.from_bytes(data=file.read_bytes(), mime_type=mime))
        except Exception:
            continue
    contents.append(clean_prompt)

    limited = False
    invalid = False
    for api_key in keys:
        client = genai.Client(api_key=api_key)
        for model in NANO_BANANA_MODELS:
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        response_modalities=["image"],
                        image_config=types.ImageConfig(aspect_ratio="9:16"),
                    ),
                )
            except Exception as exc:
                if look_models._limit(exc):
                    limited = True
                    continue
                if look_models._invalid_key(exc):
                    invalid = True
                    break
                continue
            for part in getattr(response, "parts", None) or []:
                inline = getattr(part, "inline_data", None)
                if not inline or not inline.data:
                    continue
                made = look_models._write_still(Path(output_path), inline.data)
                made["model"] = model
                return made, ""
    if limited:
        msg = "Nano Banana / Gemini image quota is over its limit on the saved key(s)."
        if run is not None:
            run["gemini_image_error"] = msg
        return None, msg
    if invalid:
        return None, "The saved Gemini key was rejected by Nano Banana."
    return None, "Nano Banana did not return a picture."


def _story_reference_image(document: dict, look: str) -> str:
    """Pick the best existing on-style scene still or cast anchor to lock visual consistency."""
    for beat in document.get("beats") or []:
        online = beat.get("online") or {}
        path = str(online.get("media_path") or "")
        if path and Path(path).is_file():
            return path
    safe_look = "".join(ch if ch.isalnum() or ch in {"_", "-"} else "_" for ch in str(look or "")).strip("_")
    for item in document.get("cast_bible") or []:
        if not isinstance(item, dict):
            continue
        path = str(item.get("anchorImagePath") or "")
        anchor_look = str(item.get("anchorLook") or "")
        if path and Path(path).is_file() and (not safe_look or not anchor_look or anchor_look == safe_look):
            return path
    return ""


def pending_nano_banana_scenes(state) -> list[dict]:
    """Return every shown scene on the active story missing a still, missing a Remotion move, or stuck on a rejection."""
    from app.core.config import settings
    from app.services.compare_tracks import _asset_stem, _document, _picture_context, selected_look
    from app.services.look_models import compact_still_prompt, look_prompt, style_dna

    document = _document(state)
    beats = document.get("beats") or []
    if not beats:
        return []
    look = selected_look(state) or str(document.get("look") or "flat_vector")
    project_id = str(getattr(state, "id", "") or "preview")
    assets = settings.projects_dir / project_id / "assets"
    ref_image = _story_reference_image(document, look)
    visual_lock = document.get("visual_lock") if isinstance(document.get("visual_lock"), dict) else {}

    pending = []
    for beat in beats:
        online = beat.get("online") if isinstance(beat.get("online"), dict) else {}
        if not online.get("show"):
            continue
        has_brief = bool(online.get("rows") or online.get("subject") or online.get("action") or online.get("words"))
        if not has_brief:
            continue
        media_path = str(online.get("media_path") or "")
        move_path = str(online.get("move_path") or "")
        has_still = bool(media_path and Path(media_path).is_file()) or look == "kinetic"
        has_move = bool(move_path and Path(move_path).is_file())
        if has_still and has_move:
            continue
        idx = int(beat.get("index") or 0)
        prompt = " ".join(str(online.get("prompt") or "").split())
        if not prompt and look != "kinetic":
            ctx = _picture_context(document, beat, dict(online))
            ctx["look"] = look
            prompt = compact_still_prompt(
                look_prompt(online.get("subject") or online.get("words") or "", online.get("action") or "", ctx),
                look,
                limit=680,
            )
        elif prompt and look != "kinetic":
            prompt = compact_still_prompt(prompt, look, limit=680)
        stem = _asset_stem(state, idx)
        pending.append({
            "index": idx,
            "start": float(beat.get("start") or 0),
            "end": float(beat.get("end") or 0),
            "text": str(beat.get("text") or ""),
            "look": look,
            "style_dna": str(visual_lock.get("style_dna") or style_dna(look)),
            "subject": str(online.get("subject") or ""),
            "action": str(online.get("action") or ""),
            "motion": str(online.get("motion") or ""),
            "prompt": prompt,
            "needs_still": not has_still,
            "needs_move": not has_move,
            "reference_image": ref_image,
            "output_path": str(assets / f"{stem}.jpg"),
            "rejected_reason": str(online.get("rejected_reason") or ""),
            "note": str(online.get("note") or ""),
        })
    return pending


def queue_path(project_id: str) -> Path:
    from app.core.config import settings

    return settings.projects_dir / str(project_id) / "nano_banana_queue.json"


def export_nano_banana_queue(state) -> Path | None:
    """Write nano_banana_queue.json when scenes need Nano Banana stills or Remotion moves; remove when all done."""
    project_id = str(getattr(state, "id", "") or "")
    if not project_id:
        return None
    target = queue_path(project_id)
    pending = pending_nano_banana_scenes(state)
    if not pending:
        target.unlink(missing_ok=True)
        return None
    target.parent.mkdir(parents=True, exist_ok=True)
    document = (getattr(state, "ai_ingestion", None) or {}).get("compare") or {}
    payload = {
        "project_id": project_id,
        "look": pending[0]["look"],
        "visual_lock": document.get("visual_lock") if isinstance(document, dict) else {},
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "pending_count": len(pending),
        "scenes": pending,
    }
    target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return target


def apply_nano_banana_results(state, still_paths: dict[int, str] | None = None, *, render_moves: bool = True) -> dict:
    """Attach Nano Banana stills to pending scenes, render missing Remotion animations, and apply face-safe layouts."""
    from app.core.config import settings
    from app.services.compare_tracks import (
        _asset_stem,
        _clear_rejected_candidate,
        _document,
        _remember,
        make_move,
        place_made_scenes,
        selected_look,
    )
    from app.services.shortform_pipeline import stamp_story_run

    project_id = str(getattr(state, "id", "") or "preview")
    assets = settings.projects_dir / project_id / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    document = _document(state)
    look = selected_look(state) or str(document.get("look") or "flat_vector")
    attached = []
    still_map = {int(k): str(v) for k, v in (still_paths or {}).items() if v}

    for beat in document.get("beats") or []:
        idx = int(beat.get("index") or 0)
        if idx not in still_map:
            continue
        src = Path(still_map[idx])
        if not src.is_file():
            continue
        stem = _asset_stem(state, idx)
        dst = assets / f"{stem}{src.suffix.lower() or '.jpg'}"
        if src.resolve() != dst.resolve():
            shutil.copyfile(src, dst)
        online = dict(beat.get("online") or {})
        _clear_rejected_candidate(state, online, settings)
        online["show"] = True
        online["look"] = look
        online["media_path"] = str(dst)
        online["media_url"] = f"/api/media/{project_id}/asset/{dst.name}"
        online["still_model"] = "nano-banana-ultra"
        online["move_path"] = ""
        online["move_url"] = ""
        online["move_model"] = ""
        online["still_error"] = ""
        online["move_error"] = ""
        online["note"] = ""
        beat["online"] = online
        attached.append(idx)

    _remember(state, document)

    animated = []
    if render_moves:
        for beat in list(_document(state).get("beats") or []):
            idx = int(beat.get("index") or 0)
            online = beat.get("online") or {}
            if not online.get("show"):
                continue
            has_still = bool(online.get("media_path") and Path(str(online.get("media_path"))).is_file()) or look == "kinetic"
            has_move = bool(online.get("move_path") and Path(str(online.get("move_path"))).is_file())
            if has_still and (not has_move or idx in attached):
                make_move(state, idx)
                animated.append(idx)

    latest = _document(state)
    latest["making"] = 0
    _remember(state, latest)
    placed = place_made_scenes(state)
    stamp_story_run(state)
    export_nano_banana_queue(state)
    remaining = pending_nano_banana_scenes(state)
    return {
        "attached": attached,
        "animated": animated,
        "placed": placed,
        "remaining": len(remaining),
    }
