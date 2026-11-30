"""Design tokens for the tactile paper explainer.

The colours, the type, and the board shapes are fixed. The spoken line chooses
which board is drawn. A stored icon of a wallet, a house, or a coin is not used.
"""
from __future__ import annotations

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


def rgb(value: str) -> tuple:
    text = str(value or "").lstrip("#")
    return tuple(int(text[index:index + 2], 16) for index in (0, 2, 4))


def choose_board(text: str) -> dict:
    """Pick one board from the words. The words stay the labels."""
    from app.services.paper_cut_motion import spoken_pieces

    raw = " ".join(str(text or "").split())
    low = raw.lower()
    pieces = spoken_pieces(raw)
    left = pieces[0] if pieces else ""
    right = pieces[1] if len(pieces) > 1 else ""
    if re.search(r"\b(enough|versus|vs\.?|too much|too little)\b", low) or (
        re.search(r"\bor\b", low) and len(pieces) >= 2
    ):
        return {"kind": "gauge", "left": left, "right": right, "label": left}
    if re.search(r"\b(increase|reduce|less|more|expenses|income)\b", low) and len(pieces) >= 2:
        return {"kind": "bars", "left": left, "right": right, "label": left}
    if re.search(r"\d", raw) and len(pieces) <= 3:
        return {"kind": "pill", "left": left, "right": "", "label": " ".join(pieces[:3]).upper()}
    return {"kind": "cut", "left": left, "right": right, "label": left}
