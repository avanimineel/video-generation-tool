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
# Cream boards cover the speaker. A card and a pill stay on top of the person.
FULL_BOARDS = {"gauge", "bars", "choice", "line"}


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


def _caption_span(caption):
    if isinstance(caption, dict):
        start = float(caption.get("start") or 0)
        end = float(caption.get("end") or 0)
        text = str(caption.get("translated_text") or caption.get("text") or "")
        return start, end, text
    start = float(getattr(caption, "start", 0) or 0)
    end = float(getattr(caption, "end", 0) or 0)
    text = str(getattr(caption, "translated_text", "") or getattr(caption, "text", "") or "")
    return start, end, text


def spoken_sentence(captions, start: float, end: float, fallback: str = "") -> str:
    """The caption that covers this moment. The board types this sentence, not the one-word anchor."""
    best = ""
    best_score = 0.0
    for caption in captions or []:
        c0, c1, text = _caption_span(caption)
        text = " ".join(text.split())
        if not text or c1 <= c0:
            continue
        overlap = min(c1, float(end)) - max(c0, float(start))
        if c0 <= float(start) < c1:
            overlap = max(overlap, 0.01)
        if overlap > best_score:
            best_score = overlap
            best = text
    return best or " ".join(str(fallback or "").split())


def _content_words(text: str) -> list:
    skip = {"the", "and", "for", "your", "with", "from", "this", "that", "into", "you", "our", "were"}
    words = []
    for word in re.findall(r"[A-Za-z0-9']+", text or ""):
        clean = word.replace("'", "").lower()
        if len(clean) < 3 or clean in skip:
            continue
        words.append(clean)
    return words


def _sides(low: str, pieces: list) -> tuple:
    if "too little" in low and "too much" in low:
        return "too little", "too much"
    if "expense" in low and "income" in low:
        return "expenses", "income"
    if re.search(r"\bor\b", low):
        left_raw, right_raw = re.split(r"\bor\b", low, maxsplit=1)
        left_words = _content_words(left_raw)
        right_words = _content_words(right_raw)
        left = left_words[-1] if left_words else (pieces[0] if pieces else "")
        right = right_words[0] if right_words else (pieces[1] if len(pieces) > 1 else "")
        return left, right
    return (pieces[0] if pieces else ""), (pieces[1] if len(pieces) > 1 else "")


def _claim(low: str, pieces: list) -> str:
    if "while" in low:
        tail = re.split(r"\b(instead|so|because)\b|,", low.split("while", 1)[1])[0]
        words = _content_words(tail)[:3]
        return ("WHILE " + " ".join(words)).upper() if words else "WHILE"
    for verb in ("hand over", "give", "choose"):
        if verb in low:
            words = _content_words(low.split(verb, 1)[0] + " " + verb + " " + low.split(verb, 1)[1])
            start = 0
            flat = " ".join(words)
            head = " ".join(_content_words(verb))
            if head and head in flat:
                start = flat.index(head)
                words = flat[start:].split()
            return " ".join(words[:3]).upper()
    strong = [piece for piece in pieces if len(piece) >= 4]
    return " ".join((strong or pieces)[:3]).upper()


def choose_board(text: str, index: int = 0) -> dict:
    """Pick the board from the whole sentence. A chart covers the speaker. Other lines stay on the person."""
    from app.services.paper_cut_motion import spoken_pieces

    raw = " ".join(str(text or "").split())
    low = raw.lower()
    pieces = spoken_pieces(raw)
    left, right = _sides(low, pieces)
    slot = int(index or 0)
    if re.search(r"\b(enough|too much|too little)\b", low):
        kind = "gauge"
        if "too little" not in low or "too much" not in low:
            left, right = "", ""
    elif re.search(r"\b(increase|reduce)\b", low) and (len(pieces) >= 2 or ("expense" in low and "income" in low)):
        kind = "bars"
    elif re.search(r"\bor\b", low) and left and right:
        kind = "choice"
    elif re.search(r"\d", raw) and len(raw.split()) <= 6:
        kind = "pill"
    elif re.search(r"\b(if|most of us|instead of|hand over|while we)\b", low):
        kind = "line"
    else:
        kind = "card"
    if kind == "gauge" and "enough" in low:
        label = "enough"
    elif kind in ("pill", "line"):
        label = _claim(low, pieces)
    else:
        label = left or (pieces[0] if pieces else raw[:42])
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
