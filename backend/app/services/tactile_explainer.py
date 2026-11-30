"""Design tokens for the tactile paper explainer.

The colours stay fixed. Each spoken line picks one animated board: a title card,
a cover, a typed line, one paper mark, a gauge, two bars, or a pill. The words
on the board are the spoken words. A stored wallet, house, or coin is not used.
"""
from __future__ import annotations

import math
import re

TOKENS = {
    "canvas": "#F5F0E6",
    "card": "#FFFFFF",
    "mustard": "#E5B83B",
    "slate": "#3B6E9C",
    "orange": "#D97A36",
    "ink": "#1E1E1E",
    "muted": "#A39E93",
}

PAPER_INKS = (TOKENS["slate"], TOKENS["mustard"], TOKENS["orange"])
# Boards that take turns when the line is not a comparison, a rise and a fall, or a short number.
BOARD_ROTATION = ("card", "cover", "line", "mark")
FULL_BOARDS = {"gauge", "bars", "line", "mark"}


def rgb(value: str) -> tuple:
    text = str(value or "").lstrip("#")
    return tuple(int(text[index:index + 2], 16) for index in (0, 2, 4))


def board_motion(elapsed: float) -> float:
    """How far this board has arrived. It steps at 12 frames a second, then eases out and holds."""
    from app.services.overlay_styles import PAPER_STEP_FPS, ease_out

    step = math.floor(max(0.0, float(elapsed)) * PAPER_STEP_FPS) / PAPER_STEP_FPS
    return ease_out(min(1.0, step / 0.45))


def shown_line(text: str, progress: float) -> str:
    """The words revealed so far. Later words stay off the board until the line catches up."""
    words = str(text or "").split()
    if not words or progress <= 0:
        return ""
    count = max(1, math.ceil(min(1.0, progress) * len(words)))
    return " ".join(words[:count])


def choose_board(text: str, index: int = 0) -> dict:
    """Pick one animated board. Neighbouring lines take different boards."""
    from app.services.paper_cut_motion import spoken_pieces

    raw = " ".join(str(text or "").split())
    low = raw.lower()
    pieces = spoken_pieces(raw)
    left = pieces[0] if pieces else ""
    right = pieces[1] if len(pieces) > 1 else ""
    slot = int(index or 0)
    if re.search(r"\b(enough|versus|vs\.?|too much|too little)\b", low) or (
        re.search(r"\bor\b", low) and len(pieces) >= 2
    ):
        kind = "gauge"
    elif re.search(r"\b(increase|reduce|less|more|expenses|income)\b", low) and len(pieces) >= 2:
        kind = "bars"
    elif re.search(r"\d", raw) and len(pieces) <= 4:
        kind = "pill"
    else:
        kind = BOARD_ROTATION[slot % len(BOARD_ROTATION)]
    label = " ".join(pieces[:3]).upper() if kind == "pill" else (left or raw[:42])
    return {
        "kind": kind,
        "left": left,
        "right": right,
        "label": label,
        "line": raw,
        "index": slot,
        "full": kind in FULL_BOARDS,
        "ink": PAPER_INKS[slot % len(PAPER_INKS)],
    }
