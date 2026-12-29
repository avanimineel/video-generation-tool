"""Short-form agents that run after captions and again after the visual plan.

The words stay the spoken captions. Viral inferences only name patterns already in those
lines. A later agent may drop an overlay. It may not invent a sentence, a number, or a place.
"""
from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

VIRAL_PATTERNS = (
    ("specific_number", re.compile(r"\d")),
    ("open_question", re.compile(r"\?")),
    ("contrast", re.compile(r"\b(but|not|only|never|without|instead)\b", re.I)),
    ("direct_address", re.compile(r"\b(you|your)\b", re.I)),
    ("stakes", re.compile(r"\b(stop|avoid|save[ds]?|lose|win|risk|free|now|secret)\b", re.I)),
)

MOOD_WORDS = {
    "win": re.compile(r"\b(win|launch|result|saved|success|congrats)\b", re.I),
    "effort": re.compile(r"\b(train|workout|push|heavy|hard|sweat|effort)\b", re.I),
    "weather": re.compile(r"\b(rain|storm|thunder|lightning|weather)\b", re.I),
    "digital": re.compile(r"\b(app|software|glitch|bug|code|online|digital)\b", re.I),
    "future": re.compile(r"\b(future|space|science|universe|planet)\b", re.I),
    "document": re.compile(r"\b(report|letter|bill|contract|document)\b", re.I),
}

EFFECT_MOOD = {
    "confetti": {"win"},
    "fog": {"effort"},
    "storm": {"weather"},
    "glitch": {"digital"},
    "space": {"future"},
    "light_leak": {"story", "place"},
}

PACK_BY_DOMAIN = {
    "finance": "direct_response",
    "business": "direct_response",
    "fitness": "direct_response",
    "medical": "documentary",
    "legal": "documentary",
    "education": "documentary",
    "real_estate": "documentary",
    "sports": "direct_response",
    "general": "explainer",
}

GAP_SECONDS = 0.7
MAX_PUNCH_PER_30S = 8
OPENING_SECONDS = 7.0


def _text(caption) -> str:
    translated = str(getattr(caption, "translated_text", "") or "").strip()
    spoken = str(getattr(caption, "text", "") or "").strip()
    if translated and spoken and translated.casefold() != spoken.casefold():
        return translated
    return translated or spoken


def viral_hits(text: str) -> list:
    return [name for name, pattern in VIRAL_PATTERNS if pattern.search(text or "")]


def moods_in(text: str) -> set:
    return {name for name, pattern in MOOD_WORDS.items() if pattern.search(text or "")}


def tag_intent(text: str, index: int, total: int, start: float) -> str:
    hits = set(viral_hits(text))
    if index == 0 or start < 3.0:
        return "hook"
    if "specific_number" in hits or "contrast" in hits:
        return "claim"
    if re.search(r"\b(because|study|shown|data|proof|percent)\b", text or "", re.I):
        return "proof"
    if total > 1 and index >= total - 1:
        return "cta"
    if re.search(r"\b(start|follow|click|join|subscribe|download)\b", text or "", re.I):
        return "cta"
    return "story"


def style_pack(domain: str | None) -> str:
    key = (domain or "general").strip().lower().replace(" ", "_").replace("-", "_")
    return PACK_BY_DOMAIN.get(key, "explainer")


def build_story(captions, beats=None) -> dict:
    """Arrange the spoken lines into a hook, claim, proof, story, and CTA. Copy stays verbatim.

    `beats` groups neighboring row indexes into one claim. The joined text is the
    spoken lines in order. Nothing is rewritten.
    """
    rows = []
    total = len(captions or [])
    for index, caption in enumerate(captions or []):
        text = _text(caption)
        if not text:
            continue
        start = float(getattr(caption, "start", 0) or 0)
        hits = viral_hits(text)
        score = len(hits) * 2 + (2 if start < 3 else 0)
        rows.append({
            "index": index,
            "start": start,
            "end": float(getattr(caption, "end", start) or start),
            "text": text,
            "intent": tag_intent(text, index, total, start),
            "viral": hits,
            "moods": sorted(moods_in(text)),
            "score": score,
        })
    if not rows:
        return {"spine": {}, "lines": [], "inferences": [], "viral_score": 0}
    opening = [row for row in rows if row["start"] < 5] or rows[:1]
    hook = max(opening, key=lambda row: (row["score"], -row["start"]))
    later = [row for row in rows if row["index"] != hook["index"]]
    claim = next((row for row in later if row["intent"] == "claim"), None)
    proof = next((row for row in later if row["intent"] == "proof" and row is not claim), None)
    cta = next((row for row in reversed(rows) if row["intent"] == "cta" and row is not hook), None)
    used = {id(item) for item in (hook, claim, proof, cta) if item}
    story = next((row for row in rows if id(row) not in used and row["intent"] == "story"), None)
    spine = {
        "hook": hook["text"],
        "claim": claim["text"] if claim else "",
        "proof": proof["text"] if proof else "",
        "story": story["text"] if story else "",
        "cta": cta["text"] if cta else "",
    }
    inferences = []
    for row in rows:
        if row["viral"]:
            inferences.append({
                "start": row["start"],
                "text": row["text"],
                "patterns": row["viral"],
                "why": "Spoken line already contains " + ", ".join(row["viral"]) + ".",
            })
    first = min(rows, key=lambda row: row["start"])
    if not first["viral"]:
        inferences.append({
            "start": first["start"],
            "text": first["text"],
            "patterns": [],
            "why": "Opening line has no number, question, contrast, or direct address. The picture uses the strongest spoken line inside the first 7 seconds.",
        })
    from app.services.local_story_models import beat_source, caption_beat_groups, normalize_groups
    groups = normalize_groups(len(rows), beats) if beats is not None else caption_beat_groups(rows)
    story_beats = []
    for group in groups:
        members = [rows[index] for index in group]
        story_beats.append({
            "start": members[0]["start"],
            "end": members[-1]["end"],
            "text": " ".join(member["text"] for member in members),
            "lines": [member["text"] for member in members],
            "caption_indexes": [member["index"] for member in members],
        })
        for member in members:
            member["beat"] = members[0]["index"]
    from app.services.shot_direction import direct_lines
    direct_lines(rows)
    return {
        "spine": spine,
        "lines": rows,
        "beats": story_beats,
        "beat_source": "given" if beats is not None else beat_source(),
        "inferences": inferences,
        "viral_score": sum(row["score"] for row in rows),
    }


def _nearby_text(captions, start: float, end: float) -> str:
    parts = []
    for caption in captions or []:
        c_start = float(getattr(caption, "start", 0) or 0)
        c_end = float(getattr(caption, "end", c_start) or c_start)
        if c_start < end + 1 and c_end > start - 1:
            parts.append(_text(caption))
    return " ".join(parts)


def relevance_agent(graphics, captions, story):
    """Decorative effects stay only when the spoken mood supports them."""
    kept = []
    dropped = []
    lines = story.get("lines") or []
    for graphic in graphics:
        effect = (getattr(graphic, "parameters", None) or {}).get("effect")
        allowed = EFFECT_MOOD.get(effect)
        if getattr(graphic, "template_id", "") != "look_effect" or not allowed:
            kept.append(graphic)
            continue
        window = _nearby_text(captions, graphic.start, graphic.end)
        found = moods_in(window)
        nearby = [row for row in lines if row["start"] < graphic.end + 1 and row["end"] > graphic.start - 1]
        if "story" in allowed and any(row["intent"] == "story" for row in nearby):
            found.add("story")
        if "place" in allowed and re.search(r"\b(city|street|home|house|store|office)\b", window, re.I):
            found.add("place")
        if found & allowed:
            kept.append(graphic)
        else:
            dropped.append({"id": graphic.id, "effect": effect, "reason": "mood gate"})
    return kept, dropped


def _picture_layer(graphic) -> bool:
    return getattr(graphic, "template_id", "") in ("look_effect", "youtube_insert", "split_screen_vertical")


def _time_hit(item, other) -> bool:
    return float(item.start) < float(other.end) - 0.05 and float(other.start) < float(item.end) - 0.05


def _rank(graphic) -> int:
    template = getattr(graphic, "template_id", "")
    if template in ("kinetic_typography", "mixed_typography_title"):
        return 0
    if template in ("youtube_insert", "split_screen_vertical"):
        return 1
    if template == "source_reframe":
        return 2
    if template == "look_effect":
        return 4
    return 3


def density_agent(graphics):
    """Keep overlays at least 700 ms apart and punch-ins under 8 per 30 seconds."""
    ordered = sorted(graphics, key=lambda graphic: (float(graphic.start), _rank(graphic)))
    kept = []
    dropped = []
    for graphic in ordered:
        conflict = [
            other for other in kept
            if abs(float(graphic.start) - float(other.start)) < GAP_SECONDS
            or (_picture_layer(graphic) and _picture_layer(other) and _time_hit(graphic, other))
        ]
        if not conflict:
            kept.append(graphic)
            continue
        worst = max(conflict, key=_rank)
        if _rank(graphic) < _rank(worst):
            kept.remove(worst)
            dropped.append({"id": worst.id, "reason": "700ms gap"})
            kept.append(graphic)
        else:
            dropped.append({"id": graphic.id, "reason": "700ms gap"})
    reframes = [graphic for graphic in kept if graphic.template_id == "source_reframe"]
    remove = set()
    for graphic in reframes:
        window = [item for item in reframes if graphic.start <= item.start < graphic.start + 30]
        if len(window) > MAX_PUNCH_PER_30S:
            extra = sorted(window, key=lambda item: item.start)[MAX_PUNCH_PER_30S:]
            remove.update(item.id for item in extra)
    if remove:
        dropped.extend({"id": item_id, "reason": "punch cap"} for item_id in remove)
        kept = [graphic for graphic in kept if graphic.id not in remove]
    glitches = [graphic for graphic in kept if (getattr(graphic, "parameters", None) or {}).get("effect") == "glitch"]
    extra_glitch = set()
    for graphic in glitches:
        window = [item for item in glitches if graphic.start <= item.start < graphic.start + 15]
        if len(window) > 2:
            extra_glitch.update(item.id for item in sorted(window, key=lambda item: item.start)[2:])
    if extra_glitch:
        dropped.extend({"id": item_id, "reason": "glitch cap"} for item_id in extra_glitch)
        kept = [graphic for graphic in kept if graphic.id not in extra_glitch]
    return kept, dropped


def _allowed(chosen, choice_made, key: str) -> bool:
    return bool(choice_made) and key in (chosen or [])


def _graphic(item_id, start, end, template, title, parameters):
    from app.core.models import MotionGraphicItem
    return MotionGraphicItem(id=item_id, start=round(start, 2), end=round(end, 2), template_id=template, title=title, parameters=parameters)


def caption_agent(state, chosen, choice_made):
    """Highlight the spoken word inside the existing clause. Do not recut the line into short boxes."""
    if _allowed(chosen, choice_made, "paper_purple"):
        from app.services.overlay_styles import apply_paper_purple_captions
        changed = apply_paper_purple_captions(state, chosen, choice_made)
        return {"status": "paper", "captions": changed, "sync_ms": 80, "chunking": "spoken_clause"}
    if not _allowed(chosen, choice_made, "kinetic_captions"):
        return {"status": "waiting" if not choice_made else "off", "sync_ms": 80}
    changed = 0
    if _allowed(chosen, choice_made, "kinetic_captions"):
        for caption in getattr(state, "captions", None) or []:
            style = getattr(caption, "style", None)
            if style is None:
                continue
            style.has_highlight = True
            style.highlight_bounce = True
            color = str(getattr(getattr(state, "settings", None), "caption_highlight_color", "") or "#F5E642")
            style.highlight_active_color = color if color.startswith("#") and len(color) in (4, 7) else "#F5E642"
            style.highlight_scale = 1.08
            style.font_weight = "900"
            style.animation_type = "pop"
            changed += 1
    return {"status": "highlight", "captions": changed, "sync_ms": 80, "chunking": "spoken_clause"}


def opening_target(story) -> dict:
    """The spoken line inside the first 7 seconds that should carry the opening picture."""
    lines = story.get("lines") or []
    if not lines:
        return {"weak": False, "text": "", "start": None}
    first = min(lines, key=lambda row: row["start"])
    window = [row for row in lines if row["start"] < OPENING_SECONDS] or [first]
    best = max(window, key=lambda row: (len(row["viral"]), row["score"], -row["start"]))
    return {
        "weak": not first["viral"],
        "text": best["text"],
        "start": best["start"],
        "index": best["index"],
        "first": first["text"],
        "first_index": first["index"],
    }


def _speaker_focus(state, moment: float) -> float:
    """Vertical centre of the speaker's head, or the upper-third default when no face is measured."""
    try:
        from app.services.subject_layers import speaker_head_band
        band = speaker_head_band(state, moment)
    except Exception:
        band = None
    if not band:
        return 0.35
    centre = (band[0] + band[1]) / 2
    if 0.15 <= centre <= 0.55:
        return round(centre, 3)
    return 0.35


def _zoom(state) -> float:
    from app.services.overlay_styles import PUNCH_SCALE
    try:
        scale = float(getattr(getattr(state, "settings", None), "punch_scale", PUNCH_SCALE) or PUNCH_SCALE)
    except (TypeError, ValueError):
        scale = PUNCH_SCALE
    return min(PUNCH_SCALE, max(1.05, scale))


def emphasis_agent(state, graphics, story, chosen, choice_made):
    """Punch in on an emphasized spoken line, at least 3 seconds apart, at most 8 per 30 seconds."""
    graphics = [graphic for graphic in graphics if not ((getattr(graphic, "parameters", None) or {}).get("retention_camera"))]
    opening = opening_target(story)
    if not _allowed(chosen, choice_made, "punch_in"):
        return graphics, {"status": "waiting" if not choice_made else "off", "added": 0, "opening": opening}
    added = []
    last = -10.0
    last_jump = -10.0
    focus_y = _speaker_focus(state, opening["start"] or 0)
    zoom = _zoom(state)
    for row in story.get("lines") or []:
        emphasized = row["intent"] in ("hook", "claim") or "specific_number" in row["viral"] or "contrast" in row["viral"]
        if opening["weak"] and row["index"] == opening["first_index"] and opening["index"] != row["index"]:
            emphasized = False
        if opening["weak"] and row["index"] == opening["index"] and row["score"] > 0:
            emphasized = True
        if not emphasized or row["start"] - last < 3:
            continue
        if sum(1 for item in added if row["start"] < item.start + 30) >= MAX_PUNCH_PER_30S:
            break
        jump = row["intent"] == "hook" and last > 0 and row["start"] - last_jump >= 8
        if jump:
            last_jump = row["start"]
        from app.services.overlay_styles import PUNCH_FRAMES, motion_seconds
        end = min(row["end"], row["start"] + 1.6)
        if end - row["start"] < motion_seconds(PUNCH_FRAMES):
            end = row["start"] + motion_seconds(PUNCH_FRAMES)
        added.append(_graphic(
            f"emphasis_{len(added)}_{int(row['start'] * 100)}",
            row["start"],
            end,
            "source_reframe",
            "Jump cut" if jump else "Punch-in",
            {
                "editorial_generated": True,
                "retention_camera": True,
                "emphasis": True,
                "start_scale": 1.0,
                "end_scale": zoom,
                "motion_curve": "hold" if jump else "ease_out",
                "motion_frames": None if jump else PUNCH_FRAMES,
                "easing": "easing.spring" if jump else "easing.bezier",
                "focus_x": 0.5,
                "focus_y": focus_y,
                "opening": bool(opening["weak"] and row["index"] == opening["index"]),
            },
        ))
        last = row["start"]
    return graphics + added, {"status": "placed", "added": len(added), "opening": opening, "focus_y": focus_y, "zoom": zoom}


def entity_agent(graphics, story, chosen, choice_made, product_note=""):
    """Call out a spoken number, place, or product. The on-screen text is copied from the line."""
    if not choice_made:
        return graphics, {"status": "waiting", "numbers": 0, "places": 0, "products": 0}
    number_pattern = re.compile(r"\d[\d,]*(?:\.\d+)?%?")
    place_pattern = re.compile(r"\bin\s+([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)\b")
    counts = {"numbers": 0, "places": 0, "products": 0}

    def covered(start, end, entity):
        return any(
            (getattr(graphic, "parameters", None) or {}).get("entity") == entity
            and graphic.start < end and graphic.end > start
            for graphic in graphics
        )

    for row in story.get("lines") or []:
        cursor = row["start"]
        if any(getattr(graphic, "template_id", "") == "source_reframe" and abs(float(graphic.start) - cursor) < GAP_SECONDS for graphic in graphics):
            cursor += GAP_SECONDS
        if _allowed(chosen, choice_made, "data_callouts"):
            match = number_pattern.search(row["text"])
            if match and cursor + 0.8 <= row["end"] + 0.4 and not covered(row["start"], row["end"], "number"):
                token = match.group(0)
                graphics.append(_graphic(
                    f"entity_num_{counts['numbers']}_{int(cursor * 100)}",
                    cursor,
                    min(row["end"], cursor + 1.4),
                    "kinetic_typography",
                    token,
                    {"editorial_generated": True, "headline": token, "entity": "number", "title_style": "bold_pop"},
                ))
                counts["numbers"] += 1
                cursor += 0.7
        if _allowed(chosen, choice_made, "location_maps"):
            place = place_pattern.search(row["text"])
            if place and not covered(row["start"], row["end"], "place"):
                name = place.group(1)
                graphics.append(_graphic(
                    f"entity_place_{counts['places']}_{int(cursor * 100)}",
                    cursor,
                    min(row["end"], cursor + 1.4),
                    "kinetic_typography",
                    name,
                    {"editorial_generated": True, "headline": name, "entity": "place", "retrieval_query": f"aerial map of {name}"},
                ))
                counts["places"] += 1
                cursor += 0.7
        if _allowed(chosen, choice_made, "product_swap") and product_note and product_note.casefold() in row["text"].casefold():
            if not covered(row["start"], row["end"], ("youtube_insert", "split_screen_vertical", "kinetic_typography")):
                graphics.append(_graphic(
                    f"entity_product_{counts['products']}",
                    row["start"],
                    min(row["end"], row["start"] + 2.0),
                    "kinetic_typography",
                    product_note,
                    {"editorial_generated": True, "headline": product_note, "entity": "product", "retrieval_query": f"hand holding {product_note}"},
                ))
                counts["products"] += 1
    counts["status"] = "placed"
    return graphics, counts


def picture_plan(state) -> str:
    """Story reads the whole talk. Caption names one board per line."""
    plan = str(getattr(getattr(state, "settings", None), "picture_plan", "") or "story").strip().lower()
    return plan if plan in ("story", "caption") else "story"


def _clip(value, limit: int = 80) -> str:
    return " ".join(str(value or "").split())[:limit]


def storyline_document(plan: str, story: str, why: str, beats: list, align: bool = False) -> dict:
    """The plan the editor can read: one story, why that order, and one reason per line."""
    from app.services.tactile_explainer import BOARD_KINDS

    rows = []
    for index, beat in enumerate(beats or []):
        beat = beat or {}
        kind = str(beat.get("kind") or "").strip().lower()
        characters = _clip(beat.get("characters"))
        action = _clip(beat.get("action"))
        motion = _clip(beat.get("motion"), 160)
        label = _clip(beat.get("label") or beat.get("words"))
        left = _clip(beat.get("left"))
        right = _clip(beat.get("right"))
        copied = bool(characters or action or label or left or right)
        show = beat.get("show")
        if isinstance(show, str):
            show = show.strip().lower() not in {"false", "no", "0", ""}
        if show is None:
            show = kind not in {"", "speaker"} or copied
        show = bool(show)
        if not show:
            kind = "speaker"
        elif kind not in BOARD_KINDS or kind == "speaker":
            kind = "picture"
        reason = _clip(beat.get("reason"), 280)
        if not reason:
            reason = "Left on the speaker." if kind == "speaker" else "Named from this line."
        from app.services.scene_beats import clean_rows, scene_rows

        incoming = beat.get("rows")
        people = clean_rows(incoming) if isinstance(incoming, list) else scene_rows(characters, action, motion, beat.get("text") or "")
        rows.append({
            "index": index,
            "start": round(float(beat.get("start") or 0), 2),
            "end": round(float(beat.get("end") or 0), 2),
            "text": " ".join(str(beat.get("text") or "").split()),
            "show": show,
            "kind": kind,
            "characters": characters,
            "action": action,
            "motion": motion,
            "left": left,
            "right": right,
            "label": label,
            "reason": reason,
            "rows": people,
        })
    story_text = " ".join(str(story or "").split())[:400]
    cast = []
    if align:
        from app.services.scene_beats import follow_story

        cast = follow_story(story_text, rows)
    return {
        "plan": plan if plan in ("story", "caption") else "story",
        "story": story_text,
        "why": " ".join(str(why or "").split())[:400],
        "beats": rows,
        "cast": cast,
    }


def _story_clock() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _versions_from(previous) -> list:
    """Plans already stored. An older single story becomes the first plan."""
    if not isinstance(previous, dict):
        return []
    versions = []
    for item in previous.get("versions") or []:
        if isinstance(item, dict) and isinstance(item.get("beats"), list) and item.get("id"):
            versions.append(dict(item))
    if versions:
        return versions
    if isinstance(previous.get("beats"), list) and previous.get("beats"):
        return [{
            "id": str(previous.get("active") or "story-1"),
            "name": _clip(previous.get("name") or "Story 1", 60) or "Story 1",
            "saved_at": str(previous.get("saved_at") or ""),
            "plan": previous.get("plan") or "story",
            "story": previous.get("story") or "",
            "why": previous.get("why") or "",
            "beats": previous.get("beats") or [],
            "applied": bool(previous.get("applied")),
            "look": previous.get("look") or "",
            "look_label": previous.get("look_label") or "",
            "status": previous.get("status") or "",
            "error": previous.get("error") or "",
        }]
    return []


def _next_story_name(versions: list) -> str:
    numbers = []
    for item in versions:
        match = re.fullmatch(r"Story (\d+)", str(item.get("name") or ""))
        if match:
            numbers.append(int(match.group(1)))
    return f"Story {max(numbers, default=0) + 1}"


def _same_story(version: dict, document: dict, name: str) -> bool:
    return (
        (version.get("name") or "") == name
        and (version.get("story") or "") == (document.get("story") or "")
        and (version.get("why") or "") == (document.get("why") or "")
        and (version.get("beats") or []) == (document.get("beats") or [])
    )


def _applied_id(previous, versions: list) -> str:
    if isinstance(previous, dict) and previous.get("applied"):
        return str(previous.get("applied"))
    for item in versions:
        if item.get("applied"):
            return str(item.get("id"))
    return ""


def _mirror_story(versions: list, active_id: str, applied_id: str) -> dict:
    active = next(item for item in versions if item.get("id") == active_id)
    mirrored = []
    for item in versions:
        row = dict(item)
        row["applied"] = row.get("id") == applied_id and bool(applied_id)
        mirrored.append(row)
    return {
        "plan": active.get("plan") or "story",
        "story": active.get("story") or "",
        "why": active.get("why") or "",
        "beats": active.get("beats") or [],
        "name": active.get("name") or "",
        "active": active_id,
        "applied": applied_id if any(row.get("id") == applied_id for row in mirrored) else "",
        "versions": mirrored,
    }


def keep_plan(previous, document: dict, name: str = "", applied: bool = False, always_new: bool = False, look: str = "") -> dict:
    """Keep a named plan. The active plan is also the top-level story readers already use."""
    versions = _versions_from(previous)
    applied_id = _applied_id(previous, versions)
    label = _clip(name, 60)
    look_id = str(look or document.get("look") or "")
    from app.services.overlay_styles import look_label

    if not always_new and not label:
        for item in versions:
            if _same_story(item, document, item.get("name") or ""):
                if applied:
                    applied_id = item["id"]
                if look_id and not item.get("look"):
                    item["look"] = look_id
                    item["look_label"] = look_label(look_id)
                return _mirror_story(versions, item["id"], applied_id)
    if not label:
        label = _next_story_name(versions)
    if not always_new:
        for item in versions:
            if _same_story(item, document, label):
                if applied:
                    applied_id = item["id"]
                if look_id and not item.get("look"):
                    item["look"] = look_id
                    item["look_label"] = look_label(look_id)
                return _mirror_story(versions, item["id"], applied_id)
    version_id = uuid.uuid4().hex[:12]
    versions.append({
        "id": version_id,
        "name": label,
        "saved_at": _story_clock(),
        "plan": document.get("plan") or "story",
        "story": document.get("story") or "",
        "why": document.get("why") or "",
        "beats": document.get("beats") or [],
        "applied": False,
        "look": look_id,
        "look_label": look_label(look_id),
        "status": "",
        "error": "",
    })
    if applied:
        applied_id = version_id
    return _mirror_story(versions, version_id, applied_id)


def remember_storyline(state, document: dict) -> None:
    ingestion = dict(getattr(state, "ai_ingestion", None) or {})
    ingestion["storyline"] = document
    state.ai_ingestion = ingestion


def _story_look(state) -> str:
    """The look this video is using, or the look already stored on a scene."""
    from app.services.compare_tracks import selected_look

    look = selected_look(state)
    if look:
        return look
    compare = ((getattr(state, "ai_ingestion", None) or {}).get("compare") or {})
    for beat in compare.get("beats") or []:
        found = str((beat.get("online") or {}).get("look") or "").strip()
        if found:
            return found
    return ""


def _plain_error(text: str) -> str:
    """Keep the last-run error readable. A provider JSON body becomes its message."""
    raw = " ".join(str(text or "").split())
    if not raw:
        return ""
    message = ""
    marker = '"message":'
    if marker in raw:
        after = raw.split(marker, 1)[1].lstrip()
        if after.startswith('"'):
            message = after.split('"', 2)[1]
    if message:
        prefix = raw.split("HTTP", 1)[0].strip(" :")
        raw = f"{prefix}: {message}" if prefix else message
        if " | " in str(text):
            tail = " ".join(str(text).split(" | ", 1)[1].split())
            if tail:
                raw = f"{raw} {tail}"
    return raw[:280]


def _iso_epoch(value) -> float:
    text = str(value or "").strip()
    if not text:
        return 0.0
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0.0


def last_story_run(state) -> dict:
    """Look, whether the last run finished, and the error from that run."""
    from app.services.overlay_styles import look_label

    ingestion = dict(getattr(state, "ai_ingestion", None) or {})
    compare = dict(ingestion.get("compare") or {})
    making = int(compare.get("making") or 0)
    look = _story_look(state)
    job = {}
    try:
        from app.services.auto_jobs import status as job_status

        job = job_status(str(getattr(state, "id", "") or ""))
    except Exception:
        job = {}
    job_state = str(job.get("status") or "")
    if making or job_state in {"queued", "running"}:
        return {"look": look, "look_label": look_label(look), "status": "running", "error": ""}

    # Ignore stale auto_job.json from an earlier run when a newer Try Again / Compare run happened after it.
    compare_epoch = _iso_epoch(compare.get("built_at"))
    job_epoch = float(job.get("started_epoch") or 0)
    if compare_epoch and job_epoch and compare_epoch > job_epoch + 5:
        job = {}
        job_state = ""

    errors = []
    if job_state in {"failed", "interrupted"} and job.get("error"):
        errors.append(str(job.get("error")))
    for item in ingestion.get("errors") or []:
        if item:
            errors.append(str(item))
    summary = ingestion.get("summary") if isinstance(ingestion.get("summary"), dict) else {}
    reasons = ((summary.get("scorecard") or {}) if isinstance(summary.get("scorecard"), dict) else {}).get("reasons") or []
    outcome = str(summary.get("outcome") or job.get("outcome") or "")
    ai_status = str(ingestion.get("status") or "")
    needs_attention = (
        outcome == "needs_attention"
        or ai_status in {"needs_review", "needs_attention"}
        or job_state == "needs_attention"
    )
    if needs_attention:
        errors.extend(str(reason) for reason in reasons if reason)
        if job.get("error"):
            errors.append(str(job.get("error")))
        score_reasons = ((job.get("scorecard") or {}) if isinstance(job.get("scorecard"), dict) else {}).get("reasons") or []
        errors.extend(str(reason) for reason in score_reasons if reason)
    missed = []
    for beat in compare.get("beats") or []:
        online = beat.get("online") or {}
        if not online.get("show"):
            continue
        if online.get("media_path") or online.get("move_path") or online.get("media_url") or online.get("move_url"):
            continue
        note = " ".join(str(online.get("note") or "").split())
        if note and note not in missed:
            missed.append(note)
    errors.extend(missed[:3])
    clean = []
    seen = set()
    for item in errors:
        text = _plain_error(" ".join(str(item).split()))
        if not text:
            continue
        # Deduplicate repeated sentence clauses across scenes (e.g. identical provider limit notices).
        clauses = []
        for sentence in text.split(". "):
            part = sentence.strip().rstrip(".")
            if not part:
                continue
            key = part.lower()
            if key not in seen:
                seen.add(key)
                clauses.append(part + ".")
        if clauses:
            clean.append(" ".join(clauses))
    error = " ".join(clean)[:500]
    if job_state in {"failed", "interrupted"}:
        status = "failed"
    elif needs_attention or error:
        status = "needs_attention"
    elif ai_status == "completed_with_gaps" or outcome in {"complete_with_gaps", "completed_with_gaps"}:
        status = "gaps"
    else:
        status = "complete"
    return {"look": look, "look_label": look_label(look), "status": status, "error": error}


def stamp_story_run(state, status: str = "") -> dict:
    """Write the look, finish state, and last error onto the story now open."""
    from app.services.overlay_styles import look_label

    previous = (getattr(state, "ai_ingestion", None) or {}).get("storyline")
    if not isinstance(previous, dict) or not previous.get("versions"):
        return previous if isinstance(previous, dict) else {}
    versions = _versions_from(previous)
    active = str(previous.get("active") or "")
    report = last_story_run(state)
    stamped = []
    for item in versions:
        row = dict(item)
        if row.get("id") == active:
            look = str(row.get("look") or report.get("look") or "")
            row["look"] = look
            row["look_label"] = look_label(look)
            row["status"] = status or report.get("status") or ""
            row["error"] = "" if row["status"] == "running" else str(report.get("error") or "")
        stamped.append(row)
    full = _mirror_story(stamped, active or stamped[0]["id"], _applied_id(previous, stamped))
    remember_storyline(state, full)
    return full


def fill_story_run(state):
    """Show look, finish state, and last error on saved stories, including older ones."""
    from app.services.overlay_styles import look_label

    ingestion = dict(getattr(state, "ai_ingestion", None) or {})
    story = dict(ingestion.get("storyline") or {})
    versions = [dict(item) for item in (story.get("versions") or []) if isinstance(item, dict)]
    if not versions:
        return state
    report = last_story_run(state)
    active = str(story.get("active") or "")
    filled = []
    for item in versions:
        row = dict(item)
        look = str(row.get("look") or "")
        if not look and (row.get("id") == active or len(versions) == 1):
            look = str(report.get("look") or "")
        row["look"] = look
        row["look_label"] = look_label(look) or str(row.get("look_label") or "")
        if row.get("id") == active:
            row["status"] = str(report.get("status") or row.get("status") or "")
            row["error"] = "" if row["status"] == "running" else str(report.get("error") or row.get("error") or "")
        else:
            row["status"] = str(row.get("status") or "")
            row["error"] = str(row.get("error") or "")
        filled.append(row)
    story["versions"] = filled
    ingestion["storyline"] = story
    state.ai_ingestion = ingestion
    return state


def carry_storyline(fresh: dict, previous) -> dict:
    """Keep a story the project already saved when a later save does not send one."""
    stored = previous.get("storyline") if isinstance(previous, dict) else None
    fresh = dict(fresh or {})
    if stored and "storyline" not in fresh:
        fresh["storyline"] = stored
    incoming = fresh.get("storyline") if "storyline" in fresh else None
    if stored and isinstance(stored, dict) and stored.get("versions"):
        if not isinstance(incoming, dict) or not incoming.get("versions"):
            fresh["storyline"] = stored
    previous_compare = previous.get("compare") if isinstance(previous, dict) else None
    if previous_compare and not fresh.get("compare"):
        fresh["compare"] = previous_compare
    if isinstance(previous_compare, dict) and previous_compare.get("making"):
        fresh["compare"] = previous_compare
    return fresh


def store_story(state, story: str, why: str, beats: list, apply_pictures: bool = False, name: str = ""):
    """Write a named plan onto the project. Pictures change only when the editor applies them."""
    document = storyline_document(picture_plan(state), story, why, beats)
    previous = (getattr(state, "ai_ingestion", None) or {}).get("storyline") if isinstance(getattr(state, "ai_ingestion", None), dict) else None
    from app.services.compare_tracks import selected_look

    full = keep_plan(previous, document, name=name, applied=apply_pictures, look=selected_look(state))
    remember_storyline(state, full)
    stamp_story_run(state)
    count = 0
    if apply_pictures:
        graphics, count = place_storyline(list(getattr(state, "graphics", None) or []), full, state)
        state.graphics = graphics
    return full, count


def drop_story(state, version_id: str) -> dict:
    """Remove one saved story. The other stories stay. Pictures already made stay until they are deleted."""
    previous = (getattr(state, "ai_ingestion", None) or {}).get("storyline") if isinstance(getattr(state, "ai_ingestion", None), dict) else None
    versions = _versions_from(previous)
    kept = [item for item in versions if item.get("id") != version_id]
    if len(kept) == len(versions):
        raise ValueError("That story is not on this project.")
    applied = _applied_id(previous, versions)
    if applied == version_id:
        applied = ""
    if not kept:
        empty = {
            "plan": (previous or {}).get("plan") or "story",
            "story": "",
            "why": "",
            "beats": [],
            "name": "",
            "active": "",
            "applied": "",
            "versions": [],
        }
        remember_storyline(state, empty)
        return empty
    active = str((previous or {}).get("active") or "")
    if active not in {item.get("id") for item in kept}:
        active = kept[0]["id"]
    full = _mirror_story(kept, active, applied)
    remember_storyline(state, full)
    return full


def focus_story(state, version_id: str, apply_pictures: bool = False):
    """Open a saved plan, or put that plan's pictures on the video."""
    previous = (getattr(state, "ai_ingestion", None) or {}).get("storyline") if isinstance(getattr(state, "ai_ingestion", None), dict) else None
    versions = _versions_from(previous)
    chosen = next((item for item in versions if item.get("id") == version_id), None)
    if not chosen:
        raise ValueError("That story is not on this project.")
    applied_id = version_id if apply_pictures else _applied_id(previous, versions)
    full = _mirror_story(versions, version_id, applied_id)
    remember_storyline(state, full)
    count = 0
    if apply_pictures:
        graphics, count = place_storyline(list(getattr(state, "graphics", None) or []), full, state)
        state.graphics = graphics
    return full, count


def beats_from_lines(lines: list, boards: dict) -> list:
    rows = []
    for index, line in enumerate(lines or []):
        board = (boards or {}).get(index) or {}
        rows.append({
            "start": line.get("start"),
            "end": line.get("end"),
            "text": line.get("text"),
            "show": board.get("show", board.get("kind") not in (None, "", "speaker")),
            "kind": board.get("kind") or "speaker",
            "characters": board.get("characters") or "",
            "action": board.get("action") or "",
            "motion": board.get("motion") or "",
            "left": board.get("left") or "",
            "right": board.get("right") or "",
            "label": board.get("label") or "",
            "reason": board.get("reason") or "",
        })
    return rows


def place_storyline(graphics, document: dict, state=None):
    """Ask the picture models for each shown line. A miss, or a speaker line, stays on the person."""
    from app.services.look_models import generate_paper_cut
    from app.services.overlay_styles import _RETIRED, _hits, _occupied

    def _same_chart(graphic) -> bool:
        if getattr(graphic, "template_id", "") != "look_effect":
            return False
        effect = (getattr(graphic, "parameters", None) or {}).get("effect")
        from app.services.overlay_styles import look_overlay_ids
        return effect in look_overlay_ids() or effect in _RETIRED

    kept = [graphic for graphic in (graphics or []) if not _same_chart(graphic)]
    spans = _occupied(kept)
    placed = []
    last_end = -1.0
    plan = document.get("plan") or "story"
    for beat in document.get("beats") or []:
        if beat.get("kind") == "speaker" or beat.get("show") is False or not beat.get("text"):
            continue
        start = float(beat.get("start") or 0)
        if start < last_end:
            start = last_end
        end = min(float(beat.get("end") or start), start + 3.2)
        if end - start < 0.8:
            end = start + 1.2
        later = next((float(row.get("start") or 0) for row in (document.get("beats") or []) if float(row.get("start") or 0) > float(beat.get("start") or 0) and row.get("kind") != "speaker" and row.get("show") is not False), None)
        if later is not None:
            end = min(end, later)
        if start >= float(beat.get("end") or end) - 0.2:
            continue
        if _hits(start, end, spans):
            continue
        index = int(beat.get("index") or 0)
        subject = beat.get("characters") or beat.get("label") or ""
        action = beat.get("action") or ""
        project_id = str(getattr(state, "id", "") or "preview")
        from app.core.config import settings
        dest = settings.projects_dir / project_id / "assets" / f"paper_{index}"
        from app.services.compare_tracks import selected_look
        from app.services.overlay_styles import look_primary

        look = selected_look(state) if state is not None else "paper_cut"
        made = generate_paper_cut(subject, action, dest, {"look": look or "paper_cut", "spoken": beat.get("text") or ""})
        if not made or not made.get("still"):
            continue
        from app.services.compare_tracks import _publish_pair
        flat, move_path, move_url = _publish_pair(made, dest.parent, f"paper_{index}", project_id)
        media_url = f"/api/media/{project_id}/asset/{flat.name}"
        graphic = _graphic(
            f"paper_cut_{len(placed)}_{int(start * 100)}",
            start,
            end,
            "look_effect",
            subject or "picture",
            {
                "editorial_generated": True,
                "effect": look_primary(look) or "paper_purple",
                "look_overlay": True,
                "subject": subject or "picture",
                "characters": beat.get("characters") or "",
                "action": action,
                "motion": beat.get("motion") or "",
                "label": beat.get("label") or "",
                "reason": beat.get("reason") or "",
                "line": beat.get("text") or "",
                "media_path": str(flat),
                "media_url": media_url,
                "move_path": move_path,
                "move_url": move_url,
                "still_model": made.get("model") or "",
                "move_model": made.get("move_model") or "",
                "prompt": made.get("prompt") or "",
                "scene_start": round(start, 2),
                "scene_end": round(end, 2),
                "motion_curve": "ease_out",
                "picture_plan": plan,
            },
        )
        graphic.media_url = media_url
        graphic.media_type = "video" if made.get("move") else "image"
        placed.append(graphic)
        last_end = end
        spans.append((start, end))
    return kept + placed, len(placed)


def _caption_lines(state) -> list:
    rows = []
    for caption in getattr(state, "captions", None) or []:
        text = str(getattr(caption, "translated_text", "") or getattr(caption, "text", "") or "").strip()
        text = " ".join(text.split())
        if not text:
            continue
        rows.append({
            "text": text,
            "start": float(getattr(caption, "start", 0) or 0),
            "end": float(getattr(caption, "end", 0) or 0),
        })
    return rows


def _active_story_version(previous) -> dict | None:
    versions = _versions_from(previous)
    if not versions:
        return None
    active_id = str(previous.get("active") or "") if isinstance(previous, dict) else ""
    return next((item for item in versions if item.get("id") == active_id), versions[-1])


def _current_scene_lines(state) -> list:
    """Return the user's current merged/divided scene lines if available, else original captions."""
    ingestion = getattr(state, "ai_ingestion", None) if isinstance(getattr(state, "ai_ingestion", None), dict) else {}
    compare = ingestion.get("compare") if isinstance(ingestion.get("compare"), dict) else {}
    beats = compare.get("beats") if isinstance(compare.get("beats"), list) else []
    if not beats:
        storyline = ingestion.get("storyline") if isinstance(ingestion.get("storyline"), dict) else {}
        active = _active_story_version(storyline)
        beats = (active.get("beats") if isinstance(active, dict) else None) or storyline.get("beats") or []
    rows = []
    for beat in beats:
        if not isinstance(beat, dict):
            continue
        text = " ".join(str(beat.get("text") or "").split())
        if not text:
            continue
        rows.append({
            "index": len(rows),
            "start": float(beat.get("start") or 0),
            "end": float(beat.get("end") or 0),
            "text": text,
        })
    return rows if rows else _caption_lines(state)


def refresh_storyline(state, scenes: bool = True, guidance: str = "", keep_cuts: bool = False):
    """Ask the selected model for a better story using the selected look and prior critique, then make each scene."""
    from app.services.compare_tracks import make_cast_anchors, place_made_scenes, produce_scenes, selected_look, store_readings
    from app.services.tactile_explainer import boards_from_model, critique_story, story_plan

    plan = picture_plan(state)
    lines = _current_scene_lines(state) if keep_cuts else _caption_lines(state)
    ingestion = getattr(state, "ai_ingestion", None) if isinstance(getattr(state, "ai_ingestion", None), dict) else {}
    previous = ingestion.get("storyline")
    compare_doc = ingestion.get("compare") if isinstance(ingestion.get("compare"), dict) else None
    look = selected_look(state)
    prev_version = _active_story_version(previous)
    critique = critique_story(prev_version, compare_doc, look=look) if prev_version or compare_doc else {"summary": ""}
    if plan == "story":
        try:
            planned = story_plan(
                lines,
                look=look,
                previous=prev_version,
                critique=critique.get("summary") or "",
                guidance=str(guidance or "").strip(),
                retry=True,
            )
        except TypeError:
            planned = story_plan(lines)
    else:
        planned = {
            "story": "",
            "why": "Each caption was planned on its own.",
            "boards": boards_from_model([{"text": line["text"]} for line in lines]),
        }
    boards = planned.get("boards") or {}
    document = storyline_document(plan, planned.get("story"), planned.get("why"), beats_from_lines(lines, boards), align=True)
    full = keep_plan(previous, document, applied=False, always_new=True, look=look)
    remember_storyline(state, full)
    stamp_story_run(state, status="running")
    if planned.get("cast") or planned.get("note"):
        boards = dict(boards) if isinstance(boards, dict) else {}
        if planned.get("cast"):
            boards["_cast"] = planned.get("cast")
        if planned.get("note"):
            boards["_note"] = planned.get("note")
    store_readings(state, planned.get("story") or "", planned.get("why") or "", boards, save_version=False, lines=lines if keep_cuts else None)
    if scenes:
        make_cast_anchors(state)
        produce_scenes(state)
        place_made_scenes(state)
    return full


def _drop_painted(graphics):
    """Remove a code-drawn chart. A picture that already has a file stays until Compare places another."""
    from app.services.overlay_styles import _RETIRED

    kept = []
    for graphic in graphics or []:
        if getattr(graphic, "template_id", "") != "look_effect":
            kept.append(graphic)
            continue
        params = getattr(graphic, "parameters", None) or {}
        effect = params.get("effect")
        from app.services.overlay_styles import look_overlay_ids
        if effect in _RETIRED or (effect in look_overlay_ids() and not params.get("media_path")):
            continue
        kept.append(graphic)
    return kept


def paper_purple_agent(state, graphics, story, chosen, choice_made, claims=None):
    """Save both readings, then make a still and an animation for each scene."""
    from app.services.overlay_styles import look_from_styles

    if not choice_made or not look_from_styles(chosen):
        return list(graphics or []), {"status": "off", "scenes": 0, "badges": 0, "cast_scenes": 0}
    from app.services.tactile_explainer import boards_from_model, spoken_sentence, story_plan
    plan = picture_plan(state)
    moments = list(claims or [])
    if not moments:
        for row in story.get("lines") or []:
            if not row.get("draw") or not row.get("subject"):
                continue
            text = " ".join(part for part in (row.get("subject"), row.get("extra")) if part)
            moments.append({
                "start": float(row["start"]),
                "end": float(row["end"]),
                "text": text,
                "arc": bool(row.get("arc")),
                "anticipation": bool(row.get("anticipation")),
            })
    seen = set()
    pending = []
    for moment in moments:
        anchor = str(moment.get("text") or "").strip()
        text = spoken_sentence(
            getattr(state, "captions", None),
            float(moment.get("start") or 0),
            float(moment.get("end") or 0),
            anchor,
        )
        key = text.lower()
        if not text or key in seen:
            continue
        seen.add(key)
        pending.append({"moment": moment, "text": text})
    from app.services.compare_tracks import place_made_scenes, produce_scenes, selected_look, store_readings

    look = selected_look(state) or look_from_styles(chosen) or ""
    if plan == "story":
        lines = _caption_lines(state)
        try:
            planned = story_plan(lines, look=look)
        except TypeError:
            planned = story_plan(lines)
    else:
        lines = [{"text": item["text"], "start": item["moment"].get("start"), "end": item["moment"].get("end")} for item in pending]
        planned = {
            "story": "",
            "why": "Each caption was planned on its own.",
            "boards": boards_from_model([{"text": item["text"]} for item in pending]),
        }
    boards = planned.get("boards") or {}
    document = storyline_document(plan, planned.get("story"), planned.get("why"), beats_from_lines(lines, boards), align=True)
    previous = (getattr(state, "ai_ingestion", None) or {}).get("storyline") if isinstance(getattr(state, "ai_ingestion", None), dict) else None
    full = keep_plan(previous, document, applied=False, always_new=True, look=look)
    remember_storyline(state, full)
    stamp_story_run(state, status="running")
    if planned.get("cast") or planned.get("note"):
        boards = dict(boards) if isinstance(boards, dict) else {}
        if planned.get("cast"):
            boards["_cast"] = planned.get("cast")
        if planned.get("note"):
            boards["_note"] = planned.get("note")
    store_readings(state, planned.get("story") or "", planned.get("why") or "", boards, save_version=False)
    produce_scenes(state)
    state.graphics = _drop_painted(graphics)
    placed = place_made_scenes(state)
    return list(getattr(state, "graphics", None) or []), {"status": plan, "scenes": placed, "badges": 0, "cast_scenes": placed}


def motion_agent(graphics):
    """Stamp one ease. A punch settles in 12 frames. Type pops in 8. Paper steps at 12 fps."""
    from app.services.overlay_styles import PAPER_STEP_FPS, PUNCH_FRAMES, PUNCH_SCALE, TYPE_FRAMES, TYPE_SCALE
    blends = {"confetti": "screen", "fog": "screen", "light_leak": "screen", "storm": "screen", "glitch": "screen", "paper": "multiply", "film": "multiply", "paper_craft": "multiply", "scrapbook": "multiply"}
    stepped = 0
    for graphic in graphics:
        params = getattr(graphic, "parameters", None)
        if not isinstance(params, dict):
            continue
        effect = params.get("effect")
        if graphic.template_id == "source_reframe" and params.get("motion_curve") != "hold":
            params["start_scale"] = 1.0
            params["end_scale"] = min(PUNCH_SCALE, max(1.0, float(params.get("end_scale") or PUNCH_SCALE)))
            params["motion_curve"] = "ease_out"
            params["motion_frames"] = PUNCH_FRAMES
            params["easing"] = params.get("easing") or "easing.bezier"
        if graphic.template_id == "kinetic_typography" and not params.get("motion_frames"):
            params["motion_curve"] = "ease_out"
            params["motion_frames"] = TYPE_FRAMES
            params["type_scale"] = TYPE_SCALE
        if effect in blends:
            params["blend"] = blends[effect]
        if effect in ("paper_craft", "scrapbook"):
            params["fps_step"] = PAPER_STEP_FPS
            stepped += 1
        if effect == "glitch":
            graphic.end = min(graphic.end, graphic.start + 0.12)
        from app.services.motion_card import stamp_motion
        stamp_motion(graphic)
    return {"stepped": stepped}


def _overlaps(item, other) -> bool:
    return float(item.start) < float(other.end) and float(item.end) > float(other.start)


def interrupt_agent(graphics, story, chosen, choice_made):
    """Remove a look that sits only in a pause. A gap is not filled with another chart."""
    captions = story.get("lines") or []
    dropped = []
    kept = []
    for graphic in graphics:
        effect = (getattr(graphic, "parameters", None) or {}).get("effect")
        spoken = any(_overlaps(graphic, SimpleLine(row["start"], row["end"])) for row in captions)
        if getattr(graphic, "template_id", "") == "look_effect" and captions and not spoken:
            dropped.append({"id": graphic.id, "effect": effect, "reason": "pause"})
            continue
        kept.append(graphic)
    if not choice_made:
        return kept, {"status": "waiting", "dropped": dropped, "added": 0}
    return kept, {"status": "placed", "dropped": dropped, "added": 0}


class SimpleLine:
    def __init__(self, start, end):
        self.start = start
        self.end = end


def silence_spans(captions, threshold: float = 0.6):
    """Gaps between spoken lines. The words themselves are not part of the gap."""
    ordered = sorted((caption for caption in captions or [] if float(getattr(caption, "end", 0)) > float(getattr(caption, "start", 0))), key=lambda caption: float(caption.start))
    spans = []
    for left, right in zip(ordered, ordered[1:]):
        gap = float(right.start) - float(left.end)
        if gap > threshold:
            spans.append({"start": round(float(left.end), 3), "end": round(float(right.start), 3), "gap": round(gap, 3)})
    return spans


def _map_time(moment: float, spans, keep: float) -> float:
    removed = 0.0
    for span in spans:
        cut = max(0.0, span["gap"] - keep)
        if moment >= span["end"]:
            removed += cut
            continue
        if moment > span["start"]:
            return round(span["start"] + min(moment - span["start"], keep) - removed, 3)
        break
    return round(moment - removed, 3)


def apply_pause_tighten(captions, graphics, threshold: float = 0.6, keep: float = 0.12):
    """Close pauses longer than the threshold. Spoken words keep their order and their text."""
    spans = silence_spans(captions, threshold)
    if not spans:
        return spans
    for caption in captions or []:
        caption.start = _map_time(float(caption.start), spans, keep)
        caption.end = max(caption.start + 0.2, _map_time(float(caption.end), spans, keep))
        for word in getattr(caption, "words", None) or []:
            if hasattr(word, "start"):
                word.start = _map_time(float(word.start), spans, keep)
                word.end = max(word.start + 0.05, _map_time(float(word.end), spans, keep))
    survivors = []
    for graphic in graphics or []:
        start = _map_time(float(graphic.start), spans, keep)
        end = _map_time(float(graphic.end), spans, keep)
        if end - start < 0.2:
            continue
        graphic.start = start
        graphic.end = end
        survivors.append(graphic)
    if isinstance(graphics, list):
        graphics[:] = survivors
    return spans


def stock_vfx_agent(graphics):
    """Point a finish at its clip. A missing clip leaves the speaker."""
    from app.services.overlay_styles import finish_file, finish_url
    marked = 0
    for graphic in graphics:
        params = getattr(graphic, "parameters", None)
        if not isinstance(params, dict):
            continue
        effect = params.get("effect")
        path = finish_file(str(effect or ""))
        if not path:
            continue
        params["clip"] = path
        params["clip_url"] = finish_url(str(effect))
        params.pop("vfx_source", None)
        marked += 1
    return {"marked": marked, "fallback": "clip"}


def sound_agent(state, graphics, chosen, choice_made):
    """Map a hit to a visible entrance. Skip the mix when sound design is off."""
    from app.services.overlay_styles import mark_sound_hits
    if choice_made and "sfx" not in (chosen or []):
        return {"status": "off"}
    mark_sound_hits(graphics, list(chosen or []) or ["sfx"], True)
    project_id = getattr(state, "id", None)
    if not project_id:
        return {"status": "marked", "rendered": False}
    from app.services.automatic_sfx import prepare_sfx
    duration = float(getattr(state, "duration_seconds", 0) or 0)
    if duration < 1 and graphics:
        duration = max(float(graphic.end) for graphic in graphics)
    prepare_sfx(project_id, graphics, max(duration, 1.0))
    return {"status": "mixed", "lead_ms": 40, "voice_lufs": -14, "under_db": [6, 12]}


def platform_agent(state):
    """Sit captions above the platform UI band. Do not print a live badge."""
    moved = 0
    for caption in getattr(state, "captions", None) or []:
        if float(getattr(caption, "pos_y", 0.82) or 0.82) >= 0.80:
            caption.pos_y = 0.76
            moved += 1
    return {"caption_band": 0.76, "captions_moved": moved, "live_badge": "omitted"}


def _spoken_text(captions) -> str:
    parts = []
    for caption in captions or []:
        parts.append(str(getattr(caption, "translated_text", None) or getattr(caption, "text", "") or ""))
    return " ".join(" ".join(parts).split())


def _words_from_speech(text, spoken: str) -> str:
    """A card may show a phrase only when the caption already said it."""
    cleaned = " ".join(str(text or "").split())
    if not cleaned or cleaned.lower() not in spoken.lower():
        return ""
    return cleaned


def _media_file(value) -> str:
    path = Path(str(value or ""))
    if path.is_file():
        return str(path)
    return ""


def _compare_motion(state, start: float, end: float) -> dict:
    """The motion card written from the cloud story for this spoken span."""
    document = (getattr(state, "ai_ingestion", None) or {}).get("compare") if isinstance(getattr(state, "ai_ingestion", None), dict) else None
    if not isinstance(document, dict):
        return {}
    for beat in document.get("beats") or []:
        online = beat.get("online") or {}
        card = online.get("motion_card")
        if not isinstance(card, dict) or card.get("enter") not in {"rise", "settle", "cut"}:
            continue
        opening = float(beat.get("start") or 0)
        closing = float(beat.get("end") or opening)
        if opening < end and closing > start:
            return card
    return {}


def remotion_composition(state, graphics, story, pack: str) -> dict:
    """The edit Remotion may draw. Words come from the captions. Sound is not included."""
    captions = list(getattr(state, "captions", None) or [])
    spoken = _spoken_text(captions)
    duration = float(getattr(state, "duration_seconds", 0) or 0)
    if duration < 1 and graphics:
        duration = max(float(graphic.end) for graphic in graphics)
    if duration < 1 and captions:
        duration = max(float(getattr(caption, "end", 0) or 0) for caption in captions)
    duration = max(duration, 1.0)
    spine = {}
    for key, value in (story.get("spine") or {}).items():
        spine[key] = _words_from_speech(value, spoken)
    rows = []
    for caption in captions:
        text = _words_from_speech(getattr(caption, "translated_text", None) or getattr(caption, "text", ""), spoken)
        if not text:
            continue
        start = float(getattr(caption, "start", 0) or 0)
        end = float(getattr(caption, "end", start) or start)
        rows.append({
            "text": text,
            "startMs": int(round(start * 1000)),
            "endMs": int(round(max(end, start + 0.2) * 1000)),
            "timestampMs": int(round(start * 1000)),
            "confidence": None,
        })
    tracks = []
    for graphic in graphics:
        params = getattr(graphic, "parameters", None) or {}
        from app.services.motion_card import stamp_motion
        cloud = _compare_motion(state, float(graphic.start), float(graphic.end))
        if cloud and isinstance(params, dict):
            params["motion"] = cloud
        motion = stamp_motion(graphic)
        tracks.append({
            "id": getattr(graphic, "id", ""),
            "template": getattr(graphic, "template_id", ""),
            "from": int(round(float(graphic.start) * 30)),
            "durationInFrames": max(1, int(round((float(graphic.end) - float(graphic.start)) * 30))),
            "effect": params.get("effect", ""),
            "title": _words_from_speech(getattr(graphic, "title", ""), spoken),
            "easing": params.get("easing", ""),
            "blend": params.get("blend", ""),
            "vfx": params.get("vfx_prefer", ""),
            "endScale": params.get("end_scale") or motion.get("scale", [1, 1.06])[1],
            "media": _media_file(params.get("media_path") or params.get("clip") or ""),
            "move": _media_file(params.get("move_path") or ""),
            "motion": motion,
        })
    return {
        "fps": 30,
        "width": 1080,
        "height": 1920,
        "durationInFrames": int(round(duration * 30)),
        "stylePack": pack,
        "source": _media_file(getattr(state, "source_media_path", "")),
        "story": spine,
        "captions": rows,
        "tracks": tracks,
    }


def acceptance(graphics, story) -> dict:
    starts = sorted(float(graphic.start) for graphic in graphics)
    gaps = [round(b - a, 3) for a, b in zip(starts, starts[1:])]
    punch = [graphic for graphic in graphics if getattr(graphic, "template_id", "") == "source_reframe"]
    return {
        "overlay_count": len(graphics),
        "min_gap_seconds": min(gaps) if gaps else None,
        "gap_ok": all(gap >= GAP_SECONDS - 0.001 for gap in gaps) if gaps else True,
        "punch_count": len(punch),
        "punch_ok": len(punch) <= MAX_PUNCH_PER_30S,
        "hook": (story.get("spine") or {}).get("hook", ""),
        "viral_score": story.get("viral_score", 0),
        "live_badge": "omitted",
    }


def run_shortform_agents(state, graphics=None, chosen=None, choice_made=False, run_dir=None, paper_claims=None):
    """Run every short-form agent in order. A later agent may drop a beat. It may not invent words."""
    graphics = list(graphics if graphics is not None else getattr(state, "graphics", []) or [])
    chosen = list(chosen or [])
    domain = getattr(getattr(state, "settings", None), "domain_profile", None)
    pack = style_pack(domain)
    story = build_story(getattr(state, "captions", None) or [])
    captions = caption_agent(state, chosen, choice_made)
    graphics, emphasis = emphasis_agent(state, graphics, story, chosen, choice_made)
    product_note = str(getattr(getattr(state, "settings", None), "overlay_product_note", "") or "")
    graphics, entities = entity_agent(graphics, story, chosen, choice_made, product_note)
    relevance_drops = []
    density_drops = []
    interrupts = {"status": "waiting", "dropped": [], "added": 0}
    if choice_made:
        graphics, relevance_drops = relevance_agent(graphics, getattr(state, "captions", None) or [], story)
        graphics, interrupts = interrupt_agent(graphics, story, chosen, choice_made)
        graphics, density_drops = density_agent(graphics)
    else:
        graphics, interrupts = interrupt_agent(graphics, story, chosen, False)
    graphics, paper = paper_purple_agent(state, graphics, story, chosen, choice_made, paper_claims)
    motion = motion_agent(graphics)
    stock = stock_vfx_agent(graphics)
    sound = sound_agent(state, graphics, chosen, choice_made)
    platform = platform_agent(state)
    settings = getattr(state, "settings", None)
    try:
        threshold = float(getattr(settings, "pause_threshold", 0.6) or 0.6)
    except (TypeError, ValueError):
        threshold = 0.6
    pauses = silence_spans(getattr(state, "captions", None) or [], threshold)
    if getattr(settings, "tighten_pauses", False) and pauses:
        apply_pause_tighten(getattr(state, "captions", None) or [], graphics, threshold)
        pauses = {"tightened": True, "spans": pauses}
    else:
        pauses = {"tightened": False, "spans": pauses}
    for graphic in graphics:
        params = getattr(graphic, "parameters", None)
        if isinstance(params, dict):
            params["style_pack"] = pack
            params["safe_top"] = 0.12
            params["safe_bottom"] = 0.18
    composition = remotion_composition(state, graphics, story, pack)
    checks = acceptance(graphics, story)
    report = {
        "agents": [
            "story",
            "brief",
            "caption",
            "emphasis",
            "entity",
            "relevance",
            "interrupt",
            "density",
            "paper_purple",
            "motion",
            "stock_vfx",
            "sound",
            "platform",
            "remotion",
            "measure",
        ],
        "style_pack": pack,
        "story": story,
        "caption": captions,
        "emphasis": emphasis,
        "entity": entities,
        "relevance_dropped": relevance_drops,
        "interrupt": interrupts,
        "density_dropped": density_drops,
        "paper_purple": paper,
        "pauses": pauses,
        "motion": motion,
        "stock_vfx": stock,
        "sound": sound,
        "platform": platform,
        "remotion": {"fps": composition["fps"], "tracks": len(composition["tracks"])},
        "acceptance": checks,
        "chosen": chosen,
    }
    destination = None
    if run_dir is not None:
        destination = Path(run_dir)
        destination.mkdir(parents=True, exist_ok=True)
        (destination / "08_shortform_agents.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
        (destination / "remotion_composition.json").write_text(json.dumps(composition, ensure_ascii=False, indent=2))
        report["remotion"]["composition"] = str(destination / "remotion_composition.json")
    ingestion = dict(getattr(state, "ai_ingestion", None) or {})
    ingestion["shortform"] = {
        "style_pack": pack,
        "hook": (story.get("spine") or {}).get("hook", ""),
        "viral_score": story.get("viral_score", 0),
        "inferences": story.get("inferences") or [],
        "spine": story.get("spine") or {},
    }
    state.ai_ingestion = ingestion
    return graphics, report
