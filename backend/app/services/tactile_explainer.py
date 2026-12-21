"""Design tokens for the tactile paper explainer.

The local model names the board. This file checks that the name is one the
painter can draw and that every label is copied from the spoken line.
"""
from __future__ import annotations

import json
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


BOARD_KINDS = {"speaker", "card", "pill", "line", "gauge", "bars", "choice"}


def board_prompt(lines: list) -> str:
    """Ask the local model what this one line shows. The line is quoted, not rewritten."""
    text = lines[0]["text"] if lines else ""
    return (
        "Decide the picture for this spoken line. "
        "show is false when the line has nothing to show and the speaker stays. "
        "characters are the people, animals, flowers, books, and other named things in this line, or empty. "
        "action and words are short copies from this line, or empty. "
        "motion is how the picture moves. reason is why. "
        "Do not add words that are not in the line. "
        'Reply with JSON only: {"show":false,"characters":"","action":"","motion":"","words":"","reason":""}\n\n'
        f"Line: {text}"
    )


def _copied(phrase: str, sentence: str, also: str = "") -> str:
    """A label copied from this line, or a person copied from the story. The whole line is dropped."""
    text = " ".join(str(phrase or "").split())
    spoken = " ".join(str(sentence or "").split())
    story = " ".join(str(also or "").split())
    if not text or text.lower() == spoken.lower() or (story and text.lower() == story.lower()):
        return ""
    if text.lower() in spoken.lower() or (story and text.lower() in story.lower()):
        return text
    return ""


def _shown(raw, copied: bool, kind: str) -> bool:
    """The model says whether this line has a picture. A named board still counts."""
    show = raw.get("show")
    if isinstance(show, bool):
        return show and (copied or kind in BOARD_KINDS - {"speaker"})
    text = str(show or "").strip().lower()
    if text in {"false", "no", "0"} or kind == "speaker":
        return False
    if text in {"true", "yes", "1"}:
        return copied or kind in BOARD_KINDS - {"speaker"}
    return copied or kind in BOARD_KINDS - {"speaker"}


def board_from_reply(raw, sentence: str, index: int = 0, story: str = "") -> dict | None:
    """Keep a picture when its words are in the sentence. A person may come from the story."""
    if not isinstance(raw, dict):
        return None
    kind = str(raw.get("kind") or "").strip().lower()
    sentence = " ".join(str(sentence or "").split())
    characters = _copied(raw.get("characters"), sentence, story)
    action = _copied(raw.get("action"), sentence)
    left = _copied(raw.get("left"), sentence)
    right = _copied(raw.get("right"), sentence)
    label = _copied(raw.get("words") or raw.get("label"), sentence)
    copied = bool(characters or action or left or right or label)
    reason = " ".join(str(raw.get("reason") or "").split())[:280]
    motion = " ".join(str(raw.get("motion") or "").split())[:160]
    shown = _shown(raw, copied, kind)
    if not shown:
        kind = "speaker"
    elif kind not in BOARD_KINDS or kind == "speaker":
        kind = "picture"
    return {
        "show": shown,
        "kind": kind,
        "characters": characters,
        "action": action,
        "motion": motion,
        "left": left,
        "right": right,
        "label": label,
        "reason": reason,
        "line": sentence,
        "index": int(index or 0),
        "full": kind in FULL_BOARDS,
        "ink": PAPER_INKS[int(index or 0) % len(PAPER_INKS)],
    }


def parse_boards(text: str, lines: list) -> dict:
    """Accept one board object, or a list of boards with ids."""
    match = re.search(r"\{.*\}", text or "", re.S)
    if not match:
        return {}
    try:
        data = json.loads(match.group(0))
    except ValueError:
        return {}
    story = data.get("story") if isinstance(data, dict) else ""
    if isinstance(data, dict) and len(lines) == 1 and any(key in data for key in ("kind", "show", "words", "characters")):
        board = board_from_reply(data, lines[0]["text"], 0, str(story or ""))
        return {0: board} if board else {}
    raw_rows = data.get("boards") if isinstance(data, dict) else None
    if not isinstance(raw_rows, list):
        return {}
    found = {}
    for raw in raw_rows:
        if not isinstance(raw, dict):
            continue
        try:
            index = int(raw.get("id"))
        except (TypeError, ValueError):
            continue
        if index < 0 or index >= len(lines) or index in found:
            continue
        board = board_from_reply(raw, lines[index]["text"], index, str(story or ""))
        if board is not None:
            found[index] = board
    return found


def story_prompt(lines: list) -> str:
    """Ask Gemini for one plan of the whole talk. A greeting stays on the speaker."""
    rows = [f"{index}. {line['text']}" for index, line in enumerate(lines)]
    return (
        "Write the complete story of this talk in story before the pictures. "
        "Name each character in that story, using words from the lines: people, animals, flowers, books, and the other things the lines name. "
        "Every picture uses those same characters. A later line keeps a character's name when that character continues, even when this line does not repeat the name. "
        "Lines that are one idea share one picture, placed on the line where that idea is clearest. "
        "A greeting, a filler, and a repeated idea stay on the speaker with show false. "
        "For a picture, show is true. action and words are short copies from that same line, or empty. "
        "characters are the people, animals, flowers, books, and other named things from the story who act on this line. Do not use a generic role or an abstract word as a character. "
        "motion is how that picture moves. "
        "why is one sentence for this order. "
        "reason is one sentence for that line. Do not invent a new person for a line that continues someone already in the story. "
        "cast is one row per named character. name is copied from the lines. look is how that character is drawn in every scene. "
        'Reply with JSON only: {"story":"","why":"","cast":[{"name":"","look":""}],"boards":[{"id":0,"show":false,"characters":"","action":"","motion":"","words":"","reason":""}]}\n\n'
        "Lines:\n" + "\n".join(rows)
    )


def planned_cast(raw) -> list:
    """Keep a drawn look only for a character the plan already named."""
    rows = []
    if not isinstance(raw, list):
        return rows
    for item in raw:
        if not isinstance(item, dict):
            continue
        name = " ".join(str(item.get("name") or "").split())[:40]
        look = " ".join(str(item.get("look") or item.get("visualDescription") or "").split())[:180]
        if name:
            rows.append({"name": name, "look": look})
    return rows


def _brief(value, limit: int = 400) -> str:
    return " ".join(str(value or "").split())[:limit]


def local_story_plan(lines: list) -> dict:
    """One story from the spoken lines. Each scene stays on its own line."""
    from app.services.scene_beats import story_cast

    boards = boards_for_lines(lines)
    names = story_cast("", [{"text": (line or {}).get("text") or ""} for line in lines or []])
    if names:
        story = (
            f"This story follows {' and '.join(names)}. "
            "Each scene uses the people from its own spoken line. "
            "The same people continue when the next line continues them."
        )
    else:
        story = "Each scene follows its own spoken line, in the order of the talk. The same people continue when the next line continues them."
    return {
        "story": _brief(story),
        "why": "Each scene uses the people from its own spoken line. The same people continue when the next line continues them.",
        "boards": boards,
    }


def story_plan(lines: list) -> dict:
    """Gemini names the boards for the whole talk. A missing reply uses the spoken lines."""
    from app.services.editorial_planner import gemini_json

    lines = [line for line in (lines or []) if str(line.get("text") or "").strip()]
    data = {}
    if lines:
        try:
            data = gemini_json(story_prompt(lines), timeout=90)
        except Exception:
            data = {}
    if not isinstance(data, dict):
        data = {}
    story = _brief(data.get("story"))
    why = _brief(data.get("why"))
    boards = parse_boards(json.dumps(data), lines) if data else {}
    cast = planned_cast(data.get("cast"))
    if story and boards:
        return {"story": story, "why": why, "boards": boards, "cast": cast}
    local = local_story_plan(lines)
    return {
        "story": story or local["story"],
        "why": why or local["why"],
        "boards": boards or local["boards"],
        "cast": cast,
    }


def story_boards(lines: list) -> dict:
    """The boards from one story plan."""
    return story_plan(lines).get("boards") or {}


def boards_from_model(lines: list) -> dict:
    """The local model names each board. A line with no reply is left on the speaker."""
    from app.services.local_story_models import _generate_qwen, models_enabled, qwen_dir, release_qwen

    lines = [line for line in (lines or []) if str(line.get("text") or "").strip()]
    if not lines or not models_enabled() or qwen_dir() is None:
        return {}
    path = qwen_dir()
    found = {}
    try:
        for index, line in enumerate(lines):
            try:
                reply = _generate_qwen(path, board_prompt([line]), 80)
            except Exception:
                continue
            board = parse_boards(reply, [line]).get(0)
            if board:
                board["index"] = index
                board["ink"] = PAPER_INKS[index % len(PAPER_INKS)]
                found[index] = board
    finally:
        release_qwen()
    return found


_NUMBER_WORDS = {"one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"}


def _as_said(word: str, sentence: str) -> str:
    target = str(word or "").lower()
    if not target:
        return ""
    for token in sentence.split():
        bare = token.strip(".,!?;:\"'")
        if bare.lower() == target:
            return bare
    return ""


def boards_for_lines(lines: list) -> dict:
    """One animated board per new thing already named in the line. A repeat stays on the speaker."""
    from app.services.shot_direction import _TRAVEL, _words, direct_line

    boards = {}
    previous = ""
    last_picture = -10.0
    for index, line in enumerate(lines or []):
        text = " ".join(str((line or {}).get("text") or "").split())
        decision = direct_line({
            "text": text,
            "intent": (line or {}).get("intent") or "",
            "viral": (line or {}).get("viral") or [],
        }, previous)
        if decision["draw"] and decision["subject"]:
            previous = decision["subject"]
        start = float((line or {}).get("start") or 0)
        holding = start > 0 and start - last_picture < 4
        if not text or not decision["draw"] or decision["cut"] == "match" or holding:
            reason = "The picture is still holding." if holding else (
                "The same thing is already on screen." if decision["cut"] == "match" else "Left on the speaker."
            )
            boards[index] = {"show": False, "kind": "speaker", "reason": reason}
            continue
        subject = _as_said(decision["subject"], text)
        extra = _as_said(decision["extra"], text)
        action = ""
        for word in _words(text):
            if word in _TRAVEL:
                action = _as_said(word, text)
                break
        number = any(character.isdigit() for character in decision["subject"]) or decision["subject"] in _NUMBER_WORDS
        if number and not extra:
            kind = "gauge" if "%" in text or "percent" in text.lower() else "line"
            motion = "It winds up, then holds." if decision["anticipation"] else "The word eases on, then holds."
            board = {"kind": kind, "label": subject, "motion": motion}
        elif action:
            board = {
                "kind": "picture",
                "characters": subject,
                "action": action,
                "label": subject,
                "motion": "The figure eases across, then holds." if decision["arc"] else "The figure eases on, then holds.",
            }
        elif extra:
            board = {
                "kind": "choice",
                "left": subject,
                "right": extra,
                "motion": "The two sides ease apart, then hold.",
            }
        else:
            board = {"kind": "card", "label": subject, "motion": "The card eases down, then holds."}
        board.update({
            "show": True,
            "reason": f"The line names {subject}.",
        })
        boards[index] = board
        if start > 0:
            last_picture = start
    return boards
