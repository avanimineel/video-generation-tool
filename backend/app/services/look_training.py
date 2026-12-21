"""Train one look from one project video.

The spoken lines stay as said. A brief is kept only when its words are already
in that line. Paper cut does not ask the local model to invent the look. The
image model is shown reference pictures of the look, and the briefs are taken
from the spoken lines. Weights are not written.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone

from app.core.config import settings
from app.services.overlay_styles import LOOKS

_WORD = re.compile(r"[a-z]{4,}")
_SKIP = {"with", "from", "this", "that", "they", "their", "into", "your", "when", "there", "about", "have", "been"}
_LOOKS = {str(item["id"]): item for item in LOOKS}


def model_path(look_id: str):
    return settings.projects_dir / "look_models" / f"{look_id}.json"


def examples_for(look_id: str, limit: int = 4) -> list:
    path = model_path(look_id)
    if not path.is_file():
        return []
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    pairs = saved.get("pairs") if isinstance(saved, dict) else None
    if not isinstance(pairs, dict):
        return []
    rows = []
    for spoken, card in pairs.items():
        if isinstance(card, dict):
            rows.append({"lines": [spoken], "card": card})
    if look_id == "paper_cut":
        moving = [row for row in rows if str((row["card"] or {}).get("action") or "").strip()]
        rows = moving or rows
    if len(rows) <= limit:
        return rows
    if limit <= 1:
        return rows[-limit:]
    step = (len(rows) - 1) / (limit - 1)
    return [rows[round(index * step)] for index in range(limit)]


def _stems(text: str) -> set:
    return {word[:5] for word in _WORD.findall((text or "").lower()) if word not in _SKIP}


def grounded(brief: dict, spoken: str) -> bool:
    if not brief:
        return False
    pieces = [brief.get("subject") or "", brief.get("action") or "", brief.get("setting") or ""]
    pieces.extend(brief.get("entities") or [])
    brief_stems = _stems(" ".join(pieces))
    if not brief_stems:
        return False
    return brief_stems <= _stems(spoken)


def _lines_from_project(project_id: str) -> list:
    from app.services.project_manager import project_manager

    state = project_manager.get_project(project_id)
    if state is None:
        raise LookupError(project_id)
    rows = []
    for caption in state.captions or []:
        text = " ".join(str(getattr(caption, "translated_text", "") or getattr(caption, "text", "") or "").split())
        if len(text.split()) < 3:
            continue
        rows.append(text)
    return rows


def _ask_model(lines: list, look: dict) -> dict:
    from app.services.local_story_models import _generate_qwen, models_enabled, qwen_dir
    from app.services.paper_purple_scenes import parse_scene_reply, scene_prompt, usable_model_cards

    if not models_enabled() or qwen_dir() is None:
        return {}
    beats = [{"id": index, "text": text} for index, text in enumerate(lines[:6])]
    prompt = (
        f"Look: {look['label']}. {look['detail']}\n"
        "Write the visual brief in this look. Use only words from the spoken line.\n\n"
        + scene_prompt(beats, examples_for(str(look["id"]), 4))
    )
    try:
        reply = _generate_qwen(qwen_dir(), prompt, 480)
    except Exception:
        return {}
    return usable_model_cards(parse_scene_reply(reply), [beat["id"] for beat in beats])


def briefs_from_speech(lines: list) -> dict:
    """A paper-cut brief whose subject and action are already in the line."""
    from app.services.shot_direction import _TRAVEL, _words, direct_line

    found = {}
    previous = ""
    for index, text in enumerate(lines or []):
        sentence = " ".join(str(text or "").split())
        decision = direct_line({"text": sentence}, previous)
        if decision["draw"] and decision["subject"]:
            previous = decision["subject"]
        if not decision["draw"] or decision["cut"] == "match":
            continue
        action = ""
        for word in _words(sentence):
            if word in _TRAVEL:
                action = word
                break
        card = {
            "subject": decision["subject"],
            "action": action,
            "setting": "",
            "entities": [decision["subject"]],
        }
        if grounded(card, sentence):
            found[index] = card
    return found


def train_lines(lines: list, look_id: str, analyze=None) -> dict:
    look = _LOOKS.get(look_id)
    if look is None:
        raise ValueError("Choose a look.")
    usable = [" ".join(str(text or "").split()) for text in lines if len(str(text or "").split()) >= 3]
    if len(usable) < 2:
        return _report(look_id, False, "At least two spoken lines are needed so one can be held back.", 0, 0, 0, 0)
    train, holdout = usable[:-1], usable[-1:]
    found = analyze(usable, look) if analyze is not None else _ask_model(usable, look)
    if analyze is None and look_id == "paper_cut":
        for index, card in briefs_from_speech(usable).items():
            current = found.get(index) if isinstance(found, dict) else None
            if not isinstance(current, dict) or not grounded(current, usable[index]):
                found[index] = card
    trained = {text: found[index] for index, text in enumerate(usable) if index in found and grounded(found[index], text)}
    baseline_errors = len(holdout)
    candidate_errors = sum(1 for text in holdout if text not in trained)
    if not trained or candidate_errors > baseline_errors:
        reason = "The local model did not return a brief grounded in the spoken line, so this look was not trained."
        if trained and candidate_errors > baseline_errors:
            reason = "The held-back line was worse, so this look was not trained."
        return _report(look_id, False, reason, len(usable), len(train), baseline_errors, candidate_errors)
    path = model_path(look_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "look": look_id,
        "kind": "exemplar",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "pairs": trained,
    }
    if path.is_file():
        try:
            previous = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            previous = {}
        if isinstance(previous, dict) and previous.get("examples"):
            payload["examples"] = previous["examples"]
    from app.services.look_models import look_brief, look_style, style_reference_paths
    payload["style"] = look_style(look_id)
    payload["brief"] = look_brief(look_id)
    if look_id == "paper_cut":
        payload["references"] = [str(item) for item in style_reference_paths()]
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return _report(
        look_id,
        True,
        f"Held-back line was not worse, so {look['label']} can reuse these briefs.",
        len(usable),
        len(trained),
        baseline_errors,
        candidate_errors,
    )


def spoken_lines(captions) -> list:
    rows = []
    for caption in captions or []:
        if isinstance(caption, dict):
            text = caption.get("translated_text") or caption.get("text") or ""
        else:
            text = getattr(caption, "translated_text", "") or getattr(caption, "text", "") or ""
        text = " ".join(str(text).split())
        if len(text.split()) >= 3:
            rows.append(text)
    return rows


def _read_speech(path: str, domain: str):
    from app.services.transcription_service import transcription_service

    _lang, captions = transcription_service.transcribe_with_whisper(path, task="translate", domain=domain)
    return captions


def train_media(path: str, look_id: str, domain: str = "general", transcribe=None, analyze=None) -> dict:
    """Train a look from an uploaded video. The file is not opened as the editor project."""
    import os

    if not path or not os.path.isfile(path):
        raise ValueError("Upload a video.")
    reader = transcribe or _read_speech
    try:
        captions = reader(path, domain or "general")
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("The speech in this video could not be read.") from exc
    report = train_lines(spoken_lines(captions), look_id, analyze)
    report["source"] = os.path.basename(path)
    return report


def train_project_look(project_id: str, look_id: str, analyze=None) -> dict:
    if not str(project_id or "").strip():
        raise ValueError("Choose a video.")
    lines = _lines_from_project(project_id)
    report = train_lines(lines, look_id, analyze)
    report["project_id"] = project_id
    return report


def _report(look_id, promoted, reason, accepted, trained, baseline_errors, candidate_errors) -> dict:
    return {
        "look": look_id,
        "promoted": promoted,
        "reason": reason,
        "accepted_lines": accepted,
        "trained_briefs": trained,
        "baseline_errors": baseline_errors,
        "candidate_errors": candidate_errors,
    }
