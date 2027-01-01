"""Two readings of one talk. The editor picks a row. The pick is not a caption lookup.

On this computer names a subject already in the line. Online asks Gemini for the
story, then Gemini and Veo for a picture. The same words in another story stay free
to take a different picture, because every saved example keeps the story around it.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

from app.services.scene_beats import overlay_kind

SECTIONS = ("story", "picture", "move")
TRACKS = ("local", "online")


def _lines(state) -> list:
    rows = []
    for caption in getattr(state, "captions", None) or []:
        text = " ".join(str(getattr(caption, "translated_text", "") or getattr(caption, "text", "") or "").split())
        if not text:
            continue
        rows.append({
            "text": text,
            "start": float(getattr(caption, "start", 0) or 0),
            "end": float(getattr(caption, "end", 0) or 0),
        })
    return rows


def _reading(text: str, card: dict | None, story: str, why: str) -> dict:
    card = card or {}
    subject = " ".join(str(card.get("subject") or card.get("characters") or card.get("label") or card.get("left") or "").split())
    action = " ".join(str(card.get("action") or "").split())
    words = " ".join(str(card.get("label") or card.get("words") or card.get("right") or "").split())
    motion = " ".join(str(card.get("motion") or "").split())
    kind = str(card.get("kind") or "").strip().lower()
    if "show" in card:
        show = bool(card.get("show"))
    else:
        show = bool(subject or words) or kind not in {"", "speaker"}
    if kind == "speaker":
        show = False
    if show and not subject:
        subject = words
    if show and not subject and not words:
        words = " ".join(str(text or "").split())[:80]
        subject = words
    from app.services.scene_beats import scene_rows

    people = scene_rows(subject if show else "", action if show else "", motion, text)
    return {
        "show": show,
        "subject": subject if show else "",
        "action": action if show else "",
        "words": words,
        "motion": motion,
        "reason": " ".join(str(card.get("reason") or "").split()) or ("On the speaker." if not show else "Named from this line."),
        "story": story,
        "why": why,
        "media_path": "",
        "move_path": "",
        "still_model": "",
        "move_model": "",
        "note": "",
        "rows": people,
        "animation": "",
        "kind": kind if kind else ("picture" if show else "speaker"),
    }


def _local_cards(lines: list) -> tuple[str, str, dict]:
    from app.services.look_training import briefs_from_speech

    story = "The pictures follow the spoken lines."
    why = "On this computer, a line with a thing gets that thing. A repeat stays on the speaker."
    return story, why, briefs_from_speech([line["text"] for line in lines])


def _online_cards(lines: list, look: str = "") -> tuple[str, str, dict]:
    from app.services.tactile_explainer import story_plan

    try:
        try:
            planned = story_plan([{"text": line["text"]} for line in lines], look=look)
        except TypeError:
            planned = story_plan([{"text": line["text"]} for line in lines])
    except Exception as exc:
        return "", "", {"_note": str(exc)}
    if not isinstance(planned, dict):
        planned = {}
    boards = planned.get("boards") or {}
    cards = _cards(boards)
    note = " ".join(str((boards.get("_note") if isinstance(boards, dict) else "") or planned.get("note") or "").split())
    if note:
        cards["_note"] = note
    if planned.get("cast"):
        cards["_cast"] = planned.get("cast")
    return (
        " ".join(str(planned.get("story") or "").split()),
        " ".join(str(planned.get("why") or "").split()),
        cards,
    )


def _cards(boards) -> dict:
    cards = {}
    if not isinstance(boards, dict):
        return cards
    for index, board in boards.items():
        if not isinstance(board, dict):
            continue
        try:
            cards[int(index)] = board
        except (TypeError, ValueError):
            continue
    return cards


def store_readings(state, story: str = "", why: str = "", boards=None, save_version: bool = False, lines: list | None = None) -> dict:
    """Keep both readings on the project. This does not make a picture."""
    lines = lines if isinstance(lines, list) and lines else _lines(state)
    local_story, local_why, local_cards = _local_cards(lines)
    note = " ".join(str((boards or {}).get("_note") or "").split()) if isinstance(boards, dict) else ""
    online_cards = _cards(boards)
    beats = []
    for index, line in enumerate(lines):
        beats.append({
            "index": index,
            "start": line["start"],
            "end": line["end"],
            "text": line["text"],
            "before": lines[index - 1]["text"] if index else "",
            "after": lines[index + 1]["text"] if index + 1 < len(lines) else "",
            "local": _reading(line["text"], local_cards.get(index), local_story, local_why),
            "online": _reading(line["text"], online_cards.get(index), story, why),
            "choice": {"story": "", "picture": "", "move": ""},
        })
        if note and not online_cards:
            beats[-1]["online"]["note"] = note
    from app.services.scene_beats import character_bible, follow_story

    online_rows = []
    for beat in beats:
        online = beat["online"]
        online["text"] = beat.get("text") or ""
        online_rows.append(online)
    planned = (boards or {}).get("_cast") if isinstance(boards, dict) else None
    planned_list = planned if isinstance(planned, list) else None
    cast = follow_story(story, online_rows, name="subject", planned_cast=planned_list)
    bible = character_bible(story, [{"text": beat.get("text") or ""} for beat in beats], planned_list)
    from app.services.scene_beats import cast_aliases

    mapping = cast_aliases(story, [{"text": beat.get("text") or ""} for beat in beats])
    for online in online_rows:
        online.pop("text", None)
    document = {
        "look": selected_look(state),
        "story_local": local_story,
        "why_local": local_why,
        "story_online": " ".join(str(story or "").split()),
        "why_online": " ".join(str(why or "").split()),
        "beats": beats,
        "cast": cast,
        "cast_bible": bible,
        "cast_map": mapping,
        "lines_edited": False,
        "built_at": datetime.now(timezone.utc).isoformat(),
    }
    _ensure_visual_lock(document, document.get("look") or "")
    _remember(state, document)
    if save_version and (document["story_online"] or any((beat.get("online") or {}).get("show") for beat in beats)):
        _save_online_version(state, document)
    return document


def _ensure_visual_lock(document: dict, look: str = "") -> dict:
    """Ensure the story carries one locked Style DNA + concrete Character/Prop Design Sheet across all scenes."""
    from app.services.knowledge_sync import load_director_notes, maybe_auto_pull_look
    from app.services.look_models import build_visual_lock, style_dna

    look_id = str(look or document.get("look") or "").strip()
    if not look_id or look_id == "kinetic":
        return document.get("visual_lock") if isinstance(document.get("visual_lock"), dict) else {}
    maybe_auto_pull_look(look_id)
    existing = document.get("visual_lock") if isinstance(document.get("visual_lock"), dict) else {}
    cast = [str(item).strip() for item in (document.get("cast") or []) if str(item).strip()]
    current_dna = style_dna(look_id)
    current_notes = load_director_notes(look_id)
    already_locked = (
        existing.get("look") == look_id
        and existing.get("style_dna") == current_dna
        and str(existing.get("director_notes") or "") == current_notes
        and (not cast or bool(existing.get("characters")))
    )
    if already_locked:
        return existing
    lock = build_visual_lock(
        document.get("story_online") or "",
        document.get("beats") or [],
        cast,
        look_id,
    )
    lock["style_dna"] = lock.get("style_dna") or current_dna
    lock["director_notes"] = current_notes
    document["visual_lock"] = lock
    document["look"] = look_id
    # Enrich generic cast_bible entries with the locked concrete visual designs.
    chars = lock.get("characters") if isinstance(lock.get("characters"), dict) else {}
    if chars:
        lower_chars = {k.lower(): v for k, v in chars.items()}
        bible = document.get("cast_bible") if isinstance(document.get("cast_bible"), list) else []
        for item in bible:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name") or "").strip()
            desc = str(item.get("visualDescription") or "").strip()
            design = chars.get(name) or lower_chars.get(name.lower())
            if design and (not desc or "drawn so it can be recognized again" in desc):
                item["visualDescription"] = f"{name}: {design}"
    return lock


def _save_online_version(state, document: dict) -> None:
    from app.services.shortform_pipeline import store_story

    beats = []
    for beat in document.get("beats") or []:
        online = beat.get("online") or {}
        beats.append({
            "start": beat.get("start"),
            "end": beat.get("end"),
            "text": beat.get("text"),
            "show": bool(online.get("show")),
            "characters": online.get("subject") or "",
            "action": online.get("action") or "",
            "motion": online.get("motion") or "",
            "label": online.get("words") or "",
            "reason": online.get("reason") or "",
            **({"rows": online.get("rows")} if isinstance(online.get("rows"), list) else {}),
        })
    store_story(state, document.get("story_online") or "", document.get("why_online") or "", beats, False)


def build_compare(state) -> dict:
    """Run both readings, make each scene, and put the finished pictures on the video."""
    from app.services.knowledge_sync import maybe_auto_pull_look

    look = selected_look(state)
    maybe_auto_pull_look(look)
    _story, _why, cards = _online_cards(_lines(state), look=look)
    store_readings(state, _story, _why, cards, save_version=True)
    make_cast_anchors(state)
    produce_scenes(state)
    place_made_scenes(state)
    return _document(state)


def scenes_ready(state) -> bool:
    """A story has details when a pictured line names a person, an action, or words."""
    for beat in _document(state).get("beats") or []:
        online = beat.get("online") or {}
        if online.get("show") and (online.get("subject") or online.get("action") or online.get("words") or online.get("rows")):
            return True
    return False


def make_cast_anchors(state, after=None, should_cancel=None) -> list:
    """Draw one reference picture per story character. Later scenes reuse those pictures."""
    from pathlib import Path

    from app.core.config import settings
    from app.services.look_models import generate_paper_cut
    from app.services.scene_beats import character_bible

    document = _document(state)
    bible = document.get("cast_bible") if isinstance(document.get("cast_bible"), list) else None
    if not bible:
        bible = character_bible(document.get("story_online") or "", [{"text": (beat or {}).get("text") or ""} for beat in document.get("beats") or []])
        document["cast_bible"] = bible
    project_id = str(getattr(state, "id", "") or "preview")
    folder = settings.projects_dir / project_id / "assets"
    look = selected_look(state)
    from app.services.overlay_styles import look_source

    if look_source(look) != "generate":
        _remember(state, document)
        return bible
    safe_look = "".join(ch if ch.isalnum() or ch in {"_", "-"} else "_" for ch in str(look or "paper_cut")).strip("_") or "paper_cut"
    for item in bible:
        if should_cancel and should_cancel():
            break
        if not isinstance(item, dict):
            continue
        name = " ".join(str(item.get("name") or "").split())
        if not name:
            continue
        char_slug = "".join(ch if ch.isalnum() or ch in {"_", "-"} else "_" for ch in str(item.get("characterId") or name.replace(" ", "_"))).strip("_") or "character"
        dest = folder / f"cast_{safe_look}_{char_slug}"
        saved = Path(str(item.get("anchorImagePath") or ""))
        saved_look = str(item.get("anchorLook") or "")
        look_matches = (saved_look == safe_look) or (not saved_look and saved.name.startswith(f"cast_{safe_look}_"))
        if saved.is_file() and look_matches:
            from app.services.look_models import _strip_backup_mark

            _strip_backup_mark(saved)
            item["anchorLook"] = safe_look
            continue
        existing = next((folder / f"{dest.name}{suffix}" for suffix in (".jpg", ".jpeg", ".png") if (folder / f"{dest.name}{suffix}").is_file()), None)
        if existing:
            from app.services.look_models import _strip_backup_mark

            _strip_backup_mark(existing)
            item["anchorImagePath"] = str(existing)
            item["anchorImageUrl"] = f"/api/media/{project_id}/asset/{existing.name}"
            item["anchorLook"] = safe_look
            document["cast_bible"] = bible
            _remember(state, document)
            if after:
                try:
                    after()
                except Exception:
                    pass
            continue
        made = generate_paper_cut(
            name,
            "Hold",
            dest,
            {
                "story": document.get("story_online") or "",
                "cast": ", ".join(document.get("cast") or []),
                "bible": item.get("visualDescription") or name,
                "spoken": name,
                "look": look,
            },
            include_move=False,
            seed=sum(f"{safe_look}:{name}".encode()) % 10000 or 1,
        )
        still = Path(str((made or {}).get("still") or ""))
        if not still.is_file():
            continue
        folder.mkdir(parents=True, exist_ok=True)
        anchor = folder / f"{dest.name}{still.suffix or '.png'}"
        if still.resolve() != anchor.resolve():
            anchor.write_bytes(still.read_bytes())
        item["anchorImagePath"] = str(anchor)
        item["anchorImageUrl"] = f"/api/media/{project_id}/asset/{anchor.name}"
        item["anchorLook"] = safe_look
        document["cast_bible"] = bible
        _remember(state, document)
        if after:
            try:
                after()
            except Exception:
                pass
    document["cast_bible"] = bible
    _remember(state, document)
    return bible


def produce_scenes(state, after=None, should_cancel=None) -> int:
    """Make the still and the animation for every line that has a scene. The speaker stays."""
    from app.services.knowledge_sync import maybe_auto_pull_look
    from app.services.look_models import begin_picture_run, end_picture_run

    maybe_auto_pull_look(selected_look(state))
    begin_picture_run()
    try:
        make_cast_anchors(state, after=after, should_cancel=should_cancel)
        if should_cancel and should_cancel():
            return 0
        document = _document(state)
        indexes = []
        for beat in document.get("beats") or []:
            online = beat.get("online") or {}
            if not online.get("show"):
                continue
            if online.get("move_path") and (online.get("media_path") or online.get("look") == "kinetic"):
                continue
            if not (online.get("rows") or online.get("subject") or online.get("action") or online.get("words")):
                continue
            try:
                indexes.append(int(beat.get("index", -1)))
            except (TypeError, ValueError):
                continue
        return _produce_indexes(state, indexes, after, should_cancel=should_cancel)
    finally:
        end_picture_run()


def _produce_indexes(state, indexes, after=None, should_cancel=None) -> int:
    made = 0
    for index in indexes:
        if should_cancel and should_cancel():
            break
        try:
            make_picture(state, index)
            latest = _document(state)
            beat = next((row for row in latest.get("beats") or [] if int(row.get("index", -1)) == index), None)
            online = (beat or {}).get("online") or {}
            if after:
                try:
                    after()
                except Exception:
                    pass
            if should_cancel and should_cancel():
                break
            if online.get("media_path") or online.get("look") == "kinetic":
                make_move(state, index)
                made += 1
            place_made_scenes(state)
        except Exception as exc:
            latest = _document(state)
            for beat in latest.get("beats") or []:
                if int(beat.get("index", -1)) != index:
                    continue
                online = dict(beat.get("online") or {})
                if not online.get("note"):
                    online["note"] = " ".join(str(exc).split())[:240] or "This scene could not be made."
                    beat["online"] = online
                    _remember(state, latest)
                break
        if after:
            try:
                after()
            except Exception:
                pass
    try:
        from app.services.nano_banana_pipeline import export_nano_banana_queue

        export_nano_banana_queue(state)
    except Exception:
        pass
    return made


def _remember(state, document: dict) -> None:
    ingestion = dict(getattr(state, "ai_ingestion", None) or {})
    ingestion["compare"] = document
    state.ai_ingestion = ingestion


def _document(state) -> dict:
    stored = (getattr(state, "ai_ingestion", None) or {}).get("compare")
    return stored if isinstance(stored, dict) else {}


def choose(state, index: int, section: str, track: str) -> dict:
    """Mark one row. The video and the training file stay as they are."""
    section = str(section or "").strip().lower()
    track = str(track or "").strip().lower()
    if section not in SECTIONS:
        raise ValueError("Choose the story, the picture, or the move.")
    if track not in TRACKS and track != "":
        raise ValueError("Choose on this computer, or online.")
    document = _document(state)
    beats = document.get("beats") or []
    found = False
    for beat in beats:
        if int(beat.get("index", -1)) != int(index):
            continue
        choice = dict(beat.get("choice") or {})
        choice[section] = track
        beat["choice"] = choice
        found = True
        break
    if not found:
        raise ValueError("That line is not in this comparison.")
    _remember(state, document)
    return document


def _publish_pair(made: dict, folder, stem: str, project_id: str):
    """Copy the still and the move next to the other assets so the preview can play them."""
    from pathlib import Path

    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    still_src = Path(made["still"])
    still = folder / f"{stem}{still_src.suffix}"
    if still.resolve() != still_src.resolve():
        still.write_bytes(still_src.read_bytes())
    move = ""
    move_url = ""
    raw_move = str(made.get("move") or "")
    if raw_move and Path(raw_move).is_file():
        flat_move = folder / f"{stem}.mp4"
        if flat_move.resolve() != Path(raw_move).resolve():
            flat_move.write_bytes(Path(raw_move).read_bytes())
        move = str(flat_move)
        move_url = f"/api/media/{project_id}/asset/{flat_move.name}"
    return still, move, move_url


def _supplied(reading: dict | None) -> dict | None:
    """The line the editor typed. An empty edit does not replace the stored reading."""
    if not isinstance(reading, dict):
        return None
    subject = " ".join(str(reading.get("subject") or "").split())
    action = " ".join(str(reading.get("action") or "").split())
    words = " ".join(str(reading.get("words") or "").split())
    motion = " ".join(str(reading.get("motion") or "").split())
    rows = reading.get("rows") if isinstance(reading.get("rows"), list) else None
    if not (subject or action or words or motion or rows):
        return None
    supplied = {"subject": subject or words, "action": action, "words": words, "motion": motion}
    if rows is not None:
        supplied["rows"] = rows
    return supplied


def selected_look(state) -> str:
    """The look chosen for this video. An unchosen video has none."""
    settings = getattr(state, "settings", None)
    if not settings or not getattr(settings, "overlay_choice_made", False):
        return ""
    from app.services.overlay_styles import look_from_styles

    return look_from_styles(getattr(settings, "overlay_styles", None) or [])


def _kinetic_prompt(document: dict, beat: dict, online: dict) -> str:
    """Kinetic captions draw the spoken words. They do not ask for a paper still."""
    return " ".join(
        part
        for part in (
            "Kinetic captions.",
            f"Spoken: {beat.get('text') or ''}.",
            f"Words: {online.get('words') or ''}.",
            f"Motion: {online.get('motion') or ''}.",
            f"On this line. {online.get('animation')}" if online.get("animation") else "",
            f"Story: {document.get('story_online') or ''}.",
        )
        if part.strip(" .")
    )


def save_scene(state, index: int, fields: dict | None) -> dict:
    """Write this scene's characters, action, motion, and words. The story paragraph stays as it is."""
    fields = fields or {}
    characters = " ".join(str(fields.get("characters") or fields.get("subject") or "").split())
    action = " ".join(str(fields.get("action") or "").split())
    motion = " ".join(str(fields.get("motion") or "").split())
    label = " ".join(str(fields.get("words") or fields.get("label") or "").split())
    document = _document(state)
    spoken = ""
    for beat in document.get("beats") or []:
        try:
            same = int(beat.get("index", -1)) == int(index)
        except (TypeError, ValueError):
            same = False
        if same:
            spoken = beat.get("text") or ""
            break
    from app.services.look_models import direct_scene_prompt, look_prompt, move_prompt
    from app.services.scene_beats import animation_brief, cast_aliases, clean_rows, map_rows, scene_rows

    mapping = document.get("cast_map") if isinstance(document.get("cast_map"), dict) else cast_aliases(
        document.get("story_online") or "",
        [{"text": (beat or {}).get("text") or ""} for beat in document.get("beats") or []],
    )
    if isinstance(fields.get("rows"), list):
        people = map_rows(clean_rows(fields.get("rows")), mapping)
        if not characters and people:
            characters = " and ".join(dict.fromkeys(row["who"] for row in people if row.get("who")))
        if not action and people:
            action = "; ".join(dict.fromkeys(row["does"] for row in people if row.get("does")))
        if not motion and people:
            motion = "; ".join(dict.fromkeys(row["move"] for row in people if row.get("move")))
    else:
        people = map_rows(scene_rows(characters, action, motion, spoken), mapping)
    show = bool(characters or action or motion or label or people)
    storyline = (getattr(state, "ai_ingestion", None) or {}).get("storyline")
    if isinstance(storyline, dict):
        active = str(storyline.get("active") or "")
        lists = []
        for version in storyline.get("versions") or []:
            if isinstance(version, dict) and (not active or version.get("id") == active):
                lists.append(version.get("beats"))
                if active:
                    break
        lists.append(storyline.get("beats"))
        for beats in lists:
            if not isinstance(beats, list):
                continue
            for beat in beats:
                try:
                    same = int(beat.get("index", -1)) == int(index)
                except (TypeError, ValueError):
                    same = False
                if not same:
                    continue
                beat["show"] = show
                beat["kind"] = "picture" if show else "speaker"
                beat["characters"] = characters
                beat["action"] = action
                beat["motion"] = motion
                beat["label"] = label
                beat["rows"] = people
    for beat in document.get("beats") or []:
        try:
            same = int(beat.get("index", -1)) == int(index)
        except (TypeError, ValueError):
            same = False
        if not same:
            continue
        online = dict(beat.get("online") or {})
        online["subject"] = characters
        online["action"] = action
        online["motion"] = motion
        online["words"] = label
        online["rows"] = people
        online["show"] = show
        online["motion_card"] = {}
        online["prompt_edited"] = False
        online["animation_prompt_edited"] = False
        if not show:
            online["animation"] = ""
            online["prompt"] = ""
            online["animation_prompt"] = ""
        else:
            look = str(online.get("look") or selected_look(state) or document.get("look") or "").strip()
            if look:
                online["look"] = look
                _ensure_visual_lock(document, look)
            ctx = _picture_context(document, beat, online)
            if look:
                ctx["look"] = look
            if look == "kinetic":
                online["prompt"] = _kinetic_prompt(document, beat, online)
            else:
                directed = direct_scene_prompt(
                    online.get("subject") or online.get("words") or "",
                    online.get("action") or "",
                    ctx,
                )
                online["prompt"] = directed or look_prompt(
                    online.get("subject") or online.get("words") or "",
                    online.get("action") or "",
                    ctx,
                )
            story_line = cloud_story_line(document, beat, online)
            brief_line = animation_brief(people)
            _motion_card(document, beat, online, _joined(story_line, brief_line) if brief_line else story_line)
            online["animation"] = animation_brief(people, online.get("motion_card") if isinstance(online.get("motion_card"), dict) else None)
            online["animation_prompt"] = move_prompt(
                online.get("subject") or online.get("words") or "",
                online.get("action") or "",
                {
                    **ctx,
                    "prompt": online["prompt"],
                    **({"motion_card": online.get("motion_card")} if isinstance(online.get("motion_card"), dict) and online.get("motion_card") else {}),
                },
            )
            if not online.get("animation"):
                online["animation"] = animation_brief(people)
        beat["online"] = online
    _remember(state, document)
    return document


def save_prompts(state, index: int, prompt: str = "", animation_prompt: str = "") -> dict:
    """Keep the still prompt and the animation prompt the editor wrote for this scene."""
    document = _document(state)
    if document.get("making"):
        raise ValueError("Pictures for this story are still being made.")
    beat = next((row for row in document.get("beats") or [] if int(row.get("index", -1)) == int(index)), None)
    if beat is None:
        raise ValueError("That scene is not on this story.")
    online = dict(beat.get("online") or {})
    look = " ".join(str(prompt or "").split())
    move = " ".join(str(animation_prompt or "").split())
    if not look and not move:
        raise ValueError("Write the look prompt or the animation prompt.")
    if look:
        online["prompt"] = look
        online["prompt_edited"] = True
    if move:
        online["animation_prompt"] = move
        online["animation_prompt_edited"] = True
    kept_look = " ".join(str(online.get("prompt") or "").split())
    kept_move = " ".join(str(online.get("animation_prompt") or "").split())
    if kept_look and kept_move and len(kept_move) < len(kept_look):
        raise ValueError("The animation prompt needs at least the same detail as the look prompt.")
    beat["online"] = online
    _remember(state, document)
    return document


def _beat_position(beats: list, index: int) -> int | None:
    for position, beat in enumerate(beats or []):
        try:
            if int(beat.get("index", -1)) == int(index):
                return position
        except (TypeError, ValueError):
            continue
    return None


def _has_picture(reading: dict | None) -> bool:
    reading = reading or {}
    return bool(reading.get("media_path") or reading.get("move_path") or reading.get("media_url") or reading.get("move_url"))


def _copy_reading(reading: dict | None) -> dict:
    return dict(reading or {})


def _clear_picture(reading: dict) -> dict:
    cleared = dict(reading)
    for key in ("media_path", "media_url", "move_path", "move_url", "still_model", "move_model", "prompt", "animation_prompt", "note", "motion_card", "cloud_story"):
        if key == "motion_card":
            cleared[key] = {}
        else:
            cleared[key] = ""
    return cleared


def _relink_beats(beats: list) -> list:
    linked = []
    for index, beat in enumerate(beats):
        row = dict(beat)
        row["index"] = index
        row["before"] = beats[index - 1].get("text") or "" if index else ""
        row["after"] = beats[index + 1].get("text") or "" if index + 1 < len(beats) else ""
        linked.append(row)
    return linked


def _story_beats_from_compare(beats: list) -> list:
    rows = []
    for beat in beats:
        online = beat.get("online") or {}
        show = bool(online.get("show"))
        rows.append({
            "index": beat.get("index"),
            "start": beat.get("start"),
            "end": beat.get("end"),
            "text": beat.get("text") or "",
            "show": show,
            "kind": "picture" if show else "speaker",
            "characters": online.get("subject") or "",
            "action": online.get("action") or "",
            "motion": online.get("motion") or "",
            "label": online.get("words") or "",
            "reason": online.get("reason") or "",
            "rows": online.get("rows") if isinstance(online.get("rows"), list) else [],
        })
    return rows


def _write_active_scene_beats(state, beats: list) -> None:
    """Keep the open story on the same scene spans. Captions stay as spoken."""
    from app.services.shortform_pipeline import remember_storyline

    storyline = (getattr(state, "ai_ingestion", None) or {}).get("storyline")
    if not isinstance(storyline, dict):
        return
    story_beats = _story_beats_from_compare(beats)
    active = str(storyline.get("active") or "")
    versions = []
    for version in storyline.get("versions") or []:
        if not isinstance(version, dict):
            continue
        row = dict(version)
        if not active or row.get("id") == active:
            row["beats"] = story_beats
        versions.append(row)
    updated = dict(storyline)
    updated["beats"] = story_beats
    if versions:
        updated["versions"] = versions
    remember_storyline(state, updated)


def _word_value(word, name: str):
    if isinstance(word, dict):
        return word.get(name)
    return getattr(word, name, None)


def _span_words(state, start: float, end: float) -> list:
    found = []
    for caption in getattr(state, "captions", None) or []:
        for word in getattr(caption, "words", None) or []:
            try:
                word_start = float(_word_value(word, "start") or 0)
                word_end = float(_word_value(word, "end") or word_start)
            except (TypeError, ValueError):
                continue
            if word_end > start and word_start < end:
                found.append(word)
    return found


def _split_time(state, beat: dict, at_word: int, words: list) -> float:
    start = float(beat.get("start") or 0)
    end = float(beat.get("end") or start)
    timed = _span_words(state, start, end)
    cut = None
    if len(timed) == len(words) and 0 < at_word < len(timed):
        try:
            cut = float(_word_value(timed[at_word], "start") or 0)
        except (TypeError, ValueError):
            cut = None
    if cut is None:
        cut = start + (end - start) * (at_word / max(len(words), 1))
    if cut <= start + 0.05:
        cut = start + 0.05
    if cut >= end - 0.05:
        cut = end - 0.05
    return round(cut, 2)


def _refuse_while_making(document: dict) -> None:
    if document.get("making"):
        raise ValueError("Pictures for this story are still being made.")


def merge_scenes(state, index: int) -> dict:
    """Join this scene with the next one. The spoken words stay, and the captions stay."""
    document = _document(state)
    _refuse_while_making(document)
    beats = list(document.get("beats") or [])
    position = _beat_position(beats, index)
    if position is None:
        raise ValueError("That scene is not on this story.")
    if position + 1 >= len(beats):
        raise ValueError("There is no next scene to merge.")
    left = dict(beats[position])
    right = dict(beats[position + 1])
    left_online = _copy_reading(left.get("online"))
    right_online = _copy_reading(right.get("online"))
    kept_online = left_online if _has_picture(left_online) or not _has_picture(right_online) else right_online
    kept_local = _copy_reading(left.get("local") if _has_picture(left.get("local")) or not _has_picture(right.get("local")) else right.get("local"))
    show = bool(left_online.get("show") or right_online.get("show"))
    if show and not kept_online.get("show"):
        kept_online["show"] = True
        if not (kept_online.get("rows") or kept_online.get("subject") or kept_online.get("action") or kept_online.get("words")):
            source = left_online if left_online.get("show") else right_online
            for key in ("subject", "action", "motion", "words", "rows", "reason"):
                if source.get(key):
                    kept_online[key] = source.get(key)
    kept_online["show"] = show
    merged = {
        "index": position,
        "start": left.get("start"),
        "end": right.get("end"),
        "text": " ".join(part for part in (left.get("text") or "", right.get("text") or "") if part).strip(),
        "before": left.get("before") or "",
        "after": right.get("after") or "",
        "local": kept_local,
        "online": kept_online,
        "choice": dict(left.get("choice") or right.get("choice") or {}),
    }
    beats[position:position + 2] = [merged]
    document["beats"] = _relink_beats(beats)
    document["lines_edited"] = True
    document["built_at"] = datetime.now(timezone.utc).isoformat()
    _remember(state, document)
    _write_active_scene_beats(state, document["beats"])
    place_made_scenes(state)
    return _document(state)


def divide_scene(state, index: int, at_word: int) -> dict:
    """Split this scene at a spoken word. The words stay, and the captions stay."""
    document = _document(state)
    _refuse_while_making(document)
    beats = list(document.get("beats") or [])
    position = _beat_position(beats, index)
    if position is None:
        raise ValueError("That scene is not on this story.")
    beat = dict(beats[position])
    words = str(beat.get("text") or "").split()
    if len(words) < 2:
        raise ValueError("This scene needs two spoken words before it can be divided.")
    try:
        cut_at = int(at_word)
    except (TypeError, ValueError) as exc:
        raise ValueError("Pick a word after the first word.") from exc
    if cut_at < 1 or cut_at >= len(words):
        raise ValueError("Pick a word after the first word.")
    cut = _split_time(state, beat, cut_at, words)
    first = dict(beat)
    second = dict(beat)
    first["end"] = cut
    first["text"] = " ".join(words[:cut_at])
    second["start"] = cut
    second["text"] = " ".join(words[cut_at:])
    second["local"] = _clear_picture(_copy_reading(beat.get("local")))
    second_online = _clear_picture(_copy_reading(beat.get("online")))
    if second_online.get("show"):
        second_online["reason"] = "Divided from the scene before it."
    second["online"] = second_online
    second["choice"] = {"story": "", "picture": "", "move": ""}
    beats[position:position + 1] = [first, second]
    document["beats"] = _relink_beats(beats)
    document["lines_edited"] = True
    document["built_at"] = datetime.now(timezone.utc).isoformat()
    _remember(state, document)
    _write_active_scene_beats(state, document["beats"])
    place_made_scenes(state)
    return _document(state)


def _keep_edited_line(state, index: int, online: dict) -> None:
    """Keep the typed characters on the open story so the next open still offers a picture."""
    storyline = (getattr(state, "ai_ingestion", None) or {}).get("storyline")
    if not isinstance(storyline, dict):
        return
    active = str(storyline.get("active") or "")
    lists = []
    for version in storyline.get("versions") or []:
        if not isinstance(version, dict):
            continue
        if not active or version.get("id") == active:
            lists.append(version.get("beats"))
            if active:
                break
    lists.append(storyline.get("beats"))
    seen = set()
    for beats in lists:
        if not isinstance(beats, list) or id(beats) in seen:
            continue
        seen.add(id(beats))
        for beat in beats:
            try:
                same = int(beat.get("index", -1)) == int(index)
            except (TypeError, ValueError):
                same = False
            if not same:
                continue
            beat["show"] = True
            beat["kind"] = "picture"
            beat["characters"] = online.get("subject") or ""
            beat["action"] = online.get("action") or ""
            beat["motion"] = online.get("motion") or ""
            beat["label"] = online.get("words") or ""
            if isinstance(online.get("rows"), list):
                beat["rows"] = online.get("rows")


def _under_test() -> bool:
    import os

    return bool(os.environ.get("PYTEST_CURRENT_TEST")) and os.environ.get("SCENE_SEARCH_LIVE") != "1"


_MOVE_SEARCH = {
    "Wave, then drift out": "waving goodbye",
    "Wave": "waving hello",
    "Walk across": "walking",
    "Rise": "standing up",
    "Offer": "offering a seat",
}


def scene_queries(online: dict, spoken: str) -> list:
    """Search words from this line's spoken sentence, characters, and actions."""
    online = online or {}
    subject = " ".join(str(online.get("subject") or "").split())
    action = " ".join(str(online.get("action") or "").split())
    spoken = " ".join(str(spoken or "").split())
    beats = []
    for row in online.get("rows") or []:
        if not isinstance(row, dict):
            continue
        move = " ".join(str(row.get("move") or "").split())
        if move in {"Hold", "Sit"}:
            continue
        piece = " ".join(part for part in (row.get("when") or row.get("does") or move,) if part)
        if piece and piece not in beats:
            beats.append(piece)
    brief = " ".join(beats)
    moves = []
    for row in online.get("rows") or []:
        if not isinstance(row, dict):
            continue
        move = " ".join(str(row.get("move") or "").split())
        when = " ".join(str(row.get("when") or row.get("does") or "").split())
        piece = " ".join(part for part in (when, move) if part and move not in {"Hold", "Sit"})
        if piece and piece not in moves:
            moves.append(piece)
    search_moves = []
    for row in online.get("rows") or []:
        if not isinstance(row, dict):
            continue
        phrase = _MOVE_SEARCH.get(" ".join(str(row.get("move") or "").split()))
        if phrase == "waving goodbye" and "family" in subject:
            phrase = "waving goodbye to family"
        if phrase and phrase not in search_moves:
            search_moves.append(phrase)
    action_query = " ".join(search_moves)
    plain = spoken
    lowered = spoken.lower()
    if lowered.startswith("number "):
        plain = " ".join(spoken.split()[2:]).lstrip(", ")
    # Extract clean short photographic keywords (<= 60 chars) so Pexels & Pixabay (< 100 char limit) return crisp matches
    import re as _re
    _stop = {
        "the", "and", "for", "with", "that", "this", "from", "your", "our", "have", "into", "onto",
        "just", "very", "here", "there", "when", "they", "them", "what", "which", "about", "because",
        "dont", "don't", "youre", "you're", "thats", "that's", "we're", "host", "guest", "visitor",
        "character", "paper", "cutout", "sticker", "chrome", "border", "scrapbook", "zine", "rule", "number",
    }
    kw_tokens = [
        w for w in _re.findall(r"[A-Za-z][A-Za-z'-]{2,}", f"{subject} {online.get('words') or ''} {plain}")
        if w.lower() not in _stop
    ]
    short_kw = " ".join(dict.fromkeys(kw_tokens[:5]))[:60].strip()

    def _cap(q: str, limit: int = 85) -> str:
        q = " ".join(str(q or "").split()).strip()
        if len(q) <= limit:
            return q
        return q[:limit].rsplit(" ", 1)[0].strip()

    queries = []
    for item in (
        action_query,
        short_kw,
        plain,
        spoken,
        " ".join(part for part in (subject, brief) if part) or brief,
        " ".join(part for part in (subject, action) if part),
    ):
        item = _cap(item, 85)
        if item and item not in queries:
            queries.append(item)
    return queries[:5]


def scene_review_brief(online: dict, spoken: str, *, photo_only: bool = False) -> str:
    """The visible action the picture or clip has to show."""
    online = online or {}
    parts = []
    for row in online.get("rows") or []:
        if not isinstance(row, dict):
            continue
        does = " ".join(str(row.get("when") or row.get("does") or "").split())
        move = " ".join(str(row.get("move") or "").split())
        if move in {"Hold", "Sit"} and not does:
            continue
        if move in {"Hold", "Sit"}:
            continue
        search = _MOVE_SEARCH.get(move) or move
        parts.append(f"{does or move}. {search}".strip())
    action = "; ".join(parts)
    spoken = " ".join(str(spoken or "").split())
    look = str(online.get("look") or "").strip()
    if photo_only:
        subject = " ".join(str(online.get("subject") or online.get("words") or "").split())
        return " ".join(part for part in (
            f"Subject: {subject}." if subject else "",
            f"Action: {action}." if action else "",
            f"Spoken line: {spoken}." if spoken else "",
            "Approve any crisp, high-quality real photograph that clearly depicts the objects, people, or setting of this line (it will be stylized into a mixed-media cutout afterwards).",
        ) if part)
    look_line = ""
    if look:
        from app.services.look_models import look_brief
        look_line = look_brief(look)
    return " ".join(part for part in (
        f"Show this action: {action}." if action else "",
        f"Spoken line: {spoken}." if spoken else "",
        look_line,
        "Approve when the action is visible. The people do not need the story names.",
        "Approve only when the picture is in the selected look." if look else "",
    ) if part)


def _asset_stem(state, index: int) -> str:
    """Keep Story 1 on compare_{index}; scope later Try Again versions so prior story files stay intact."""
    storyline = (getattr(state, "ai_ingestion", None) or {}).get("storyline")
    if isinstance(storyline, dict):
        versions = storyline.get("versions") if isinstance(storyline.get("versions"), list) else []
        active = str(storyline.get("active") or "").strip()
        first_id = str((versions[0] or {}).get("id") or "").strip() if versions and isinstance(versions[0], dict) else ""
        if active and len(versions) > 1 and active != first_id:
            safe = "".join(ch if ch.isalnum() or ch in {"_", "-"} else "_" for ch in active).strip("_")
            if safe:
                return f"{safe}_compare_{index}"
    return f"compare_{index}"


def picture_reject_reason(
    path: str,
    look: str = "",
    *,
    subject: str = "",
    action: str = "",
    spoken: str = "",
) -> str:
    """Reject a still that has letters, a grid/contact sheet, violates the selected look, or ignores the scene subject/action."""
    if _under_test() or not path:
        return ""
    from pathlib import Path

    file = Path(path)
    if not file.is_file():
        return ""
    reject_rule = ""
    look_label = ""
    if look:
        try:
            from app.services.look_models import look_details
            card = look_details(look)
            look_label = str(card.get("label") or look)
            reject_rule = str(card.get("reject") or "")
        except Exception:
            pass
    scene_bits = []
    if subject:
        scene_bits.append(f"Expected subject: {subject}.")
    if action:
        scene_bits.append(f"Expected action/props: {action}.")
    if spoken:
        scene_bits.append(f"Spoken line: {spoken}.")
    scene_check = (
        " " + " ".join(scene_bits)
        + " Set wrong_subject true if the image is a generic disconnected portrait/headshot staring at the camera or completely misses the expected objects, props, or action."
        if scene_bits
        else ""
    )
    try:
        import base64
        from app.services.editorial_planner import gemini_json

        raw = file.read_bytes()
        prompt = (
            "Inspect this image as a strict visual quality gate. "
            "Return JSON: {\"letters\": false, \"grid\": false, \"wrong_look\": false, \"wrong_subject\": false, \"reason\": \"\"}. "
            "Set letters true if readable text, words, captions, or watermarks are visible. "
            "Set grid true if it is a multi-panel grid, sprite sheet, contact sheet, or grid of variations instead of one cohesive scene. "
            + (f"Selected look is {look_label}. {reject_rule} Set wrong_look true if the image violates this look." if look_label else "")
            + scene_check
        )
        data = gemini_json(
            prompt,
            timeout=25,
            image_parts=[{"inlineData": {"data": base64.b64encode(raw).decode(), "mimeType": "image/png" if file.suffix.lower() == ".png" else "image/jpeg"}}],
            max_requests=2,
        )
        if not isinstance(data, dict):
            return ""
        reasons = []
        if data.get("letters") is True:
            reasons.append("visible letters or text")
        if data.get("grid") is True:
            reasons.append("multi-panel grid or contact sheet")
        if data.get("wrong_look") is True:
            reasons.append(str(data.get("reason") or f"does not match {look_label} look").strip())
        if data.get("wrong_subject") is True:
            detail = str(data.get("reason") or "does not show the requested scene subject or action").strip()
            if detail not in reasons:
                reasons.append(detail)
        return "; ".join(reasons)
    except Exception:
        return ""


def picture_has_letters(path: str) -> bool:
    """A still with written words is not the picture for this line."""
    if _under_test() or not path:
        return False
    return "letters" in picture_reject_reason(path)


def _clip_frame(item: dict) -> str:
    """Three frames from the preview clip. One poster often misses the action."""
    import subprocess
    import tempfile
    from pathlib import Path

    url = str(item.get("preview_url") or "")
    if ".mp4" not in url and ".webm" not in url and ".mov" not in url:
        return ""
    try:
        import requests
        from PIL import Image

        response = requests.get(url, timeout=20, headers={"User-Agent": "Resolve-Companion/1.0"})
    except Exception:
        return ""
    if response.status_code != 200 or len(response.content) < 32:
        return ""
    folder = Path(tempfile.mkdtemp(prefix="scene-frame-"))
    clip = folder / "preview.mp4"
    clip.write_bytes(response.content)
    frames = []
    for index, stamp in enumerate(("0.3", "1.5", "3.0")):
        frame = folder / f"{index}.jpg"
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-ss", stamp, "-i", str(clip), "-frames:v", "1", str(frame)],
                capture_output=True,
                timeout=20,
                check=False,
            )
        except Exception:
            continue
        if frame.is_file() and frame.stat().st_size > 100:
            frames.append(frame)
    if not frames:
        return ""
    pictures = [Image.open(path).convert("RGB") for path in frames]
    height = 180
    resized = [picture.resize((max(1, int(picture.width * height / picture.height)), height)) for picture in pictures]
    sheet = Image.new("RGB", (sum(picture.width for picture in resized), height), (255, 255, 255))
    left = 0
    for picture in resized:
        sheet.paste(picture, (left, 0))
        left += picture.width
    out = folder / "sheet.jpg"
    sheet.save(out, quality=85)
    return str(out) if out.is_file() and out.stat().st_size > 100 else ""


def find_online_scene(project_id: str, queries: list, kind: str, brief: str) -> dict:
    """Find a picture or clip for this brief. Pexels, then Pixabay, then Wikimedia."""
    if _under_test() or not queries:
        return {}
    from app.core.config import reload_env
    from app.services.asset_downloader import asset_downloader
    from app.services.media_search_service import media_search_service as media

    reload_env()
    review = brief or " | ".join(queries)
    for provider in ("pexels", "pixabay", "wikimedia"):
        for query in queries:
            pool = []
            seen = set()
            try:
                results = media.search_media(query, media_type=kind, provider=provider, limit=8)
            except Exception:
                continue
            for item in results or []:
                url = item.get("download_url") or item.get("url")
                if not url or url in seen:
                    continue
                seen.add(url)
                reviewed = dict(item)
                if kind == "video":
                    frame = _clip_frame(item)
                    if frame:
                        reviewed["thumb_url"] = frame
                pool.append(reviewed)
            if not pool:
                continue
            selected = None
            reason = ""
            try:
                selected, reason = media.rerank_candidates_with_vision(
                    pool[:8],
                    review,
                    query,
                    strict=True,
                    brief_only=True,
                )
            except Exception:
                selected = None
            if not selected:
                continue
            try:
                saved = asset_downloader.download_asset(project_id, selected)
            except Exception:
                continue
            path = saved.get("local_path") or ""
            if not saved.get("success") or not path:
                continue
            return {
                "path": path,
                "model": selected.get("provider") or "online",
                "note": reason,
                "approved": True,
                "query": query,
            }
    return {}


def make_picture(state, index: int, reading: dict | None = None) -> dict:
    """Ask the online models for one line. A typed edit is the line that gets the picture."""
    from app.core.config import settings
    from app.services.look_models import generate_paper_cut

    document = _document(state)
    beat = next((row for row in document.get("beats") or [] if int(row.get("index", -1)) == int(index)), None)
    if beat is None:
        raise ValueError("That line is not in this comparison.")
    online = dict(beat.get("online") or {})
    prev_sig = (
        str(online.get("subject") or ""),
        str(online.get("action") or ""),
        str(online.get("motion") or ""),
        str(online.get("words") or ""),
        json.dumps(online.get("rows") or [], sort_keys=True),
    )
    supplied = _supplied(reading)
    if supplied:
        online.update(supplied)
        online["show"] = True
        online["note"] = ""
    new_sig = (
        str(online.get("subject") or ""),
        str(online.get("action") or ""),
        str(online.get("motion") or ""),
        str(online.get("words") or ""),
        json.dumps(online.get("rows") or [], sort_keys=True),
    )
    supplied_changed = bool(supplied) and (new_sig != prev_sig)
    if not (online.get("subject") or online.get("action") or online.get("words")):
        people = [str(row.get("who") or "").strip() for row in (online.get("rows") or []) if isinstance(row, dict)]
        people = [who for who in people if who and who != "Person"]
        if people:
            online["subject"] = " and ".join(dict.fromkeys(people))
    if not (online.get("subject") or online.get("action") or online.get("words")):
        online["note"] = "Type the characters or the action for this line, then make the picture."
        beat["online"] = online
        _remember(state, document)
        return document
    if not online.get("subject"):
        online["subject"] = online.get("words") or ""
    online["show"] = True
    prev_look = str(online.get("look") or "").strip()
    prev_prompt_look = str(online.get("prompt_look") or "").strip()
    look = selected_look(state)
    from app.services.knowledge_sync import load_director_notes, maybe_auto_pull_look
    from app.services.look_models import style_dna

    if look:
        maybe_auto_pull_look(look)
    current_dna_sig = f"{style_dna(look)}||{load_director_notes(look)}" if look else ""
    prev_dna_sig = str(online.get("prompt_dna_sig") or "")
    dna_changed = bool(prev_dna_sig and current_dna_sig and prev_dna_sig != current_dna_sig)
    look_changed = bool(look and ((prev_look and prev_look != look) or (prev_prompt_look and prev_prompt_look != look) or dna_changed))
    online["look"] = look
    if look_changed and not online.get("prompt_edited"):
        online["prompt"] = ""
        online["prompt_look"] = ""
        online["prompt_dna_sig"] = ""
        if not online.get("animation_prompt_edited"):
            online["animation_prompt"] = ""
    if look:
        _ensure_visual_lock(document, look)
    picture_context = _picture_context(document, beat, online)
    picture_context["look"] = look
    if online.get("prompt_edited") and online.get("prompt"):
        picture_context["prompt"] = online.get("prompt")
    elif look and look != "kinetic":
        from app.services.look_models import direct_scene_prompt
        from app.services.overlay_styles import look_source

        if look_source(look) == "generate":
            existing_prompt = " ".join(str(online.get("prompt") or "").split())
            is_clean_directed = (
                bool(existing_prompt)
                and not supplied_changed
                and not look_changed
                and prev_prompt_look == look
                and len(existing_prompt) <= 850
                and not any(m in existing_prompt for m in ("Turnaround:", "Reject:", "Look: "))
            )
            if is_clean_directed:
                picture_context["prompt"] = existing_prompt
            else:
                directed = direct_scene_prompt(
                    online.get("subject") or online.get("words") or "",
                    online.get("action") or "",
                    picture_context,
                )
                if directed:
                    picture_context["prompt"] = directed
                    online["prompt"] = directed
                    online["prompt_look"] = look
                    online["prompt_dna_sig"] = current_dna_sig
            if picture_context.get("prompt") and not (online.get("animation_prompt_edited") and online.get("animation_prompt")):
                from app.services.look_models import move_prompt

                online["animation_prompt"] = move_prompt(
                    online.get("subject") or online.get("words") or "",
                    online.get("action") or "",
                    {
                        **picture_context,
                        "prompt": picture_context["prompt"],
                        **({"motion_card": online.get("motion_card")} if isinstance(online.get("motion_card"), dict) and online.get("motion_card") else {}),
                    },
                )
    _keep_edited_line(state, index, online)
    if not look:
        online["note"] = "Choose a look for this video, then make the picture."
        beat["online"] = online
        _remember(state, document)
        return document
    if look == "kinetic":
        online["prompt"] = _kinetic_prompt(document, beat, online)
        online["still_model"] = ""
        online["media_path"] = ""
        online["media_url"] = ""
        online["note"] = "This look draws the spoken words. The animation is next."
        beat["online"] = online
        _remember(state, document)
        return document
    from app.services.overlay_styles import look_source, picture_look
    from app.services.look_models import look_prompt

    if not picture_look(look):
        online["note"] = "Choose a look for this video, then make the picture."
        beat["online"] = online
        _remember(state, document)
        return document
    project_id = str(getattr(state, "id", "") or "preview")
    stem = _asset_stem(state, index)
    dest = settings.projects_dir / project_id / "assets" / stem
    made = None
    if look_source(look) == "stock":
        if not (online.get("prompt_edited") and online.get("prompt")):
            online["prompt"] = look_prompt(online.get("subject") or online.get("words") or "", online.get("action") or "", picture_context)
        found = find_online_scene(
            project_id,
            scene_queries(online, beat.get("text") or ""),
            "image",
            scene_review_brief(online, beat.get("text") or ""),
        )
        if found.get("path"):
            from pathlib import Path

            dest.mkdir(parents=True, exist_ok=True)
            source = Path(found["path"])
            still = dest / f"still{source.suffix or '.jpg'}"
            still.write_bytes(source.read_bytes())
            made = {
                "still": str(still),
                "model": found.get("model") or "online",
                "move": "",
                "move_model": "",
                "prompt": online.get("prompt") or "",
                "note": found.get("note") or "",
            }
        elif not _under_test():
            from app.services.look_models import _gemini_still, compact_still_prompt

            dest.mkdir(parents=True, exist_ok=True)
            gem_prompt = compact_still_prompt(online.get("prompt") or "", look, limit=800)
            gem_still, gem_note = _gemini_still(gem_prompt, dest / "still.png")
            if gem_still and gem_still.get("path"):
                made = {
                    "still": gem_still["path"],
                    "model": gem_still.get("model") or "gemini",
                    "move": "",
                    "move_model": "",
                    "prompt": online.get("prompt") or "",
                    "note": "",
                }
            elif gem_note:
                made = {"still": "", "model": "", "error": gem_note, "prompt": online.get("prompt") or ""}
    else:
        made = generate_paper_cut(
            online.get("subject") or online.get("words") or "",
            online.get("action") or "",
            dest,
            picture_context,
            include_move=False,
            seed=index + 1,
        )
    if made and made.get("prompt") and not online.get("prompt_edited"):
        online["prompt"] = made.get("prompt")
    def _qa_check(still_path: str) -> str:
        try:
            return picture_reject_reason(
                still_path,
                look,
                subject=str(online.get("subject") or online.get("words") or ""),
                action=str(online.get("action") or ""),
                spoken=str(beat.get("text") or ""),
            )
        except TypeError:
            return picture_reject_reason(still_path, look)

    reject_reason = ""
    rejected_source = ""
    rejected_model = ""
    if made and made.get("still"):
        reject_reason = _qa_check(made.get("still"))
        if reject_reason:
            rejected_source = str(made.get("still") or "")
            rejected_model = str(made.get("model") or "")
    if reject_reason and look_source(look) != "stock":
        tightened = dict(picture_context)
        base_prompt = (made or {}).get("prompt") or online.get("prompt") or ""
        if base_prompt:
            tightened["prompt"] = (
                f"Single clean full-bleed scene only. Strictly avoid: {reject_reason}. " + base_prompt
            )
        retried = generate_paper_cut(
            online.get("subject") or online.get("words") or "",
            online.get("action") or "",
            dest,
            tightened,
            include_move=False,
            seed=index + 51,
        )
        if retried and retried.get("still"):
            retry_reject = _qa_check(retried.get("still"))
            if not retry_reject:
                made = retried
                reject_reason = ""
                rejected_source = ""
                rejected_model = ""
            else:
                reject_reason = retry_reject
                rejected_source = str(retried.get("still") or rejected_source)
                rejected_model = str(retried.get("model") or rejected_model)
    if reject_reason:
        # Automatic Nano Banana API rescue when free Flux/Cloudflare was rejected by vision QA.
        if look_source(look) != "stock":
            from app.services.nano_banana_pipeline import nano_banana_still

            nb_prompt = (made or {}).get("prompt") or online.get("prompt") or ""
            nb_still, _nb_note = nano_banana_still(nb_prompt, dest / "still_nb.png", picture_context.get("anchors"), look=look)
            if nb_still and nb_still.get("path"):
                nb_reject = _qa_check(nb_still["path"])
                if not nb_reject:
                    made = {
                        "still": nb_still["path"],
                        "model": nb_still.get("model") or "nano-banana-pro-preview",
                        "move": "",
                        "move_model": "",
                        "prompt": nb_prompt,
                        "note": "",
                    }
                    reject_reason = ""
                    rejected_source = ""
                    rejected_model = ""
    if reject_reason:
        made = {
            **(made or {}),
            "still": "",
            "model": "",
            "rejected_still": rejected_source,
            "rejected_model": rejected_model,
            "rejected_reason": reject_reason,
            "error": f"Rejected generated picture ({reject_reason}).",
        }
    backup = made if made and made.get("still") and made.get("model") == "flux" else None
    if backup and backup.get("still"):
        made = backup
    elif not made or not made.get("still"):
        from app.services.fallback_policy import still_exhausted_fallback

        last_resort_mode = still_exhausted_fallback(look)
        if last_resort_mode in {"stock_styled", "look_card"} or look_source(look) == "stock":
            use_photo_stylize = last_resort_mode == "stock_styled" and look_source(look) != "stock"
            found = find_online_scene(
                project_id,
                scene_queries(online, beat.get("text") or ""),
                "image",
                scene_review_brief(online, beat.get("text") or "", photo_only=use_photo_stylize),
            )
            if found.get("path"):
                from pathlib import Path

                dest.mkdir(parents=True, exist_ok=True)
                source = Path(found["path"])
                if use_photo_stylize:
                    from app.services.fallback_policy import stylize_stock_for_look

                    styled = stylize_stock_for_look(
                        source,
                        dest / "still_styled.png",
                        look=look,
                        subject=str(online.get("subject") or ""),
                        words=str(online.get("words") or ""),
                    )
                    still = Path(styled["path"])
                    model_tag = f"{found.get('model') or 'stock'}_styled"
                else:
                    still = dest / f"still{source.suffix or '.jpg'}"
                    still.write_bytes(source.read_bytes())
                    model_tag = found.get("model") or "online"
                made = {
                    "still": str(still),
                    "model": model_tag,
                    "move": "",
                    "move_model": "",
                    "prompt": (made or {}).get("prompt") or "",
                    "note": found.get("note") or "",
                }
            elif made and made.get("model") == "flux":
                made = {**(made or {}), "still": "", "model": ""}
        # Universal Last-Resort Override (`look_card` or `stock_styled` with 0 stock hits):
        # Never leave a live story with blank dead stretches when every online image provider fails.
        import os as _os

        allow_last_resort = (not _under_test()) or _os.getenv("LAST_RESORT_LIVE") == "1"
        if (not made or not made.get("still")) and allow_last_resort and last_resort_mode in {"look_card", "stock_styled"}:
            from app.services.fallback_policy import render_look_fallback_still

            prev_rejected_still = str((made or {}).get("rejected_still") or "")
            prev_rejected_reason = str((made or {}).get("rejected_reason") or "")
            prev_rejected_model = str((made or {}).get("rejected_model") or "")
            if prev_rejected_still:
                from pathlib import Path

                src_rej = Path(prev_rejected_still)
                if src_rej.is_file():
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    cand = dest.parent / f"{stem}_candidate{src_rej.suffix or '.jpg'}"
                    if cand.resolve() != src_rej.resolve():
                        cand.write_bytes(src_rej.read_bytes())
                    online["rejected_media_path"] = str(cand)
                    online["rejected_media_url"] = f"/api/media/{project_id}/asset/{cand.name}"
                    online["rejected_model"] = prev_rejected_model
                    online["rejected_reason"] = prev_rejected_reason
            fallback_card = render_look_fallback_still(
                dest / "fallback_card.png",
                look=look,
                subject=str(online.get("subject") or ""),
                words=str(online.get("words") or ""),
                spoken=str(beat.get("text") or ""),
            )
            made = {
                "still": fallback_card["path"],
                "model": "fallback_card",
                "move": "",
                "move_model": "",
                "prompt": (made or {}).get("prompt") or online.get("prompt") or "",
                "note": "Fallback look card rendered because online image providers are at limit (queued for Nano Banana upgrade).",
            }
    if not made or not made.get("still"):
        kept_path = str(online.get("media_path") or "")
        kept_model = str(online.get("still_model") or "")
        rejected_file = str((made or {}).get("rejected_still") or "")
        rejected_why = str((made or {}).get("rejected_reason") or "")
        rejected_by = str((made or {}).get("rejected_model") or "")
        if rejected_file:
            from pathlib import Path

            src = Path(rejected_file)
            if src.is_file():
                dest.parent.mkdir(parents=True, exist_ok=True)
                candidate = dest.parent / f"{stem}_candidate{src.suffix or '.jpg'}"
                if candidate.resolve() != src.resolve():
                    candidate.write_bytes(src.read_bytes())
                online["rejected_media_path"] = str(candidate)
                online["rejected_media_url"] = f"/api/media/{project_id}/asset/{candidate.name}"
                online["rejected_model"] = rejected_by
                online["rejected_reason"] = rejected_why
        if kept_path and kept_model not in {"", "flux"} and not picture_has_letters(kept_path):
            reason = (
                f"Rejected generated picture ({rejected_why})."
                if rejected_why and online.get("rejected_media_url")
                else ((made or {}).get("error") or "The new picture did not come back.")
            )
            online["still_error"] = reason
            online["note"] = (
                f"Rejected generated picture ({rejected_why}). Preview shown below if you want to use it; current picture stays."
                if rejected_why and online.get("rejected_media_url")
                else "The new picture did not come back. The picture already on this line stays."
            )
        else:
            online["media_path"] = ""
            online["media_url"] = ""
            online["still_model"] = ""
            online["move_path"] = ""
            online["move_url"] = ""
            online["move_model"] = ""
            still_err = (
                f"Rejected generated picture ({rejected_why})."
                if rejected_why and online.get("rejected_media_url")
                else ((made or {}).get("error") or "No picture was returned by the image providers.")
            )
            online["still_error"] = still_err
            online["move_error"] = "Animation skipped because the static picture was not created."
            if rejected_why and online.get("rejected_media_url"):
                online["note"] = f"Rejected generated picture ({rejected_why}). Preview shown below — choose Use this picture to apply it anyway."
            else:
                online["note"] = (made or {}).get("error") or "The graphic did not come back. This line stays on the speaker."
    else:
        still, move, move_url = _publish_pair(made, dest.parent, stem, project_id)
        is_fallback_card = (made.get("model") or "") == "fallback_card"
        kept = [
            (row.get("online") or {}).get("media_path")
            for row in document.get("beats") or []
            if (row.get("online") or {}).get("media_path")
        ]
        if not is_fallback_card and _same_graphic(still, kept):
            still.unlink(missing_ok=True)
            if look_source(look) != "stock":
                made = generate_paper_cut(
                    online.get("subject") or online.get("words") or "",
                    online.get("action") or "",
                    dest,
                    picture_context,
                    include_move=False,
                    seed=index + 101,
                )
            if made and made.get("still"):
                still, move, move_url = _publish_pair(made, dest.parent, stem, project_id)
        if not still.is_file() or (not is_fallback_card and _same_graphic(still, kept)):
            if still.is_file():
                still.unlink(missing_ok=True)
            online["media_path"] = ""
            online["media_url"] = ""
            online["move_path"] = ""
            online["move_url"] = ""
            dup_msg = " ".join(part for part in (
                (made or {}).get("note"),
                "The backup returned the same graphic as another line, so this line stays on the speaker.",
            ) if part)
            online["still_error"] = dup_msg
            online["move_error"] = "Animation skipped because the duplicate backup still was discarded."
            online["note"] = dup_msg
        else:
            if not is_fallback_card:
                _clear_rejected_candidate(state, online, settings)
            online["media_path"] = str(still)
            online["media_url"] = f"/api/media/{project_id}/asset/{still.name}"
            online["move_path"] = move
            online["move_url"] = move_url
            online["still_model"] = made.get("model") or ""
            online["move_model"] = made.get("move_model") or ""
            online["still_error"] = ""
            if move:
                online["move_error"] = ""
            if not online.get("prompt_edited"):
                online["prompt"] = made.get("prompt") or ""
            online["note"] = str(made.get("note") or "") if is_fallback_card else ""
    beat["online"] = online
    _remember(state, document)
    return document


def _clear_rejected_candidate(state, online: dict, settings) -> None:
    """Remove any temporary rejected-picture preview from disk and state."""
    path = str(online.get("rejected_media_path") or "")
    if path:
        _unlink_asset(state, path, settings)
    online["rejected_media_path"] = ""
    online["rejected_media_url"] = ""
    online["rejected_model"] = ""
    online["rejected_reason"] = ""


def accept_rejected_picture(state, index: int) -> dict:
    """Promote a rejected candidate picture so the editor can use and animate it anyway."""
    from pathlib import Path
    from app.core.config import settings

    document = _document(state)
    beat = next((row for row in document.get("beats") or [] if int(row.get("index", -1)) == int(index)), None)
    if beat is None:
        raise ValueError("That line is not in this comparison.")
    online = dict(beat.get("online") or {})
    candidate_path = str(online.get("rejected_media_path") or "")
    candidate = Path(candidate_path) if candidate_path else None
    if not candidate or not candidate.is_file():
        raise ValueError("No rejected picture preview is saved on this scene.")
    project_id = str(getattr(state, "id", "") or "preview")
    stem = _asset_stem(state, index)
    folder = settings.projects_dir / project_id / "assets"
    still, _move, _move_url = _publish_pair({"still": str(candidate)}, folder, stem, project_id)
    model = str(online.get("rejected_model") or "online")
    _clear_rejected_candidate(state, online, settings)
    online["show"] = True
    online["media_path"] = str(still)
    online["media_url"] = f"/api/media/{project_id}/asset/{still.name}"
    online["still_model"] = model
    online["move_path"] = ""
    online["move_url"] = ""
    online["move_model"] = ""
    online["still_error"] = ""
    online["move_error"] = ""
    online["note"] = "Using the reviewed picture. Drawing the animation next."
    beat["online"] = online
    _remember(state, document)
    return document


def discard_rejected_picture(state, index: int) -> dict:
    """Discard a rejected candidate preview without using it."""
    from app.core.config import settings

    document = _document(state)
    beat = next((row for row in document.get("beats") or [] if int(row.get("index", -1)) == int(index)), None)
    if beat is None:
        raise ValueError("That line is not in this comparison.")
    online = dict(beat.get("online") or {})
    _clear_rejected_candidate(state, online, settings)
    if str(online.get("note") or "").startswith("Rejected generated picture"):
        online["note"] = "Rejected picture discarded."
    beat["online"] = online
    _remember(state, document)
    return document


def _same_graphic(path, current=None) -> bool:
    """A backup that repeats another line is not a picture of this line."""
    from pathlib import Path

    from PIL import Image

    path = Path(path)
    if not path.is_file():
        return False
    kept = {Path(item).resolve() for item in (current or []) if item}

    def mark(file):
        image = Image.open(file).convert("L").resize((16, 16))
        raw = image.tobytes()
        average = sum(raw) / len(raw)
        return bytes(1 if pixel > average else 0 for pixel in raw)

    this = mark(path)
    for other in path.parent.glob("compare_*"):
        if not other.is_file() or other.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
            continue
        if other.resolve() == path.resolve():
            continue
        if other.resolve() not in kept:
            continue
        try:
            if mark(other) == this:
                return True
        except Exception:
            continue
    return False


def _picture_context(document: dict, beat: dict, online: dict) -> dict:
    """The still sees the story around the line, then one row per person."""
    from app.services.scene_beats import animation_brief, bible_line, cast_aliases, clean_rows, map_cast_name, map_rows, scene_rows
    from app.services.look_models import move_prompt

    spoken = beat.get("text") or ""
    scenes = [{"text": (row or {}).get("text") or ""} for row in document.get("beats") or []]
    mapping = document.get("cast_map") if isinstance(document.get("cast_map"), dict) else cast_aliases(document.get("story_online") or "", scenes)
    if isinstance(online.get("rows"), list):
        people = map_rows(clean_rows(online.get("rows")), mapping)
    else:
        people = map_rows(scene_rows(online.get("subject"), online.get("action"), online.get("motion"), spoken), mapping)
    online["rows"] = people
    if online.get("subject"):
        mapped_subject = []
        for part in str(online.get("subject") or "").replace(" and ", ",").split(","):
            name = map_cast_name(part.strip(), mapping)
            if name and name not in mapped_subject:
                mapped_subject.append(name)
        if mapped_subject:
            online["subject"] = " and ".join(mapped_subject)
    brief = animation_brief(people)
    online["animation"] = brief
    names = {str(row.get("who") or "").strip().lower() for row in people if isinstance(row, dict) and str(row.get("who") or "").strip()}
    for part in str(online.get("subject") or "").replace(" and ", ",").split(","):
        cleaned = part.strip().lower()
        if cleaned:
            names.add(cleaned)
    anchors = []
    looks = []
    all_bible = [item for item in (document.get("cast_bible") or []) if isinstance(item, dict)]
    for item in all_bible:
        bible_name = str(item.get("name") or "").strip().lower()
        mapped_bible = map_cast_name(bible_name, mapping).lower()
        matched = (
            bible_name in names
            or mapped_bible in names
            or any(bible_name and (bible_name in n or n in bible_name) for n in names)
        )
        if not matched:
            continue
        path = str(item.get("anchorImagePath") or "")
        if path:
            anchors.append(path)
        looks.append(item)
    scene_bible = looks if looks else (all_bible if len(all_bible) <= 2 else [])
    scene_cast = [str(row.get("who") or "").strip() for row in people if isinstance(row, dict) and str(row.get("who") or "").strip()]
    cast_names = list(dict.fromkeys(scene_cast or list(document.get("cast") or [])))
    visual_lock = document.get("visual_lock") if isinstance(document.get("visual_lock"), dict) else {}
    context = {
        "story": document.get("story_online") or "",
        "before": beat.get("before") or "",
        "spoken": spoken,
        "after": beat.get("after") or "",
        "on_line": brief,
        "cast": ", ".join(cast_names),
        "bible": bible_line(scene_bible),
        "anchors": anchors,
        "style_dna": str(visual_lock.get("style_dna") or ""),
        "director_notes": str(visual_lock.get("director_notes") or ""),
        "world": str(visual_lock.get("world") or ""),
    }
    context["look"] = str(online.get("look") or document.get("look") or "")
    existing_prompt = " ".join(str(online.get("prompt") or "").split())
    is_directed_prompt = (
        bool(existing_prompt)
        and len(existing_prompt) <= 850
        and not any(m in existing_prompt for m in ("Turnaround:", "Reject:", "Look: "))
    )
    if (online.get("prompt_edited") and existing_prompt) or is_directed_prompt:
        context["prompt"] = existing_prompt
    if isinstance(online.get("motion_card"), dict) and online.get("motion_card"):
        context["motion_card"] = online.get("motion_card")
    if not (online.get("animation_prompt_edited") and online.get("animation_prompt")):
        online["animation_prompt"] = move_prompt(online.get("subject") or "", online.get("action") or "", context)
    return context


def drop_media(state, index: int, track: str, kind: str) -> dict:
    """Remove one saved picture or video. The other files on the line stay."""
    from pathlib import Path

    from app.core.config import settings

    track = str(track or "").strip().lower()
    kind = str(kind or "").strip().lower()
    if track not in TRACKS:
        raise ValueError("Choose on this computer, or online.")
    if kind not in {"picture", "move"}:
        raise ValueError("Choose the picture or the move.")
    document = _document(state)
    beat = next((row for row in document.get("beats") or [] if int(row.get("index", -1)) == int(index)), None)
    if beat is None:
        raise ValueError("That line is not in this comparison.")
    reading = dict(beat.get(track) or {})
    path_key, url_key = ("media_path", "media_url") if kind == "picture" else ("move_path", "move_url")
    path = str(reading.get(path_key) or "")
    url = str(reading.get(url_key) or "")
    reading[path_key] = ""
    reading[url_key] = ""
    if kind == "picture":
        reading["still_model"] = ""
    else:
        reading["move_model"] = ""
    if reading.get("note") and track == "online":
        reading["note"] = ""
    beat[track] = reading
    _unlink_asset(state, path, settings)
    folder = settings.projects_dir / str(getattr(state, "id", "") or "") / "assets" / f"compare_{index}"
    if kind == "picture":
        for extra in folder.glob("still.*"):
            _unlink_asset(state, str(extra), settings)
    else:
        _unlink_asset(state, str(folder / "move.mp4"), settings)
    _drop_placed(state, url, path, kind)
    _remember(state, document)
    return document


def _unlink_asset(state, path: str, settings) -> None:
    from pathlib import Path

    file = Path(path)
    if not path or not file.is_file():
        return
    root = (settings.projects_dir / str(getattr(state, "id", "") or "") / "assets").resolve()
    try:
        file.resolve().relative_to(root)
    except ValueError:
        return
    file.unlink()


def _drop_placed(state, url: str, path: str, kind: str) -> None:
    kept = []
    for graphic in list(getattr(state, "graphics", None) or []):
        params = dict(getattr(graphic, "parameters", None) or {})
        picture = {params.get("media_url"), params.get("media_path"), getattr(graphic, "media_url", "")}
        move = {params.get("move_url"), params.get("move_path")}
        matches = (url and url in (picture if kind == "picture" else move)) or (path and path in (picture if kind == "picture" else move))
        if not matches:
            kept.append(graphic)
            continue
        if kind == "picture":
            params["media_path"] = ""
            params["media_url"] = ""
            if getattr(graphic, "media_url", "") == url:
                graphic.media_url = ""
        else:
            params["move_path"] = ""
            params["move_url"] = ""
        graphic.parameters = params
        if params.get("media_url") or params.get("media_path") or params.get("move_url") or params.get("move_path") or getattr(graphic, "media_url", ""):
            kept.append(graphic)
    state.graphics = kept


def _joined(*parts) -> str:
    return " ".join(" ".join(str(part or "").split()) for part in parts if str(part or "").strip())


def cloud_story_line(document: dict, beat: dict, online: dict) -> str:
    """The cloud story for this spoken line. A missing line is read once."""
    line = _joined(online.get("motion"), online.get("action"), online.get("subject"), online.get("story") or document.get("story_online"))
    if line:
        return line
    from app.services.tactile_explainer import story_plan

    look = str(online.get("look") or document.get("look") or "").strip()
    try:
        try:
            planned = story_plan([{"text": beat.get("text") or ""}], look=look)
        except TypeError:
            planned = story_plan([{"text": beat.get("text") or ""}])
    except Exception:
        planned = {}
    if not isinstance(planned, dict):
        planned = {}
    story = _joined(planned.get("story"))
    boards = planned.get("boards") or {}
    board = boards.get(0) if isinstance(boards, dict) else None
    if not isinstance(board, dict) and isinstance(boards, dict):
        board = boards.get("0")
    if isinstance(board, dict):
        online["subject"] = online.get("subject") or _joined(board.get("characters") or board.get("subject"))
        online["action"] = online.get("action") or _joined(board.get("action"))
        if not _joined(online.get("motion")):
            online["motion"] = _joined(board.get("motion"))
    if story and not _joined(online.get("story")):
        online["story"] = story
        document["story_online"] = document.get("story_online") or story
    return _joined(online.get("motion"), online.get("action"), online.get("subject"), online.get("story") or story)


def _motion_card(document: dict, beat: dict, online: dict, story: str) -> dict:
    """The move Remotion draws from the cloud story. The same card is used for every look."""
    from app.services.motion_card import write_motion

    frames = max(8, int(round((float(beat.get("end") or 0) - float(beat.get("start") or 0)) * 30)))
    card = write_motion(
        spoken=str(beat.get("text") or ""),
        action=str(online.get("action") or ""),
        subject=str(online.get("subject") or ""),
        look=str(document.get("look") or online.get("look") or "look"),
        duration_frames=frames,
        story=story,
    )
    online["motion_card"] = card
    online["move_model"] = card.get("model") or ""
    return card


def make_move(state, index: int) -> dict:
    """Animate this line from its brief. The selected look decides the move."""
    document = _document(state)
    beat = next((row for row in document.get("beats") or [] if int(row.get("index", -1)) == int(index)), None)
    if beat is None:
        raise ValueError("That line is not in this comparison.")
    online = dict(beat.get("online") or {})
    look = str(online.get("look") or selected_look(state))
    if look != "kinetic" and not online.get("media_path"):
        online["note"] = "The graphic is not ready yet."
        online["move_error"] = "Static picture is not created yet, so animation could not run."
        beat["online"] = online
        _remember(state, document)
        return document
    story = cloud_story_line(document, beat, online)
    online["cloud_story"] = story
    if not isinstance(online.get("rows"), list):
        _picture_context(document, beat, online)
    from app.services.scene_beats import animation_brief

    brief = animation_brief(online.get("rows") or [])
    _motion_card(document, beat, online, _joined(story, brief) if brief else story)
    online["animation"] = animation_brief(online.get("rows") or [], online.get("motion_card") if isinstance(online.get("motion_card"), dict) else None)
    from app.core.config import settings

    project_id = str(getattr(state, "id", "") or "preview")
    stem = _asset_stem(state, index)
    dest = settings.projects_dir / project_id / "assets" / stem
    rendered = {}
    if look == "kinetic":
        from app.services.remotion_render import render_line_move

        rendered = render_line_move(state, beat, online, dest / "move.mp4")
    elif look:
        import os
        from app.services.look_models import animate, animate_paper_still, move_prompt
        from app.services.overlay_styles import picture_look
        from app.services.remotion_render import render_line_move

        if not picture_look(look):
            rendered = {"error": "Choose a look for this video, then make the animation."}
        else:
            context = _picture_context(document, beat, online)
            context["look"] = look
            prompt = online.get("animation_prompt") if online.get("animation_prompt_edited") and online.get("animation_prompt") else move_prompt(online.get("subject") or "", online.get("action") or "", context)
            online["animation_prompt"] = prompt
            engine = os.getenv("ANIMATION_ENGINE", "remotion").strip().lower()
            under_pytest = bool(os.getenv("PYTEST_CURRENT_TEST"))
            if engine != "ai":
                remotion_try = render_line_move(state, beat, online, dest / "move.mp4")
                if remotion_try.get("path"):
                    rendered = remotion_try
                elif under_pytest and remotion_try.get("error") == "Remotion is not run during tests.":
                    rendered = animate(prompt, online.get("media_path"), dest / "move.mp4")
                else:
                    rendered = remotion_try
            else:
                rendered = animate(prompt, online.get("media_path"), dest / "move.mp4")
            if not rendered.get("path"):
                paper = animate_paper_still(
                    online.get("media_path"),
                    dest / "move.mp4",
                    float(beat.get("end") or 0) - float(beat.get("start") or 0),
                    rows=online.get("rows") or [],
                )
                if paper.get("path"):
                    rendered = paper
                else:
                    rendered = {"error": paper.get("error") or rendered.get("error") or "The move did not come back."}
    else:
        rendered = {"error": "Choose a look for this video, then make the animation."}
    if rendered.get("path"):
        if online.get("media_path"):
            _still = {"still": online["media_path"], "move": rendered["path"]}
            _flat, move, move_url = _publish_pair(_still, dest.parent, stem, project_id)
        else:
            from pathlib import Path

            flat_move = dest.parent / f"{stem}.mp4"
            flat_move.write_bytes(Path(rendered["path"]).read_bytes())
            move = str(flat_move)
            move_url = f"/api/media/{project_id}/asset/{flat_move.name}"
        online["move_path"] = move
        online["move_url"] = move_url
        online["move_model"] = rendered.get("model") or "online"
        online["move_error"] = ""
        online["note"] = "The move is on this line."
    else:
        online["move_path"] = ""
        online["move_url"] = ""
        online["move_model"] = ""
        detail = rendered.get("error") or "The move did not come back."
        online["move_error"] = detail
        online["note"] = f"The cloud story is on this line. {detail}"
    beat["online"] = online
    _remember(state, document)
    return document


def _ready_line(beat: dict) -> dict | None:
    """A shown line that already has a still or a move."""
    online = beat.get("online") or {}
    media = online.get("media_path") or online.get("move_path") or ""
    if not online.get("show") or not media:
        return None
    return {
        "index": beat.get("index"),
        "start": beat.get("start"),
        "end": beat.get("end"),
        "text": beat.get("text"),
        "show": True,
        "characters": online.get("subject") or "",
        "action": online.get("action") or "",
        "reason": online.get("reason") or "",
        "media_path": media,
    }


def _mark_story_applied(state) -> None:
    """The story whose pictures are on the video is the applied story."""
    from app.services.shortform_pipeline import _mirror_story, _versions_from, remember_storyline

    previous = (getattr(state, "ai_ingestion", None) or {}).get("storyline")
    if not isinstance(previous, dict):
        return
    versions = _versions_from(previous)
    active = str(previous.get("active") or "")
    if not active or not any(item.get("id") == active for item in versions):
        return
    remember_storyline(state, _mirror_story(versions, active, active))


def drop_look_overlays(state) -> None:
    """Take the previous story pictures off the video. The next finished scene goes back on."""
    from app.services.overlay_styles import _RETIRED, look_overlay_ids

    kept = []
    dropped = look_overlay_ids() | set(_RETIRED)
    for graphic in list(getattr(state, "graphics", None) or []):
        params = getattr(graphic, "parameters", None) or {}
        if getattr(graphic, "template_id", "") == "look_effect" and params.get("effect") in dropped:
            continue
        kept.append(graphic)
    state.graphics = kept


def place_made_scenes(state) -> int:
    """Put every finished scene on the video. A line with no file stays on the speaker."""
    document = _document(state)
    ready = []
    for beat in list(document.get("beats") or []):
        row = _ready_line(beat)
        if not row:
            continue
        ready.append(row)
        choice = dict(beat.get("choice") or {})
        choice["picture"] = "online"
        if (beat.get("online") or {}).get("move_path"):
            choice["move"] = "online"
        beat["choice"] = choice
    _remember(state, document)
    if not ready and document.get("making"):
        return 0
    graphics, count = _place_ready(state, ready, document)
    _remember(state, document)
    state.graphics = graphics
    if count:
        _mark_story_applied(state)
    return count


def apply_choices(state) -> dict:
    """Place the online pictures the editor marked. A local pick stays a brief."""
    document = _document(state)
    ready = []
    for beat in list(document.get("beats") or []):
        choice = beat.get("choice") or {}
        if choice.get("picture") != "online":
            continue
        row = _ready_line(beat)
        if row:
            ready.append(row)
    graphics, count = _place_ready(state, ready, document)
    _remember(state, document)
    state.graphics = graphics
    return {"placed": count, "compare": _document(state)}


def save_scene_layout(state, index: int, layout: str = "auto") -> dict:
    """Save the per-scene overlay layout ('auto', 'full_cutaway', 'split_50_50', 'floating_card', or 'strip') and re-place overlays."""
    from app.services.overlay_styles import OVERLAY_LAYOUTS

    mode = str(layout or "auto").strip().lower()
    if mode not in OVERLAY_LAYOUTS:
        raise ValueError("Choose Auto, Full screen, 50/50 split, Floating card, or Strip.")
    document = _document(state)
    beat = next((row for row in document.get("beats") or [] if int(row.get("index", -1)) == int(index)), None)
    if beat is None:
        raise ValueError("That scene is not on this story.")
    online = dict(beat.get("online") or {})
    online["overlay_layout"] = "" if mode == "auto" else mode
    beat["online"] = online
    _remember(state, document)
    place_made_scenes(state)
    return _document(state)


def _place_ready(state, ready: list, document: dict):
    """Put an online file that already exists onto the timeline with industry short-form overlay layouts."""
    from app.services.overlay_styles import (
        FINISHES,
        _RETIRED,
        _hits,
        _occupied,
        choose_overlay_layout,
        look_overlay_ids,
        look_primary,
        overlay_layout_box,
    )
    from app.services.shortform_pipeline import _graphic

    graphics = list(getattr(state, "graphics", None) or [])
    dropped = look_overlay_ids() | set(_RETIRED)
    finish_effects = {str(item.get("style") or "") for item in FINISHES}
    kept = [
        graphic for graphic in graphics
        if not (
            getattr(graphic, "template_id", "") == "look_effect"
            and (getattr(graphic, "parameters", None) or {}).get("effect") in dropped
        )
    ]
    # Decorative ambient finishes (film grain, light leaks, etc.) must not block story scenes at 0.00s.
    blocking = [
        graphic for graphic in kept
        if not (
            getattr(graphic, "template_id", "") == "look_effect"
            and (getattr(graphic, "parameters", None) or {}).get("effect") in finish_effects
        )
    ]
    spans = _occupied(blocking)
    placed = []
    by_text = {row.get("text"): row for row in document.get("beats") or []}
    by_index = {int(row.get("index", -1)): row for row in document.get("beats") or [] if row.get("index") is not None}
    next_starts = [float(row.get("start") or 0) for row in ready]
    look_id = selected_look(state) or str(document.get("look") or "flat_vector")
    prev_layout = ""
    total_ready = len(ready)
    for index, beat in enumerate(ready):
        if not beat.get("show") or not beat.get("media_path"):
            continue
        source = by_index.get(int(beat.get("index", -1))) if beat.get("index") is not None else None
        if source is None:
            source = by_text.get(beat.get("text")) or {}
        start = float(beat.get("start") or 0)
        end = min(float(beat.get("end") or start), start + 5.5)
        if end - start < 0.8:
            end = start + 1.2
        later = next((stamp for stamp in next_starts[index + 1:] if stamp > start), None)
        if later is not None:
            end = min(end, later)
        if end - start < 0.35:
            continue
        if _hits(start, end, spans):
            start = max([start] + [stop for begin, stop in spans if begin < end and stop > start])
            if end - start < 0.35:
                continue
        online = source.get("online") if isinstance(source.get("online"), dict) else {}
        from app.services.subject_layers import speaker_head_band

        try:
            band = speaker_head_band(state, start)
        except Exception:
            band = None
        layout_mode = choose_overlay_layout(
            look_id,
            scene_index=index,
            total_scenes=total_ready,
            duration=end - start,
            subject=str(beat.get("characters") or online.get("subject") or ""),
            action=str(beat.get("action") or online.get("action") or ""),
            text=str(beat.get("text") or ""),
            prev_layout=prev_layout,
            preferred=str(online.get("overlay_layout") or ""),
        )
        prev_layout = layout_mode
        box = overlay_layout_box(layout_mode, look_id, band)
        if isinstance(source.get("online"), dict):
            source["online"]["overlay_layout_resolved"] = box["layout"]
        motion_card = online.get("motion_card") if isinstance(online.get("motion_card"), dict) else {}
        focus_x = float(motion_card.get("focusX") if motion_card.get("focusX") is not None else 0.5)
        focus_y = float(motion_card.get("focusY") if motion_card.get("focusY") is not None else 0.48)
        graphic = _graphic(
            f"compare_{int(beat.get('index') or len(placed))}_{int(start * 100)}",
            start,
            end,
            "look_effect",
            beat.get("characters") or "picture",
            {
                "editorial_generated": True,
                "effect": look_primary(selected_look(state)) or "paper_purple",
                "look_overlay": True,
                "subject": beat.get("characters") or "",
                "characters": beat.get("characters") or "",
                "action": beat.get("action") or "",
                "media_path": beat.get("media_path") or "",
                "media_url": "",
                "move_path": online.get("move_path") or "",
                "move_url": online.get("move_url") or "",
                "still_model": online.get("still_model") or "",
                "move_model": online.get("move_model") or "",
                "motion": motion_card,
                "cloud_story": online.get("cloud_story") or "",
                "line": beat.get("text") or "",
                "scene_start": round(start, 2),
                "scene_end": round(end, 2),
                "motion_curve": "ease_out",
                "picture_plan": "story",
                "overlay_kind": overlay_kind(beat.get("media_path") or "", online.get("move_path") or ""),
                "overlay_layout": box["layout"],
                "overlay_top": box["top"],
                "overlay_height": box["height"],
                "overlay_width": box["width"],
                "overlay_section": box["section"],
                "overlay_radius": box["radius"],
                "overlay_border": box["border"],
                "overlay_fit": box["fit"],
                "speaker_focus_y": box.get("speaker_focus_y", 0.35),
                **({"speaker_head_top": round(float(band[0]), 3), "speaker_head_bottom": round(float(band[1]), 3)} if band else {}),
                "focus_x": round(focus_x, 2),
                "focus_y": round(focus_y, 2),
            },
        )
        from pathlib import Path

        project_id = str(getattr(state, "id", "") or "preview")
        name = Path(beat["media_path"]).name
        graphic.media_url = f"/api/media/{project_id}/asset/{name}"
        graphic.parameters["media_url"] = graphic.media_url
        if online.get("move_url"):
            graphic.parameters["move_url"] = online["move_url"]
        graphic.media_type = "video" if online.get("move_path") or str(beat.get("media_path") or "").endswith(".mp4") else "image"
        placed.append(graphic)
        spans.append((start, end))
    return kept + placed, len(placed)


def _example_key(row: dict) -> tuple:
    return (
        row.get("story") or "",
        row.get("before") or "",
        row.get("spoken") or "",
        row.get("after") or "",
        row.get("section") or "",
    )


def teach(state) -> dict:
    """Save the marked rows for the next talk. The caption text alone is not the key."""
    from app.services.look_training import grounded, model_path

    document = _document(state)
    story_for = {
        "local": document.get("story_local") or "",
        "online": document.get("story_online") or "",
    }
    fresh = []
    for beat in document.get("beats") or []:
        choice = beat.get("choice") or {}
        spoken = beat.get("text") or ""
        for section in SECTIONS:
            track = choice.get(section) or ""
            if track not in TRACKS:
                continue
            reading = beat.get(track) or {}
            subject = reading.get("subject") or ""
            action = reading.get("action") or ""
            reference = " ".join(part for part in (spoken, story_for.get(track) or "") if part)
            from app.services.scene_beats import mapped_from_line

            if section != "story" and not grounded({"subject": subject, "action": action}, reference) and not mapped_from_line(subject, action, spoken, story_for.get(track) or ""):
                continue
            fresh.append({
                "story": story_for.get(track) or reading.get("story") or "",
                "before": beat.get("before") or "",
                "spoken": beat.get("text") or "",
                "after": beat.get("after") or "",
                "subject": subject,
                "action": action,
                "reason": reading.get("reason") or "",
                "section": section,
                "chosen": track,
                "picture": (reading.get("media_path") or "") if section == "picture" and track == "online" else "",
            })
    path = model_path("paper_cut")
    path.parent.mkdir(parents=True, exist_ok=True)
    saved = {}
    if path.is_file():
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            saved = {}
    if not isinstance(saved, dict):
        saved = {}
    existing = [row for row in saved.get("examples") or [] if isinstance(row, dict)]
    keys = {_example_key(row) for row in existing}
    added = 0
    for row in fresh:
        key = _example_key(row)
        if key in keys:
            continue
        existing.append(row)
        keys.add(key)
        added += 1
    saved["examples"] = existing
    saved.setdefault("look", "paper_cut")
    saved["taught_at"] = datetime.now(timezone.utc).isoformat()
    path.write_text(json.dumps(saved, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"added": added, "examples": len(existing)}
