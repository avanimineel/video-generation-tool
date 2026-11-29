"""Paper purple scenes from the visual brief.

Each spoken beat gets the same brief the editorial pass uses: a subject, an
action, a setting, and the things that must be visible. The paper painter
draws that brief. A fixed list of props is not consulted. Weights are not
written here.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone

from app.core.config import settings


PAPER_OWNS_LINE = "Paper purple draws this line on the cream paper."


def claims_for_paper(decisions) -> list:
    """The pictures the planner already chose, which paper purple then draws itself."""
    claims = []
    for decision in decisions or []:
        if str(getattr(decision, "rationale", "") or "") != PAPER_OWNS_LINE:
            continue
        subject = _clip(getattr(decision, "anchor_phrase", ""), 80)
        if not subject:
            continue
        asset = getattr(decision, "asset", None)
        start = float(getattr(decision, "start_sec", 0) or 0)
        end = float(getattr(decision, "end_sec", 0) or 0)
        if end <= start:
            continue
        claims.append({
            "start": start,
            "end": end,
            "subject": subject,
            "action": _clip(getattr(asset, "required_action", ""), 80),
            "setting": _clip(getattr(asset, "required_environment", ""), 80),
        })
    return claims


def scenes_from_claims(claims) -> list:
    """One paper scene for each planned picture. The spoken anchor stays the subject."""
    scenes = []
    for claim in claims or []:
        subject = _clip(claim.get("subject"), 80)
        start = float(claim.get("start") or 0)
        end = float(claim.get("end") or 0)
        if not subject or end <= start:
            continue
        scenes.append({
            "start": start,
            "end": end,
            "subject": subject,
            "action": _clip(claim.get("action"), 80),
            "setting": _clip(claim.get("setting"), 80),
            "entities": [subject],
            "lines": [subject],
            "indexes": [],
            "claimed": True,
        })
    scenes.sort(key=lambda scene: (scene["start"], scene["end"]))
    return scenes


def ledger_path():
    return settings.projects_dir / "accepted_scene_cards.jsonl"


def load_accepted_cards(limit: int = 8) -> list:
    path = ledger_path()
    if not path.is_file():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    return rows[-limit:]


def groups_for(lines, beats) -> list:
    if beats:
        groups = []
        for beat in beats:
            wanted = set(beat.get("caption_indexes") or [])
            rows = [row for row in lines if row.get("index") in wanted]
            if rows:
                groups.append(rows)
        covered = {row.get("index") for group in groups for row in group}
        for row in lines:
            if row.get("index") not in covered:
                groups.append([row])
        groups.sort(key=lambda group: float(group[0]["start"]))
        return groups
    return [[row] for row in lines]


def _clip(value, limit: int) -> str:
    return " ".join(str(value or "").split())[:limit]


def sanitize_brief(raw) -> dict | None:
    """Keep the brief's own words. An empty brief draws nothing."""
    if not isinstance(raw, dict):
        return None
    entities = []
    for item in raw.get("entities") or []:
        name = _clip(item, 48)
        if name and name not in entities:
            entities.append(name)
        if len(entities) >= 4:
            break
    brief = {
        "subject": _clip(raw.get("subject"), 80),
        "action": _clip(raw.get("action"), 80),
        "setting": _clip(raw.get("setting"), 80),
        "entities": entities,
    }
    if not any(brief.values()):
        return None
    return brief


def scene_prompt(beats, examples) -> str:
    """Ask for the standard visual brief. The spoken lines stay quoted."""
    shown = []
    for example in examples[-4:]:
        spoken = " ".join(example.get("lines") or [])
        card = example.get("card") or {}
        shown.append("Spoken: " + spoken + "\n" + json.dumps({
            "id": "example",
            "subject": card.get("subject") or "",
            "action": card.get("action") or "",
            "setting": card.get("setting") or "",
            "entities": card.get("entities") or [],
        }, ensure_ascii=False))
    requests = [f"{beat['id']}. {beat['text']}" for beat in beats]
    return (
        "You write the visual brief for a paper-cut scene. "
        "You never rewrite, translate, or add words. "
        "subject is the one thing the line shows. action is what it does. "
        "setting is where it happens. Add a second entity only when the line names a second thing. "
        "Leave every field empty when the line shows nothing. "
        'Reply with JSON only: {"cards":[{"id":0,"subject":"","action":"","setting":"","entities":[]}]}\n\n'
        + ("\n\n".join(shown) + "\n\n" if shown else "")
        + "Beats:\n"
        + "\n".join(requests)
    )


def parse_scene_reply(text: str) -> list:
    match = re.search(r"\{.*\}", text or "", re.S)
    if not match:
        return []
    try:
        data = json.loads(match.group(0))
    except ValueError:
        return []
    raw_cards = data.get("cards") if isinstance(data, dict) else None
    if raw_cards is None and isinstance(data, dict) and any(key in data for key in ("subject", "action", "setting", "entities")):
        raw_cards = [data]
    if not isinstance(raw_cards, list):
        return []
    parsed = []
    for raw in raw_cards:
        if not isinstance(raw, dict):
            continue
        brief = sanitize_brief(raw)
        if brief is None:
            continue
        parsed.append({"id": raw.get("id"), "card": brief})
    return parsed


def usable_model_cards(parsed, allowed) -> dict:
    """Keep a model brief only for a beat that was actually asked."""
    found = {}
    allowed = {int(item) for item in allowed}
    for item in parsed or []:
        try:
            beat_id = int(item.get("id"))
        except (TypeError, ValueError):
            continue
        if beat_id not in allowed or beat_id in found:
            continue
        found[beat_id] = item["card"]
    return found


def _model_briefs(groups) -> dict:
    from app.services.local_story_models import _generate_qwen, models_enabled, qwen_dir

    if not models_enabled() or qwen_dir() is None:
        return {}
    beats = []
    for index, group in enumerate(groups):
        text = " ".join(row["text"] for row in group).strip()
        if len(text.split()) < 3:
            continue
        beats.append({"id": index, "text": text})
        if len(beats) >= 6:
            break
    if not beats:
        return {}
    try:
        from app.services.look_training import examples_for
        examples = load_accepted_cards(4) + examples_for("paper_cut")
        reply = _generate_qwen(qwen_dir(), scene_prompt(beats, examples), 480)
    except Exception:
        return {}
    return usable_model_cards(parse_scene_reply(reply), [beat["id"] for beat in beats])


def plan_paper_scenes(lines, beats=None, briefs=None) -> list:
    """One paper scene per beat that has a visual brief. A line with no brief stays off."""
    lines = list(lines or [])
    if not lines:
        return []
    groups = groups_for(lines, beats)
    found = briefs if briefs is not None else _model_briefs(groups)
    scenes = []
    for index, group in enumerate(groups):
        brief = found.get(index) if isinstance(found, dict) else None
        if not brief:
            continue
        scenes.append({
            "start": float(group[0]["start"]),
            "end": float(group[-1]["end"]),
            "subject": brief.get("subject") or "",
            "action": brief.get("action") or "",
            "setting": brief.get("setting") or "",
            "entities": list(brief.get("entities") or []),
            "lines": [row["text"] for row in group],
            "indexes": [row.get("index") for row in group],
        })
    return scenes


def accept_scene(lines, card, project_id: str = "") -> dict:
    """Keep a brief for the next video. The spoken lines are stored as said."""
    spoken = [" ".join(str(line or "").split()) for line in (lines or []) if str(line or "").strip()]
    if not spoken:
        raise ValueError("A kept scene needs the spoken lines.")
    cleaned = sanitize_brief(card or {})
    if cleaned is None:
        raise ValueError("This scene has no visual brief to draw.")
    row = {
        "lines": spoken,
        "card": cleaned,
        "project_id": project_id,
        "overlay": "paper_purple",
        "at": datetime.now(timezone.utc).isoformat(),
    }
    path = ledger_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    key = (tuple(spoken), json.dumps(cleaned, sort_keys=True))
    seen = set()
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                saved = json.loads(line)
            except ValueError:
                continue
            seen.add((tuple(saved.get("lines") or []), json.dumps(saved.get("card") or {}, sort_keys=True)))
    kept = False
    if key not in seen:
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        kept = True
    return {"kept": kept, "card": cleaned}
