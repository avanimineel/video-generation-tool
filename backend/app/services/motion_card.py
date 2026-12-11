"""One motion card for every look. A text model writes it. Remotion draws it.

The card is the move. It is not an mp4 and it is not a new sentence.
"""
from __future__ import annotations

import json
import os
import re
from typing import Any

BEST_MODEL = "claude-sonnet-5-5"
CURSOR_MODEL = os.getenv("CURSOR_STORY_MODEL", "composer-2.5")
ENTERS = ("rise", "settle", "cut")
DURINGS = ("push", "drift", "hold")
EASE = "ease_out"

_MOVE_TEMPLATES = {
    "look_effect",
    "kinetic_typography",
    "source_reframe",
    "youtube_insert",
    "split_screen_vertical",
}
_MOVE_EFFECTS = {
    "paper_purple",
    "confetti",
    "storm",
    "glitch",
    "light_leak",
    "rain",
    "fog",
    "paper_craft",
    "scrapbook",
}


def _under_test() -> bool:
    if os.getenv("MOTION_CARD_LIVE") == "1":
        return False
    return bool(os.getenv("PYTEST_CURRENT_TEST"))


def default_motion(duration_frames: int, *, look: str = "", model: str = "default") -> dict[str, Any]:
    frames = max(int(duration_frames or 30), 8)
    inn = min(12, max(4, frames // 5))
    out = min(8, max(4, frames // 6))
    if inn + out >= frames:
        inn, out = 4, 4
    card = {
        "enter": "rise",
        "during": "push",
        "exit": "settle",
        "inFrames": inn,
        "outFrames": out,
        "scale": [1, 1.06],
        "drift": -24,
        "ease": EASE,
        "model": model,
    }
    name = (look or "").strip().lower()
    if name in {"kinetic_typography", "kinetic"}:
        card["enter"] = "settle"
        card["during"] = "hold"
        card["inFrames"] = min(8, max(4, frames // 4))
        card["scale"] = [1, 1.08]
        card["drift"] = 0
    elif name in {"source_reframe", "punch_in"}:
        card["inFrames"] = min(12, max(4, frames - 4))
        card["scale"] = [1, 1.12]
        card["drift"] = 0
    if card["inFrames"] + card["outFrames"] >= frames:
        card["inFrames"], card["outFrames"] = 4, 4
    return card


def hold_motion(duration_frames: int) -> dict[str, Any]:
    card = default_motion(duration_frames, model="default")
    card["enter"] = "settle"
    card["during"] = "hold"
    card["scale"] = [1, 1]
    card["drift"] = 0
    return card


def clean_motion(raw: Any, duration_frames: int, model: str) -> dict[str, Any] | None:
    if not isinstance(raw, dict):
        return None
    enter = str(raw.get("enter") or "").strip().lower()
    during = str(raw.get("during") or "").strip().lower()
    if enter not in ENTERS or during not in DURINGS:
        return None
    frames = max(int(duration_frames or 30), 8)
    try:
        inn = int(raw.get("inFrames") or 12)
        out = int(raw.get("outFrames") or 8)
    except (TypeError, ValueError):
        return None
    inn = min(12, max(4, inn))
    out = min(8, max(4, out))
    if inn + out >= frames:
        inn, out = 4, 4
    scale = raw.get("scale")
    start, end = 1.0, 1.06
    if isinstance(scale, (list, tuple)) and len(scale) >= 2:
        try:
            start = float(scale[0])
            end = float(scale[1])
        except (TypeError, ValueError):
            start, end = 1.0, 1.06
    start = min(1.12, max(0.9, start))
    end = min(1.12, max(start, end))
    try:
        drift = int(raw.get("drift") if raw.get("drift") is not None else -24)
    except (TypeError, ValueError):
        drift = -24
    drift = min(12, max(-40, drift))
    return {
        "enter": enter,
        "during": during,
        "exit": "settle",
        "inFrames": inn,
        "outFrames": out,
        "scale": [round(start, 3), round(end, 3)],
        "drift": drift,
        "ease": EASE,
        "model": model,
    }


def _json_object(text: str) -> dict | None:
    match = re.search(r"\{.*\}", text or "", re.S)
    if not match:
        return None
    try:
        parsed = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None


def _prompt(spoken: str, action: str, subject: str, look: str, duration_frames: int) -> str:
    return (
        "Write one motion card for a short. Reply with JSON only.\n"
        f"Look: {look or 'look'}\n"
        f"Spoken: {spoken or subject or 'the line'}\n"
        f"Subject: {subject or 'the graphic'}\n"
        f"Action: {action or 'the line lands'}\n"
        f"Frames: {max(int(duration_frames or 30), 8)}\n"
        "Fields:\n"
        "enter: rise, settle, or cut\n"
        "during: push, drift, or hold\n"
        "exit: settle\n"
        "inFrames: integer from 4 to 12\n"
        "outFrames: integer from 4 to 8\n"
        "scale: [1, a number from 1 to 1.12]\n"
        "drift: an integer from -40 to 12\n"
        "ease: ease_out\n"
        "A walk into a room is rise, then a slow push. Offering the seat is settle, then hold.\n"
        "Keep the spoken words. Do not add a sentence."
    )


def _claude(prompt: str, duration_frames: int) -> dict[str, Any] | None:
    from app.core.config import get_provider_key

    key = get_provider_key("ANTHROPIC_API_KEY")
    if not key:
        return None
    import requests

    try:
        response = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": BEST_MODEL,
                "max_tokens": 1200,
                "messages": [{"role": "user", "content": prompt}],
                "output_config": {"effort": "low"},
            },
            timeout=40,
        )
    except Exception:
        return None
    if response.status_code != 200:
        return None
    blocks = (response.json() or {}).get("content") or []
    text = "\n".join(
        str(block.get("text") or "")
        for block in blocks
        if isinstance(block, dict) and block.get("type", "text") == "text"
    )
    return clean_motion(_json_object(text), duration_frames, BEST_MODEL)


def _gemini(prompt: str, duration_frames: int) -> dict[str, Any] | None:
    from app.core.config import provider_keys

    keys = [key for key in provider_keys("GEMINI_API_KEY") if key]
    if not keys:
        return None
    from app.services.look_models import STORY_MODELS
    import requests

    model = STORY_MODELS[0]
    for key in keys[:4]:
        try:
            response = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                headers={"x-goog-api-key": key},
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
                },
                timeout=30,
            )
        except Exception:
            continue
        if response.status_code != 200:
            if response.status_code in (429, 500, 502, 503, 504):
                continue
            return None
        candidates = (response.json() or {}).get("candidates") or []
        content = candidates[0].get("content") if candidates and isinstance(candidates[0], dict) else {}
        parts = (content or {}).get("parts") or []
        text = "\n".join(str(part.get("text") or "") for part in parts if isinstance(part, dict))
        card = clean_motion(_json_object(text), duration_frames, model)
        if card:
            return card
    return None


def _cursor(prompt: str, duration_frames: int) -> dict[str, Any] | None:
    try:
        from app.services.editorial_planner import cursor_json

        parsed = cursor_json(prompt, timeout=25)
    except Exception:
        return None
    if isinstance(parsed, str):
        parsed = _json_object(parsed)
    return clean_motion(parsed, duration_frames, CURSOR_MODEL)


def write_motion(
    spoken: str = "",
    action: str = "",
    subject: str = "",
    look: str = "",
    duration_frames: int = 30,
) -> dict[str, Any]:
    """Best text model first. An invalid reply becomes the shared ease."""
    frames = max(int(duration_frames or 30), 8)
    if _under_test():
        return default_motion(frames, look=look)
    prompt = _prompt(spoken, action, subject, look, frames)
    for writer in (_claude, _gemini, _cursor):
        card = writer(prompt, frames)
        if card:
            return card
    return default_motion(frames, look=look)


def graphic_moves(graphic) -> bool:
    params = getattr(graphic, "parameters", None) or {}
    effect = str(params.get("effect") or "")
    template = str(getattr(graphic, "template_id", "") or "")
    return template in _MOVE_TEMPLATES or effect in _MOVE_EFFECTS


def stamp_motion(graphic) -> dict[str, Any]:
    """Store one card on a graphic. A saved card stays. A still frame holds."""
    params = getattr(graphic, "parameters", None)
    if not isinstance(params, dict):
        return hold_motion(8)
    saved = params.get("motion")
    if isinstance(saved, dict) and saved.get("enter") in ENTERS and saved.get("during") in DURINGS:
        return saved
    frames = max(8, int(round((float(getattr(graphic, "end", 0) or 0) - float(getattr(graphic, "start", 0) or 0)) * 30)))
    if graphic_moves(graphic):
        card = write_motion(
            spoken=str(params.get("line") or getattr(graphic, "title", "") or ""),
            action=str(params.get("action") or ""),
            subject=str(params.get("subject") or getattr(graphic, "title", "") or ""),
            look=str(params.get("effect") or getattr(graphic, "template_id", "") or "look"),
            duration_frames=frames,
        )
    else:
        card = hold_motion(frames)
    params["motion"] = card
    return card
