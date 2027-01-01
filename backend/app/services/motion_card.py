"""One motion card for every look. The saved Cursor key writes it. Remotion draws it.

The card is the move. It is not an mp4 and it is not a new sentence.
"""
from __future__ import annotations

import json
import os
import re
from typing import Any

MOTION_MODEL = "claude-sonnet-5-5"
ENTERS = ("rise", "settle", "cut")
DURINGS = ("push", "drift", "hold")
REVEALS = ("none", "wipe", "fade", "pop", "panel", "sticker_slap")
EASE = "ease_out"

LOOK_MOTION_PRESETS: dict[str, dict[str, Any]] = {
    "paper_cut": {"cadenceFps": 12, "reveal": "pop", "frameStyle": "paper_card", "bg": "#F5F0E6", "tiltDeg": 1.2},
    "flat_vector": {"cadenceFps": 30, "reveal": "pop", "frameStyle": "clean", "bg": "#F4F1EA", "tiltDeg": 0.0},
    "whiteboard": {"cadenceFps": 30, "reveal": "wipe", "frameStyle": "clean", "bg": "#FFFFFF", "tiltDeg": 0.0},
    "stock": {"cadenceFps": 30, "reveal": "fade", "frameStyle": "clean", "bg": "#111111", "tiltDeg": 0.0},
    "clay": {"cadenceFps": 24, "reveal": "pop", "frameStyle": "soft_shadow", "bg": "#E8D7C3", "tiltDeg": 0.8},
    "anime": {"cadenceFps": 24, "reveal": "panel", "frameStyle": "clean", "bg": "#F4EFE6", "tiltDeg": 0.0},
    "comic": {"cadenceFps": 24, "reveal": "panel", "frameStyle": "comic_ink", "bg": "#F4F0E6", "tiltDeg": -1.2},
    "collage": {"cadenceFps": 12, "reveal": "pop", "frameStyle": "paper_card", "bg": "#EFE6D6", "tiltDeg": 1.5},
    "infographic": {"cadenceFps": 30, "reveal": "pop", "frameStyle": "clean", "bg": "#F4F7FB", "tiltDeg": 0.0},
    "cinematic": {"cadenceFps": 24, "reveal": "fade", "frameStyle": "vignette", "bg": "#1C2430", "tiltDeg": 0.0},
    "watercolor": {"cadenceFps": 30, "reveal": "fade", "frameStyle": "soft_wash", "bg": "#F6F1E7", "tiltDeg": 0.5},
    "y2k_scrapbook": {"cadenceFps": 10, "reveal": "sticker_slap", "frameStyle": "y2k_zine", "bg": "#F3EFE6", "tiltDeg": 2.2},
    "kinetic": {"cadenceFps": 30, "reveal": "none", "frameStyle": "clean", "bg": "#111111", "tiltDeg": 0.0},
}


def look_motion_preset(look: str = "") -> dict[str, Any]:
    from app.services.knowledge_sync import load_look_overrides

    key = str(look or "").strip().lower()
    if key in {"paper_purple", "paper_craft", "paper"}:
        key = "paper_cut"
    elif key in {"flat_cartoon"}:
        key = "flat_vector"
    elif key in {"stock_scene"}:
        key = "stock"
    elif key in {"y2k_scrapbook_scene", "y2k"}:
        key = "y2k_scrapbook"
    elif key in {"kinetic_typography", "kinetic_captions"}:
        key = "kinetic"
    elif key.endswith("_scene"):
        key = key[:-6]
    preset = dict(LOOK_MOTION_PRESETS.get(key) or LOOK_MOTION_PRESETS["flat_vector"])
    overrides = load_look_overrides(key)
    if overrides.get("cadenceFps") in {8, 10, 12, 24, 30}:
        preset["cadenceFps"] = int(overrides["cadenceFps"])
    if overrides.get("reveal") in REVEALS:
        preset["reveal"] = str(overrides["reveal"])
    if overrides.get("frameStyle"):
        preset["frameStyle"] = str(overrides["frameStyle"])
    if overrides.get("bg") and re.match(r"^#[0-9A-Fa-f]{6}$", str(overrides["bg"])):
        preset["bg"] = str(overrides["bg"])
    return preset


def _clamp(value: Any, low: float, high: float, default: float) -> float:
    try:
        num = float(value)
    except (TypeError, ValueError):
        return default
    return max(low, min(high, num))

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
    preset = look_motion_preset(look)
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
        "look": str(look or "flat_vector").strip() or "flat_vector",
        "cadenceFps": preset["cadenceFps"],
        "reveal": preset["reveal"],
        "frameStyle": preset["frameStyle"],
        "bg": preset["bg"],
        "focusX": 0.5,
        "focusY": 0.5,
        "panX": 0,
        "panY": -16,
        "tiltDeg": preset["tiltDeg"],
        "cueAtPct": 0.35,
    }
    name = (look or "").strip().lower()
    if name in {"kinetic_typography", "kinetic"}:
        card["enter"] = "settle"
        card["during"] = "hold"
        card["inFrames"] = min(8, max(4, frames // 4))
        card["scale"] = [1, 1.08]
        card["drift"] = 0
        card["panY"] = 0
    elif name in {"source_reframe", "punch_in"}:
        card["inFrames"] = min(12, max(4, frames - 4))
        card["scale"] = [1, 1.12]
        card["drift"] = 0
        card["panY"] = 0
    if card["inFrames"] + card["outFrames"] >= frames:
        card["inFrames"], card["outFrames"] = 4, 4
    return card


def hold_motion(duration_frames: int) -> dict[str, Any]:
    card = default_motion(duration_frames, model="default")
    card["enter"] = "settle"
    card["during"] = "hold"
    card["scale"] = [1, 1]
    card["drift"] = 0
    card["panX"] = 0
    card["panY"] = 0
    return card


def clean_motion(raw: Any, duration_frames: int, model: str, look: str = "") -> dict[str, Any] | None:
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
    preset = look_motion_preset(look or str(raw.get("look") or ""))
    reveal = str(raw.get("reveal") or preset["reveal"]).strip().lower()
    if reveal not in REVEALS:
        reveal = preset["reveal"]
    cadence = int(_clamp(raw.get("cadenceFps"), 8, 30, preset["cadenceFps"]))
    if cadence not in {8, 10, 12, 24, 30}:
        cadence = preset["cadenceFps"]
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
        "look": str(look or raw.get("look") or "flat_vector").strip() or "flat_vector",
        "cadenceFps": cadence,
        "reveal": reveal,
        "frameStyle": preset["frameStyle"],
        "bg": preset["bg"],
        "focusX": round(_clamp(raw.get("focusX"), 0.2, 0.8, 0.5), 2),
        "focusY": round(_clamp(raw.get("focusY"), 0.2, 0.8, 0.5), 2),
        "panX": int(round(_clamp(raw.get("panX"), -60, 60, 0))),
        "panY": int(round(_clamp(raw.get("panY"), -50, 50, drift))),
        "tiltDeg": round(_clamp(raw.get("tiltDeg"), -3.0, 3.0, preset["tiltDeg"]), 2),
        "cueAtPct": round(_clamp(raw.get("cueAtPct"), 0.15, 0.85, 0.35), 2),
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


def _prompt(spoken: str, action: str, subject: str, look: str, duration_frames: int, story: str = "") -> str:
    from app.services.knowledge_sync import load_director_notes

    preset = look_motion_preset(look)
    director_notes = load_director_notes(look)
    return (
        "Write one Remotion motion card for a 9:16 vertical short-form scene. Reply with JSON only.\n"
        f"Look: {look or 'flat_vector'} (cadenceFps={preset['cadenceFps']}, default reveal={preset['reveal']})\n"
        + (f"Live Director Notes (from Notion / Studio Skills): {director_notes}\n" if director_notes else "")
        + f"Cloud story & On this line: {story or 'The spoken line is the story.'}\n"
        f"Spoken: {spoken or subject or 'the line'}\n"
        f"Subject: {subject or 'the graphic'}\n"
        f"Action: {action or 'the line lands'}\n"
        f"Frames: {max(int(duration_frames or 30), 8)}\n"
        "JSON fields:\n"
        "enter: rise, settle, or cut\n"
        "during: push, drift, or hold\n"
        "exit: settle\n"
        "inFrames: integer from 4 to 12\n"
        "outFrames: integer from 4 to 8\n"
        "scale: [start, end] each 0.95 to 1.12 (end >= start)\n"
        "drift: integer from -40 to 12\n"
        "focusX: 0.25 to 0.75 (horizontal focus point of the main action)\n"
        "focusY: 0.25 to 0.75 (vertical focus point, e.g. 0.58 for hands/prop, 0.38 for face)\n"
        "panX: integer -48 to 48 (horizontal camera glide in px; 0 if centered)\n"
        "panY: integer -40 to 40 (vertical camera glide in px)\n"
        "tiltDeg: -2.0 to 2.0 (gentle rotation degrees; 0 for flat_vector/whiteboard)\n"
        "reveal: none, wipe, fade, pop, panel, or sticker_slap\n"
        "cueAtPct: 0.2 to 0.8 (moment in the line where emphasis peaks)\n"
        "ease: ease_out\n"
        "Examples: walking across is rise + drift with panX 36; holding an object in hands is rise + push focused on focusY 0.58; whiteboard drawing uses reveal wipe; y2k_scrapbook uses reveal sticker_slap with tiltDeg 2.0.\n"
        "Keep the spoken words. Do not add a sentence."
    )


_MOTION_SCHEMA = {
    "type": "object",
    "properties": {
        "enter": {"type": "string"},
        "during": {"type": "string"},
        "exit": {"type": "string"},
        "inFrames": {"type": "integer"},
        "outFrames": {"type": "integer"},
        "scale": {"type": "array", "items": {"type": "number"}},
        "drift": {"type": "integer"},
        "focusX": {"type": "number"},
        "focusY": {"type": "number"},
        "panX": {"type": "integer"},
        "panY": {"type": "integer"},
        "tiltDeg": {"type": "number"},
        "reveal": {"type": "string"},
        "cueAtPct": {"type": "number"},
        "ease": {"type": "string"},
    },
    "required": ["enter", "during", "inFrames", "outFrames", "scale", "drift"],
}


def _ultra_motion(prompt: str, duration_frames: int, look: str = "") -> dict[str, Any] | None:
    """Use Ultra Claude Sonnet 5.5 (via agy) with automatic Gemini fallback to write a look-aware Remotion motion card."""
    try:
        from app.services.editorial_planner import agy_bin, agy_json, agy_stage_model

        if not agy_bin():
            return None
        model = agy_stage_model("motion")
        parsed = agy_json(prompt, schema=_MOTION_SCHEMA, timeout=45, model=model)
    except Exception:
        return None
    if isinstance(parsed, str):
        parsed = _json_object(parsed)
    return clean_motion(parsed, duration_frames, model, look=look)


def _gemini_motion(prompt: str, duration_frames: int, look: str = "") -> dict[str, Any] | None:
    """Use Gemini 2.5 Flash to write a look-aware Remotion motion card quickly."""
    try:
        from app.services.editorial_planner import gemini_json

        parsed = gemini_json(prompt)
    except Exception:
        return None
    if isinstance(parsed, str):
        parsed = _json_object(parsed)
    return clean_motion(parsed, duration_frames, "gemini-2.5-flash", look=look)


def _cursor_models() -> list[str]:
    studio = (os.getenv("CURSOR_MODEL") or "composer-2.5").strip() or "composer-2.5"
    models = [MOTION_MODEL]
    if studio not in models:
        models.append(studio)
    return models


def _cursor(prompt: str, duration_frames: int, model: str, look: str = "") -> dict[str, Any] | None:
    """Ask one Cursor model with the studio Cursor key."""
    try:
        from app.services.editorial_planner import cursor_json

        parsed = cursor_json(prompt, timeout=60, model=model)
    except Exception:
        return None
    if isinstance(parsed, str):
        parsed = _json_object(parsed)
    return clean_motion(parsed, duration_frames, model, look=look)


def write_motion(
    spoken: str = "",
    action: str = "",
    subject: str = "",
    look: str = "",
    duration_frames: int = 30,
    story: str = "",
) -> dict[str, Any]:
    """Write a look-aware Remotion motion card. Uses Ultra Claude Sonnet 5.5 -> Gemini -> look defaults."""
    frames = max(int(duration_frames or 30), 8)
    if _under_test():
        return default_motion(frames, look=look)
    prompt = _prompt(spoken, action, subject, look, frames, story)
    prefer_live = (not os.getenv("PYTEST_CURRENT_TEST")) or os.getenv("MOTION_CARD_LIVE") == "1"
    if prefer_live:
        card = _ultra_motion(prompt, frames, look=look)
        if card:
            return card
        card = _gemini_motion(prompt, frames, look=look)
        if card:
            return card
        return default_motion(frames, look=look)
    for model in _cursor_models():
        card = _cursor(prompt, frames, model)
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
