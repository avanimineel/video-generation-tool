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


def _agy_nano_banana_still(prompt: str, output_path: Path, references=None, look: str = "") -> tuple:
    """Invoke Google AI Ultra built-in `image-generator` (Nano Banana) headlessly via `/root/.local/bin/agy`.

    Uses a per-run `agy_nano_banana_error` circuit breaker so transient HTTP 503 capacity errors
    do not stall every beat in a batch run.
    """
    if os.getenv("PYTEST_CURRENT_TEST") and os.getenv("AGY_NANO_BANANA_LIVE") != "1":
        return None, ""
    if os.getenv("AGY_NANO_BANANA_ENABLED", "1").strip().lower() in {"0", "false", "off", "no"}:
        return None, ""
    from app.services import look_models
    from app.services.editorial_planner import agy_bin, json_from_model_text

    run = look_models._run_state()
    if run and run.get("agy_nano_banana_error"):
        return None, str(run["agy_nano_banana_error"])
    binary = agy_bin()
    if not binary:
        return None, "Antigravity CLI (agy) is not available for Ultra Nano Banana."

    import re
    import subprocess
    import tempfile

    clean_prompt = look_models.compact_still_prompt(prompt, look, limit=900) if look else " ".join(str(prompt or "").split())[:900]
    refs = [str(Path(str(r))) for r in list(references or [])[:2] if r and Path(str(r)).is_file()]
    ref_clause = f" Match the character, medium, and palette of reference image: {refs[0]}." if refs else ""
    instruction = (
        "Use the built-in image-generator subagent (Nano Banana) to generate ONE single 9:16 vertical still image "
        f"for this brief: {clean_prompt}.{ref_clause} "
        "Return ONLY strict JSON {\"path\": \"/absolute/path/to/generated/image\", \"error\": \"\"}. "
        "If image-generator fails or returns 503/unavailable, return {\"path\": \"\", \"error\": \"<reason>\"}."
    )
    model = os.getenv("AGY_NANO_BANANA_HOST_MODEL", "gemini-helium-low").strip() or "gemini-helium-low"
    timeout_sec = max(30, int(os.getenv("AGY_NANO_BANANA_TIMEOUT", "75") or 75))
    cmd = [
        binary,
        "-p", instruction,
        "--model", model,
        "--mode", "accept-edits",
        "--dangerously-skip-permissions",
        "--disable-slash-commands",
        "--output-format", "json",
        "--print-timeout", f"{timeout_sec}s",
    ]
    env = dict(os.environ)
    if not env.get("HOME"):
        env["HOME"] = "/root"
    env.pop("GEMINI_API_KEY", None)

    try:
        with tempfile.TemporaryDirectory(prefix="agy-nb-") as cwd:
            completed = subprocess.run(
                cmd,
                cwd=cwd,
                env=env,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=timeout_sec + 15,
            )
    except subprocess.TimeoutExpired:
        msg = "Ultra Nano Banana (agy) timed out."
        if run is not None:
            run["agy_nano_banana_error"] = msg
        return None, msg
    except Exception as exc:
        return None, f"Ultra Nano Banana (agy) failed: {exc}"

    raw_out = (completed.stdout or "").strip()
    raw_err = (completed.stderr or "").strip()
    text_reply = raw_out
    try:
        envelope = json_from_model_text(raw_out)
        if isinstance(envelope, dict) and "response" in envelope:
            text_reply = str(envelope.get("response") or "")
    except Exception:
        pass

    candidate_path = ""
    err_detail = ""
    try:
        parsed = json_from_model_text(text_reply)
        if isinstance(parsed, dict):
            candidate_path = str(parsed.get("path") or "").strip()
            err_detail = str(parsed.get("error") or "").strip()
    except Exception:
        pass
    if not candidate_path:
        match = re.search(r"(/[^\s\"'<>]+\.(?:png|jpg|jpeg|webp))", text_reply, re.I)
        if match:
            candidate_path = match.group(1)

    if candidate_path and Path(candidate_path).is_file() and Path(candidate_path).stat().st_size > 1000:
        made = look_models._write_still(Path(output_path), Path(candidate_path).read_bytes())
        made["model"] = "gemini-nano-banana-3"
        return made, ""

    combined = f"{err_detail} {text_reply} {raw_err}".lower()
    if any(tok in combined for tok in ("503", "no capacity", "unavailable", "quota", "429", "rate limit", "authentication required")):
        msg = "Ultra Nano Banana (gemini-nano-banana-3) is temporarily at capacity (503/limit)."
        if run is not None:
            run["agy_nano_banana_error"] = msg
        return None, msg
    return None, (err_detail or "Ultra Nano Banana did not return an image.")[:240]


def nano_banana_still(prompt: str, output_path: Path, references=None, look: str = "") -> tuple:
    """Try Google Nano Banana / Gemini image API, then headless Ultra Nano Banana (`agy`), as fallback."""
    if _under_test() and os.getenv("AGY_NANO_BANANA_LIVE") != "1":
        return None, ""
    from app.services import look_models

    run = look_models._run_state()
    api_note = ""
    if run and run.get("gemini_image_error"):
        api_note = str(run["gemini_image_error"])
    else:
        keys = look_models._google_keys()
        if not keys:
            api_note = "No Google Gemini key is saved for Nano Banana."
        else:
            try:
                from google import genai
                from google.genai import types
            except Exception:
                genai = None
                types = None
                api_note = "Google GenAI SDK is not available."
            if genai and types:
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
                    api_note = "Nano Banana / Gemini image quota is over its limit on the saved key(s)."
                    if run is not None:
                        run["gemini_image_error"] = api_note
                elif invalid:
                    api_note = "The saved Gemini key was rejected by Nano Banana."
                else:
                    api_note = "Nano Banana API did not return a picture."

    # Automatic headless Ultra Nano Banana fallback via `agy` CLI (`image-generator`)
    agy_made, agy_note = _agy_nano_banana_still(prompt, output_path, references=references, look=look)
    if agy_made:
        return agy_made, ""
    combined_note = " ".join(part for part in (api_note, agy_note) if part).strip()
    return None, combined_note or "Nano Banana did not return a picture."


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
        is_fallback_card = str(online.get("still_model") or "") == "fallback_card"
        has_still = (bool(media_path and Path(media_path).is_file()) and not is_fallback_card) or look == "kinetic"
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
