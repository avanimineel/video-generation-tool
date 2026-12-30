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


_GENERIC_CHARS = {
    "you", "us", "we", "they", "them", "it", "i", "me", "my", "our", "your",
    "somebody", "someone", "anyone", "everyone", "everyone in the room",
    "person walking in", "person seated", "thing", "things", "something", "nothing",
    "five", "lost", "sits", "open", "here", "there", "one", "two", "three", "four",
}


def _clean_story_characters(raw_value, sentence: str, story: str = "") -> str:
    """Keep concrete story characters; reject pronouns, filler words, and bare numbers."""
    text = " ".join(str(raw_value or "").split())
    if not text:
        return ""
    if not story:
        return _copied(text, sentence, story)
    parts = [bit.strip(" .") for bit in re.split(r"\s*(?:,|;|\band\b)\s*", text, flags=re.I) if bit.strip(" .")]
    kept = []
    for part in parts:
        low = part.lower()
        if low in _GENERIC_CHARS or low.isdigit() or len(low) < 2:
            continue
        if low == sentence.lower() or low == story.lower():
            continue
        if part not in kept:
            kept.append(part[:40])
        if len(kept) >= 3:
            break
    return " and ".join(kept)


def _clean_story_action(raw_value, sentence: str, story: str = "") -> str:
    """Keep concrete drawable visual actions for story plans; use substring grounding only for single-line mode."""
    text = " ".join(str(raw_value or "").split())
    if not text:
        return ""
    if not story:
        return _copied(text, sentence)
    low = text.lower()
    if low == sentence.lower() or low == story.lower() or low in {"hold", "static", "none"}:
        return ""
    return text[:140]


def board_from_reply(raw, sentence: str, index: int = 0, story: str = "") -> dict | None:
    """Keep concrete scene characters and drawable actions aligned to this line and story."""
    if not isinstance(raw, dict):
        return None
    kind = str(raw.get("kind") or "").strip().lower()
    sentence = " ".join(str(sentence or "").split())
    characters = _clean_story_characters(raw.get("characters"), sentence, story)
    action = _clean_story_action(raw.get("action"), sentence, story)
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


def _look_planning_block(look: str = "") -> str:
    look_id = str(look or "").strip()
    if not look_id:
        return ""
    try:
        from app.services.look_models import look_details
        card = look_details(look_id)
    except Exception:
        return ""
    return (
        f"Selected visual look: {card.get('label') or look_id}. "
        f"Draw style: {card.get('draw') or ''} "
        f"Character turnaround: {card.get('turnaround') or ''} "
        f"Camera: {card.get('camera') or ''} "
        f"Motion: {card.get('motion') or ''} "
        f"Avoid: {card.get('avoid') or ''} "
        "Design every scene's characters, action, motion, and each cast[].look specifically so it draws cleanly in this look. "
    )


def _previous_story_block(previous: dict | None) -> str:
    if not isinstance(previous, dict):
        return ""
    lines = []
    story = _brief(previous.get("story"), 280)
    why = _brief(previous.get("why"), 200)
    if story:
        lines.append(f"Previous story: {story}")
    if why:
        lines.append(f"Previous why: {why}")
    beats = previous.get("beats") if isinstance(previous.get("beats"), list) else []
    shown = []
    for beat in beats:
        if not isinstance(beat, dict) or not beat.get("show"):
            continue
        idx = beat.get("index", "")
        who = _brief(beat.get("characters") or beat.get("label"), 60)
        act = _brief(beat.get("action"), 60)
        mot = _brief(beat.get("motion"), 60)
        shown.append(f"  - id {idx}: characters={who!r}, action={act!r}, motion={mot!r}")
    if shown:
        lines.append("Previous pictured beats:\n" + "\n".join(shown[:12]))
    return "\n".join(lines)


def story_prompt(
    lines: list,
    *,
    look: str = "",
    previous: dict | None = None,
    critique: str = "",
    guidance: str = "",
    retry: bool = False,
) -> str:
    """Ask Gemini for one plan of the whole talk, look-aware and critique-aware on retry."""
    rows = [f"{index}. {line['text']}" for index, line in enumerate(lines)]
    look_block = _look_planning_block(look)
    retry_parts = []
    if retry or previous or critique or guidance:
        retry_parts.append(
            "This is a Try Again pass: produce a noticeably stronger, clearer, and more visually varied story than the previous attempt. "
            "Keep accurate cast continuity, sharpen vague actions/motions into concrete drawable visual moments, avoid repeating the same scene on adjacent lines, and give the opening hook a strong visual beat."
        )
        prev_block = _previous_story_block(previous)
        if prev_block:
            retry_parts.append(prev_block)
        if critique:
            retry_parts.append("Weaknesses to fix from the previous run:\n" + str(critique).strip())
        if guidance:
            retry_parts.append("User direction for this new story (follow this closely):\n" + str(guidance).strip())
    retry_section = ("\n\n" + "\n\n".join(retry_parts) + "\n") if retry_parts else ""
    return (
        "Write a clear, concise story spine for this talk in story before the scenes (2-3 sentences max). "
        "Define a small consistent cast of concrete, drawable characters and signature props from the talk in cast (e.g., listener, reader, parent, daughters, finance book, balance scale, crossover chart, health meter). "
        "NEVER use vague pronouns or placeholders as characters (never 'you', 'us', 'we', 'somebody', 'everyone', 'person'). "
        "Map each pictured line ONLY to the 1-2 characters/objects from cast who visibly act in THAT specific line's scene—do not repeat the same generic character across unrelated lines. "
        "Lines that are one idea share one picture, placed on the line where that idea is clearest. "
        "A greeting, a filler, and a repeated idea stay on the speaker with show false. "
        "For a pictured line (show true): characters names the 1-2 specific cast members in THAT scene; "
        "action describes the exact visible physical action happening on screen for THAT line (concrete and drawable, not abstract text); "
        "motion describes how those characters/objects physically move on screen (NEVER generic camera directions like 'Pan left', 'Zoom in', or 'Slide up'); "
        "words is a short key phrase copied from that line or empty; reason is one sentence for why this scene fits this line. "
        "why is one sentence for the overall visual progression. "
        "cast is one row per recurring character/prop: name is its consistent short name, and look describes its specific visual appearance (clothes, colours, props, age) in the selected look so it stays recognizable across scenes. "
        + look_block
        + 'Reply with JSON only: {"story":"","why":"","cast":[{"name":"","look":""}],"boards":[{"id":0,"show":false,"characters":"","action":"","motion":"","words":"","reason":""}]}'
        + retry_section
        + "\n\nLines:\n" + "\n".join(rows)
    )


def score_story_plan(planned: dict | None, lines: list, look: str = "") -> tuple[float, list[str]]:
    """Fast deterministic quality score (0-100) and concrete issues before rendering pictures."""
    if not isinstance(planned, dict):
        return 0.0, ["Story plan is empty."]
    issues = []
    score = 100.0
    story = _brief(planned.get("story"), 400)
    why = _brief(planned.get("why"), 240)
    boards = planned.get("boards") if isinstance(planned.get("boards"), dict) else {}
    cast = planned.get("cast") if isinstance(planned.get("cast"), list) else []

    if len(story) < 20:
        issues.append("Story summary is missing or too short to anchor visual continuity.")
        score -= 18.0
    if len(why) < 12:
        issues.append("Missing clear editorial rationale in why.")
        score -= 6.0

    shown = []
    for key in sorted(k for k in boards if isinstance(k, int) or (isinstance(k, str) and k.isdigit())):
        board = boards[key]
        if isinstance(board, dict) and board.get("show"):
            shown.append((int(key), board))

    total_lines = len(lines or [])
    if total_lines >= 2 and not shown:
        issues.append("No lines have pictures (every line stayed on the speaker).")
        score -= 35.0
    elif total_lines >= 4 and len(shown) == total_lines:
        issues.append("Every single line has a picture; leave greetings, fillers, or transitions on the speaker for breathing room.")
        score -= 10.0

    prev_sig = None
    repeats = 0
    vague_actions = 0
    vague_motions = 0
    generic_chars = 0
    camera_motions = 0
    for _idx, board in shown:
        chars = " ".join(str(board.get("characters") or board.get("label") or "").split()).lower()
        act = " ".join(str(board.get("action") or "").split()).lower()
        mot = " ".join(str(board.get("motion") or "").split()).lower()
        sig = (chars, act)
        if prev_sig is not None and sig == prev_sig and any(sig):
            repeats += 1
        prev_sig = sig
        char_parts = [bit.strip() for bit in re.split(r"\s*(?:,|and)\s*", chars) if bit.strip()]
        if not char_parts or any(part in _GENERIC_CHARS for part in char_parts):
            generic_chars += 1
        if not act and not board.get("label"):
            vague_actions += 1
        if not mot or mot in {"hold", "static", "none"}:
            vague_motions += 1
        elif any(cam in mot for cam in ("pan left", "pan right", "zoom in", "zoom out", "slide up", "slide down")):
            camera_motions += 1

    if repeats:
        issues.append(f"{repeats} adjacent scene(s) repeat the exact same character and action; vary staging or merge onto one clear line.")
        score -= min(24.0, repeats * 12.0)
    if generic_chars:
        issues.append(f"{generic_chars} scene(s) use generic or pronoun characters; map each scene to specific story characters from cast.")
        score -= min(18.0, generic_chars * 6.0)
    if camera_motions:
        issues.append(f"{camera_motions} scene(s) use generic camera moves (pan/zoom/slide) instead of character or object action motion.")
        score -= min(14.0, camera_motions * 5.0)
    if shown and vague_actions > len(shown) / 2:
        issues.append("Most pictured lines lack a concrete drawable action or focal label.")
        score -= 14.0
    if shown and vague_motions > len(shown) / 2:
        issues.append("Most pictured lines lack specific movement directions in motion.")
        score -= 10.0

    named_cast = [item for item in cast if isinstance(item, dict) and str(item.get("name") or "").strip()]
    if shown and not named_cast:
        issues.append("cast is empty; list each recurring character with a consistent look description.")
        score -= 12.0
    else:
        missing_looks = [str(item.get("name")) for item in named_cast if len(str(item.get("look") or "").strip()) < 10]
        if missing_looks:
            issues.append(f"Character(s) missing specific drawn look in cast: {', '.join(missing_looks[:4])}.")
            score -= 10.0

    return max(0.0, round(score, 1)), issues


def critique_story(previous: dict | None, compare_doc: dict | None = None, look: str = "") -> dict:
    """Analyze the previous story version and last render run so Try Again fixes real weaknesses."""
    issues = []
    prev_score = 0.0
    if isinstance(previous, dict):
        beats = previous.get("beats") if isinstance(previous.get("beats"), list) else []
        boards = {}
        lines = []
        for idx, beat in enumerate(beats):
            if not isinstance(beat, dict):
                continue
            lines.append({"text": str(beat.get("text") or "")})
            boards[int(beat.get("index", idx))] = {
                "show": bool(beat.get("show")),
                "characters": beat.get("characters") or "",
                "action": beat.get("action") or "",
                "motion": beat.get("motion") or "",
                "label": beat.get("label") or "",
                "reason": beat.get("reason") or "",
            }
        prev_cast = []
        if isinstance(compare_doc, dict) and isinstance(compare_doc.get("cast_bible"), list):
            for entry in compare_doc.get("cast_bible") or []:
                if isinstance(entry, dict) and entry.get("name"):
                    prev_cast.append({"name": entry.get("name"), "look": entry.get("visualDescription") or ""})
        prev_score, base_issues = score_story_plan(
            {"story": previous.get("story") or "", "why": previous.get("why") or "", "boards": boards, "cast": prev_cast},
            lines,
            look=look,
        )
        issues.extend(base_issues)

    if isinstance(compare_doc, dict):
        failed_lines = []
        for beat in compare_doc.get("beats") or []:
            online = (beat or {}).get("online") or {}
            if not online.get("show"):
                continue
            if not (online.get("media_path") or online.get("media_url") or online.get("move_path") or online.get("move_url")):
                note = _brief(online.get("note"), 100)
                idx = beat.get("index", "")
                failed_lines.append(f"line {idx}" + (f" ({note})" if note else ""))
        if failed_lines:
            issues.append("Scenes that failed to render a visual in the last run: " + ", ".join(failed_lines[:5]) + ". Make their visual subjects concrete and easy to depict.")

    summary = "\n".join(f"- {item}" for item in dict.fromkeys(issues))
    return {"score": prev_score, "issues": list(dict.fromkeys(issues)), "summary": summary}


def _refine_story_prompt(lines: list, draft: dict, issues: list[str], *, look: str = "", guidance: str = "") -> str:
    rows = [f"{index}. {line['text']}" for index, line in enumerate(lines)]
    look_block = _look_planning_block(look)
    fix_list = "\n".join(f"- {item}" for item in issues)
    extra = f"\nUser direction to honor:\n{guidance.strip()}\n" if guidance else ""
    return (
        "Improve this draft story plan so every visual scene is concrete, distinct, and aligned to the selected look. "
        "Keep valid JSON matching the exact schema. Only use words from the spoken lines for characters, action, and words.\n"
        + look_block
        + "\nIssues to fix in this draft:\n"
        + fix_list
        + extra
        + "\nCurrent draft JSON:\n"
        + json.dumps({
            "story": draft.get("story") or "",
            "why": draft.get("why") or "",
            "cast": draft.get("cast") or [],
            "boards": [
                {"id": int(idx), **{k: v for k, v in board.items() if k in {"show", "characters", "action", "motion", "label", "reason"}}}
                for idx, board in sorted((draft.get("boards") or {}).items())
                if isinstance(idx, int) and isinstance(board, dict)
            ],
        })
        + "\n\nLines:\n"
        + "\n".join(rows)
        + '\n\nReply with JSON only: {"story":"","why":"","cast":[{"name":"","look":""}],"boards":[{"id":0,"show":false,"characters":"","action":"","motion":"","words":"","reason":""}]}'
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


def _call_story_llm(prompt: str, *, timeout: int = 90, temperature: float = 0.2):
    from app.services.editorial_planner import ultra_json

    try:
        return ultra_json(prompt, stage="story", timeout=timeout, temperature=temperature)
    except TypeError:
        return ultra_json(prompt, stage="story", timeout=timeout)


def _unpack_story_reply(data, lines: list) -> dict:
    if not isinstance(data, dict):
        return {}
    story = _brief(data.get("story"))
    why = _brief(data.get("why"))
    boards = parse_boards(json.dumps(data), lines) if data else {}
    cast = planned_cast(data.get("cast"))
    if not (story or boards):
        return {}
    return {"story": story, "why": why, "boards": boards, "cast": cast}


def story_plan(
    lines: list,
    *,
    look: str = "",
    previous: dict | None = None,
    critique: str = "",
    guidance: str = "",
    retry: bool = False,
) -> dict:
    """Gemini names the boards for the whole talk (look-aware, critique-aware, quality-gated)."""
    lines = [line for line in (lines or []) if str(line.get("text") or "").strip()]
    plan_error = ""
    candidate = {}
    if lines:
        prompt = story_prompt(
            lines,
            look=look,
            previous=previous,
            critique=critique,
            guidance=guidance,
            retry=retry,
        )
        temp = 0.55 if retry else 0.2
        try:
            data = _call_story_llm(prompt, timeout=90, temperature=temp)
            candidate = _unpack_story_reply(data, lines)
        except Exception as exc:
            plan_error = " ".join(str(exc).split())[:400]
            candidate = {}

    if candidate.get("story") and candidate.get("boards"):
        cand_score, cand_issues = score_story_plan(candidate, lines, look=look)
        prev_score = critique_story(previous, look=look)["score"] if previous else 0.0
        needs_refine = bool(cand_issues) and (cand_score < 85.0 or (retry and previous and cand_score <= prev_score))
        if needs_refine:
            try:
                refined_raw = _call_story_llm(
                    _refine_story_prompt(lines, candidate, cand_issues, look=look, guidance=guidance),
                    timeout=60,
                    temperature=0.45,
                )
                refined = _unpack_story_reply(refined_raw, lines)
                if refined.get("story") and refined.get("boards"):
                    ref_score, _ = score_story_plan(refined, lines, look=look)
                    if ref_score >= cand_score:
                        candidate = refined
            except Exception:
                pass
        return candidate

    local = local_story_plan(lines)
    boards = dict(candidate.get("boards") or local["boards"])
    result = {
        "story": candidate.get("story") or local["story"],
        "why": candidate.get("why") or local["why"],
        "boards": boards,
        "cast": candidate.get("cast") or [],
    }
    if plan_error:
        result["note"] = plan_error
    return result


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
