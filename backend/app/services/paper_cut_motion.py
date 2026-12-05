"""Paper-cut motion built from the spoken words at runtime.

The outline, the ink, and the path come from those words. There is no stored
person, prop, or paper photograph. A piece eases in, holds, and travels only
when the line says something moves.
"""
from __future__ import annotations

import math
import re

_WORD = re.compile(r"[A-Za-z0-9']+")
_SKIP = {"the", "and", "for", "your", "with", "from", "this", "that", "into"}
PAPER_CUT_LINE = "Paper cut builds this from the spoken line."


def spoken_pieces(text: str) -> list:
    found = []
    for word in _WORD.findall(text or ""):
        clean = word.replace("'", "")
        if len(clean) < 2 or clean.lower() in _SKIP:
            continue
        if clean.lower() not in [item.lower() for item in found]:
            found.append(clean)
        if len(found) == 3:
            break
    return found


def outline(word: str) -> list:
    """A closed paper edge. The corners come from the letters in this word."""
    codes = [ord(character) for character in (word or "cut").lower()] or [99]
    count = 6 + (sum(codes) % 5)
    points = []
    for index in range(count):
        code = codes[index % len(codes)]
        angle = (index / count) * math.tau + (code % 19) / 19.0
        radius = 0.34 + ((code * (index + 3)) % 29) / 29.0 * 0.22
        points.append([
            round(0.5 + math.cos(angle) * radius, 4),
            round(0.5 + math.sin(angle) * radius, 4),
        ])
    return points


def ink(word: str) -> list:
    """A paper colour mixed from the letters. It stays muted."""
    codes = [ord(character) for character in (word or "cut").lower()] or [99]
    mix = sum(codes)
    return [
        120 + (mix % 55),
        96 + ((mix // 3) % 48),
        84 + ((mix // 11) % 40),
    ]


def cut_layers(text: str, arc: bool = False, anticipation: bool = False) -> list:
    layers = []
    for index, word in enumerate(spoken_pieces(text)):
        from app.services.tactile_explainer import PAPER_INKS, rgb
        layers.append({
            "word": word,
            "points": outline(word),
            "ink": list(rgb(PAPER_INKS[index % len(PAPER_INKS)])),
            "delay": round(index * 0.12, 3),
            "windup": bool(anticipation and index == 0),
            "travel": bool(arc and index == 0),
            "slot": index,
        })
    return layers


def cut_pose(elapsed: float, delay: float = 0, windup: bool = False, travel: bool = False) -> dict:
    """Where one piece sits. The clock steps at 12 frames a second, then eases in."""
    from app.services.overlay_styles import PAPER_STEP_FPS, PUNCH_FRAMES, ease_out, motion_seconds

    step = math.floor(max(0.0, float(elapsed)) * PAPER_STEP_FPS) / PAPER_STEP_FPS
    wind = 0.1 if windup else 0.0
    begin = float(delay) + wind
    if step < begin:
        scale = 0.86 if windup and step < wind else 0.0
        return {"scale": scale, "x": -0.46, "y": 0.0, "shadow": 0.0}
    raw = min(1.0, (step - begin) / motion_seconds(PUNCH_FRAMES))
    eased = ease_out(raw)
    across = -0.46 * (1 - eased)
    lift = 0.0
    if travel and eased > 0.85:
        along = (eased - 0.85) / 0.15
        across += 0.2 * along
        lift = -0.08 * along * (1 - along)
    return {
        "scale": round(0.12 + 0.88 * eased, 4),
        "x": round(across, 4),
        "y": round(lift, 4),
        "shadow": round(0.035 * eased, 4),
    }


def moments_from_decisions(decisions) -> list:
    """The spoken anchors the planner marked, ready for a paper cut."""
    moments = []
    for decision in decisions or []:
        if str(getattr(decision, "rationale", "") or "") != PAPER_CUT_LINE:
            continue
        text = str(getattr(decision, "anchor_phrase", "") or "").strip()
        start = float(getattr(decision, "start_sec", 0) or 0)
        end = float(getattr(decision, "end_sec", 0) or 0)
        if not text or end <= start:
            continue
        moments.append({"start": start, "end": end, "text": text})
    return moments
