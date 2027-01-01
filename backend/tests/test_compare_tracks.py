"""The same spoken line in two stories stays two examples. The first reading places the picture."""
import json
from types import SimpleNamespace

from PIL import Image


def _caption(start, end, text):
    return SimpleNamespace(start=start, end=end, text=text, translated_text=text)


def _state(story_id="talk"):
    return SimpleNamespace(
        id=story_id,
        captions=[
            _caption(0.2, 2.4, "when you walk into a room, greet everyone in it"),
            _caption(3.0, 5.2, "get up and offer your seat"),
        ],
        graphics=[
            SimpleNamespace(id="title", template_id="kinetic_typography", start=0.2, end=2.0, title="Title", parameters={}),
        ],
        ai_ingestion={},
        settings=SimpleNamespace(picture_plan="story", overlay_choice_made=True, overlay_styles=["paper_purple", "sfx"]),
    )


def _plans():
    plans = [
        {
            "story": "A guest walks into a room.",
            "why": "The visit comes first.",
            "boards": {
                0: {"show": True, "characters": "room", "action": "walk", "kind": "picture", "reason": "The line names a room."},
                1: {"show": False, "kind": "speaker", "reason": "The seat stays for the next idea."},
            },
        },
        {
            "story": "A student gives up a seat.",
            "why": "The offer is the point.",
            "boards": {
                0: {"show": True, "characters": "room", "action": "greet", "kind": "picture", "reason": "This story greets the room."},
                1: {"show": True, "characters": "seat", "action": "offer", "kind": "picture", "reason": "The line names a seat."},
            },
        },
    ]

    def plan(_lines):
        return plans.pop(0)

    return plan


def _animate_file(prompt, still_path, output_path):
    from pathlib import Path

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(b"video-from-the-model-padding-32b")
    return {"path": str(output), "model": "veo-3.1-generate-preview"}


def _paper_file(subject, action, dest, context=None, include_move=True, seed=0):
    from pathlib import Path
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    still = dest / "still.png"
    move = dest / "move.mp4"
    image = Image.new("RGBA", (16, 16), (59, 110, 156, 255))
    mark = sum(str(getattr(dest, "name", subject)).encode()) % 256
    image.putpixel((mark % 16, (mark // 16) % 16), (12, 12, 12, 255))
    image.save(still)
    move.write_bytes(b"video")
    return {
        "still": str(still),
        "model": "gemini-3.1-flash-image",
        "move": str(move),
        "move_model": "veo-3.1-generate-preview",
        "prompt": f"{subject} {action} {(context or {}).get('story', '')}".strip(),
    }


def test_the_same_caption_in_two_stories_is_not_one_picture(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.tactile_explainer.story_plan", _plans())
    monkeypatch.setattr("app.services.look_models.generate_paper_cut", _paper_file)
    monkeypatch.setattr("app.services.look_models.animate", _animate_file)
    from app.services.compare_tracks import build_compare, choose, teach
    from app.services.look_models import paper_prompt

    first = _state("visit")
    second = _state("class")
    build_compare(first)
    build_compare(second)
    placed = len(first.graphics)
    choose(first, 0, "picture", "online")
    choose(second, 0, "picture", "online")
    assert first.graphics[0].template_id == "kinetic_typography"
    assert any(item.template_id == "look_effect" for item in first.graphics)
    assert len(first.graphics) == placed
    teach(first)
    taught = teach(second)
    assert taught["added"] >= 1
    saved = json.loads((tmp_path / "look_models" / "paper_cut.json").read_text(encoding="utf-8"))
    pictures = [row for row in saved["examples"] if row["section"] == "picture" and row["spoken"].startswith("when you walk")]
    stories = {row["story"] for row in pictures}
    assert "A guest walks into a room." in stories
    assert "A student gives up a seat." in stories
    assert len(pictures) == 2
    prompt = paper_prompt("seat", "offer", {"story": "A different afternoon.", "spoken": "when you walk into a room, greet everyone in it"})
    assert "Another talk" in prompt
    assert "this story is different" in prompt
    assert "A different afternoon." in prompt
    again = teach(second)
    assert again["added"] == 0
    from app.services.look_training import train_lines
    train_lines(
        ["when you walk into a room, greet everyone in it", "get up and offer your seat"],
        "paper_cut",
    )
    kept = json.loads((tmp_path / "look_models" / "paper_cut.json").read_text(encoding="utf-8"))
    assert len([row for row in kept["examples"] if row["section"] == "picture"]) == 2
    assert "pairs" in kept


def test_use_on_this_video_places_only_the_online_picture(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.tactile_explainer.story_plan", _plans())
    monkeypatch.setattr("app.services.look_models.generate_paper_cut", _paper_file)
    monkeypatch.setattr("app.services.look_models.animate", _animate_file)
    from app.services.compare_tracks import apply_choices, build_compare, choose, make_picture

    online = _state("visit")
    build_compare(online)
    choose(online, 0, "picture", "online")
    make_picture(online, 0)
    placed = apply_choices(online)
    assert placed["placed"] == 1
    picture = [item for item in online.graphics if item.template_id == "look_effect"]
    assert picture[0].parameters["effect"] == "paper_purple"
    assert picture[0].parameters["media_path"].endswith("compare_0.png")
    assert picture[0].media_url == "/api/media/visit/asset/compare_0.png"
    assert picture[0].parameters["move_url"] == "/api/media/visit/asset/compare_0.mp4"
    assert picture[0].parameters["move_path"].endswith("compare_0.mp4")
    assert any(item.template_id == "kinetic_typography" for item in online.graphics)

    local = _state("class")
    build_compare(local)
    assert any(item.template_id == "look_effect" for item in local.graphics)
    choose(local, 0, "picture", "local")
    choose(local, 1, "picture", "local")
    stayed = apply_choices(local)
    assert stayed["placed"] == 0
    assert [item.template_id for item in local.graphics] == ["kinetic_typography"]


def test_an_edited_speaker_line_makes_a_picture(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.tactile_explainer.story_plan", _plans())
    monkeypatch.setattr("app.services.look_models.generate_paper_cut", _paper_file)
    monkeypatch.setattr("app.services.look_models.animate", _animate_file)
    from app.services.compare_tracks import build_compare, make_picture

    state = _state("seat")
    build_compare(state)
    skipped = make_picture(state, 1)
    assert skipped["beats"][1]["online"]["media_path"] == ""
    assert "characters" in skipped["beats"][1]["online"]["note"]

    made = make_picture(state, 1, {"subject": "seat", "action": "offer", "words": "seat", "motion": "stands"})
    online = made["beats"][1]["online"]
    assert online["show"] is True
    assert online["media_path"].endswith("compare_1.png")
    assert online["move_url"].endswith("compare_1.mp4")
    assert online["note"] == ""
    story = state.ai_ingestion["storyline"]["beats"][1]
    assert story["characters"] == "seat"
    assert story["show"] is True
    assert story["kind"] == "picture"


def test_a_missing_graphic_is_told_on_the_line(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.tactile_explainer.story_plan", _plans())
    monkeypatch.setattr("app.services.look_models.generate_paper_cut", lambda *a, **k: {"still": "", "error": "The first picture service is over its limit."})
    monkeypatch.setattr("app.services.compare_tracks.find_online_scene", lambda *a, **k: {})
    from app.services.compare_tracks import build_compare, make_picture

    state = _state("busy")
    build_compare(state)
    made = make_picture(state, 0)
    online = made["beats"][0]["online"]
    assert online["media_path"] == ""
    assert "limit" in online["note"]


def test_the_move_is_asked_after_the_graphic(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.tactile_explainer.story_plan", _plans())

    def still_only(subject, action, dest, context=None, include_move=True, seed=0):
        made = _paper_file(subject, action, dest, context)
        made["move"] = ""
        made["move_model"] = ""
        return made

    def veo(_prompt, _still, path):
        from pathlib import Path
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_bytes(b"video")
        return {"path": str(path), "model": "veo-3.1-generate-preview"}

    def drawn(_state, _beat, _online, output):
        from pathlib import Path
        Path(output).parent.mkdir(parents=True, exist_ok=True)
        Path(output).write_bytes(b"remotion-video-bytes-padding-32b!!")
        return {"path": str(output), "model": "remotion"}

    monkeypatch.setattr("app.services.look_models.generate_paper_cut", still_only)
    monkeypatch.setattr("app.services.look_models.animate", veo)
    from app.services.compare_tracks import build_compare, make_move, make_picture

    state = _state("order")
    build_compare(state)
    picture = make_picture(state, 0)
    online = picture["beats"][0]["online"]
    assert online["media_url"].endswith("compare_0.png")
    assert online["move_url"] == ""
    moved = make_move(state, 0)
    online = moved["beats"][0]["online"]
    assert online["move_url"].endswith("compare_0.mp4")
    assert online["move_model"] == "veo-3.1-generate-preview"
    assert "walk" in online["cloud_story"]
    assert "A guest walks into a room." in online["cloud_story"]
    assert online["motion_card"]["ease"] == "ease_out"
    assert online["note"] == "The move is on this line."
    assert "Krea" not in online["note"]


def test_a_missing_cloud_story_is_read_before_the_move(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.tactile_explainer.story_plan", lambda _lines: {"story": "", "why": "", "boards": {}})

    def still_only(*args, **kwargs):
        made = _paper_file(*args, **kwargs)
        made["move"] = ""
        return made

    def drawn(_state, _beat, _online, output):
        from pathlib import Path
        Path(output).parent.mkdir(parents=True, exist_ok=True)
        Path(output).write_bytes(b"remotion-video-bytes-padding-32b!!")
        return {"path": str(output), "model": "remotion"}

    monkeypatch.setattr("app.services.look_models.generate_paper_cut", still_only)
    monkeypatch.setattr("app.services.look_models.animate", _animate_file)
    from app.services.compare_tracks import build_compare, make_move, make_picture

    state = _state("empty-cloud")
    build_compare(state)
    make_picture(state, 0, {"subject": "room", "action": "walk"})
    online = state.ai_ingestion["compare"]["beats"][0]["online"]
    online["subject"] = ""
    online["action"] = ""
    online["motion"] = ""
    online["story"] = ""
    state.ai_ingestion["compare"]["story_online"] = ""
    calls = []

    def planned(_lines):
        calls.append(_lines)
        return {"story": "A guest walks into a room.", "why": "The visit comes first.", "boards": {0: {"characters": "room", "action": "walk", "motion": "rise"}}}

    monkeypatch.setattr("app.services.tactile_explainer.story_plan", planned)
    moved = make_move(state, 0)
    online = moved["beats"][0]["online"]
    assert calls
    assert "rise" in online["cloud_story"]
    assert online["move_url"].endswith(".mp4")
    assert "Krea" not in online["note"]
    assert online["note"] == "The move is on this line."


def _flat_paper(subject, action, dest, context=None, include_move=True, seed=0):
    """Every line gets the same pixels, so a repeat can be rejected."""
    from pathlib import Path

    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    still = dest / "still.png"
    move = dest / "move.mp4"
    Image.new("RGBA", (16, 16), (59, 110, 156, 255)).save(still)
    move.write_bytes(b"video")
    return {
        "still": str(still),
        "move": str(move),
        "model": "test",
        "move_model": "test",
        "prompt": f"{subject} {action}",
    }


def test_a_repeated_backup_graphic_is_not_kept(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.tactile_explainer.story_plan", _plans())
    monkeypatch.setattr("app.services.look_models.generate_paper_cut", _flat_paper)
    monkeypatch.setattr("app.services.look_models.animate", _animate_file)
    from app.services.compare_tracks import build_compare, make_picture

    state = _state("repeat")
    build_compare(state)
    first = make_picture(state, 0)
    assert first["beats"][0]["online"]["media_url"].endswith("compare_0.png")
    second = make_picture(state, 1, {"subject": "room", "action": "walk"})
    online = second["beats"][1]["online"]
    assert online["media_url"] == ""
    assert "same graphic" in online["note"]


def test_a_picture_or_a_move_can_be_deleted_on_its_own(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.tactile_explainer.story_plan", _plans())
    monkeypatch.setattr("app.services.look_models.generate_paper_cut", _paper_file)
    monkeypatch.setattr("app.services.look_models.animate", _animate_file)
    from pathlib import Path

    from app.services.compare_tracks import build_compare, drop_media, make_picture

    state = _state("drop")
    build_compare(state)
    made = make_picture(state, 0)
    online = made["beats"][0]["online"]
    still = Path(online["media_path"])
    move = Path(online["move_path"])
    state.graphics.append(SimpleNamespace(
        id="card",
        template_id="look_effect",
        media_url=online["media_url"],
        parameters={"media_url": online["media_url"], "media_path": online["media_path"], "move_url": online["move_url"], "move_path": online["move_path"]},
    ))
    dropped = drop_media(state, 0, "online", "picture")
    assert dropped["beats"][0]["online"]["media_url"] == ""
    assert dropped["beats"][0]["online"]["move_url"].endswith("compare_0.mp4")
    assert not still.is_file()
    assert move.is_file()
    assert state.graphics[-1].parameters["media_url"] == ""
    assert state.graphics[-1].parameters["move_url"].endswith("compare_0.mp4")
    cleared = drop_media(state, 0, "online", "move")
    assert cleared["beats"][0]["online"]["move_url"] == ""
    assert not move.is_file()
    assert all(getattr(graphic, "id", "") != "card" for graphic in state.graphics)


def test_a_scene_keeps_its_own_words(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.tactile_explainer.story_plan", _plans())
    from app.services.compare_tracks import build_compare, save_scene

    state = _state("scene")
    build_compare(state)
    save_scene(state, 0, {"characters": "guest", "action": "greet", "motion": "rise", "words": "hello"})
    online = state.ai_ingestion["compare"]["beats"][0]["online"]
    assert online["subject"] == "guest"
    assert online["action"] == "greet"
    assert online["motion"] == "rise"
    assert online["words"] == "hello"
    story = state.ai_ingestion["storyline"]
    version = next(row for row in story["versions"] if row["id"] == story["active"])
    scene = next(row for row in version["beats"] if row["index"] == 0)
    assert scene["characters"] == "guest"
    assert scene["label"] == "hello"
    assert scene["rows"][0]["who"] == "guest"
    assert scene["rows"][0]["move"] == "rise"
    assert "guest, slate:" in online["animation"]
    assert story["story"]


def test_saving_on_this_line_rebuilds_look_and_animation_prompts(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.tactile_explainer.story_plan", _plans())
    from app.services.compare_tracks import build_compare, save_scene

    state = _state("scene-prompts")
    state.settings.overlay_choice_made = True
    state.settings.overlay_styles = ["flat_vector"]
    build_compare(state)
    online = state.ai_ingestion["compare"]["beats"][0]["online"]
    online["look"] = "flat_vector"
    online["prompt"] = "OLD STALE LOOK PROMPT with 2 person"
    online["animation_prompt"] = "OLD STALE ANIMATION PROMPT with 2 person"
    online["prompt_edited"] = True
    online["animation_prompt_edited"] = True

    save_scene(
        state,
        0,
        {
            "subject": "Money and Person",
            "action": "Person with money",
            "motion": "money in hand",
            "rows": [
                {
                    "who": "Money and Person",
                    "does": "Person with money",
                    "move": "money in hand",
                    "when": "First, your money or your life.",
                }
            ],
        },
    )
    updated = state.ai_ingestion["compare"]["beats"][0]["online"]
    assert "OLD STALE" not in updated["prompt"]
    assert "OLD STALE" not in updated["animation_prompt"]
    assert "Money and Person" in updated["prompt"]
    assert "Person with money" in updated["prompt"]
    assert "money in hand" in updated["prompt"]
    assert "Flat vector" in updated["prompt"]
    assert "Money and Person" in updated["animation_prompt"]
    assert "money in hand" in updated["animation_prompt"]
    assert "Animate this still." in updated["animation_prompt"]
    assert updated["prompt_edited"] is False
    assert updated["animation_prompt_edited"] is False

    save_scene(state, 0, {"subject": "", "action": "", "motion": "", "words": "", "rows": []})
    cleared = state.ai_ingestion["compare"]["beats"][0]["online"]
    assert cleared["show"] is False
    assert cleared["prompt"] == ""
    assert cleared["animation_prompt"] == ""


def test_a_kinetic_look_does_not_ask_for_a_paper_still(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.tactile_explainer.story_plan", _plans())
    calls = []
    monkeypatch.setattr("app.services.look_models.generate_paper_cut", lambda *args, **kwargs: calls.append(args))
    from app.services.compare_tracks import build_compare, make_picture

    state = _state("type")
    state.settings.overlay_styles = ["kinetic_captions"]
    build_compare(state)
    made = make_picture(state, 0, {"subject": "room", "action": "walk", "words": "greet", "motion": "rise"})
    online = made["beats"][0]["online"]
    assert calls == []
    assert online["look"] == "kinetic"
    assert online["media_path"] == ""
    assert online["prompt"].startswith("Kinetic captions.")
    assert "greet" in online["prompt"]


def test_a_kinetic_look_does_not_draw_a_paper_move(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.tactile_explainer.story_plan", _plans())
    paper_calls = []
    monkeypatch.setattr("app.services.look_models.animate_paper_still", lambda *args, **kwargs: paper_calls.append(args) or {"path": "paper.mp4", "model": "paper"})
    monkeypatch.setattr("app.services.look_models.animate", lambda *args, **kwargs: paper_calls.append(args) or {"error": "paper"})

    def drawn(_state, _beat, _online, output):
        from pathlib import Path

        Path(output).parent.mkdir(parents=True, exist_ok=True)
        Path(output).write_bytes(b"kinetic-move-bytes-padding-32xxxx")
        return {"path": str(output), "model": "remotion"}

    monkeypatch.setattr("app.services.remotion_render.render_line_move", drawn)
    from app.services.compare_tracks import build_compare, make_move, make_picture

    state = _state("kinetic-move")
    state.settings.overlay_styles = ["kinetic_captions"]
    build_compare(state)
    make_picture(state, 0, {"subject": "room", "action": "walk", "words": "greet", "motion": "rise"})
    moved = make_move(state, 0)
    online = moved["beats"][0]["online"]
    assert paper_calls == []
    assert online["look"] == "kinetic"
    assert online["move_model"] == "remotion"
    assert online["move_url"].endswith("compare_0.mp4")


def test_a_first_reading_and_a_retry_make_each_scene(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    plans = _plans()
    monkeypatch.setattr("app.services.tactile_explainer.story_plan", plans)
    calls = []

    def _paper(subject, action, dest, context=None, include_move=True, seed=0):
        calls.append((subject, (context or {}).get("on_line") or ""))
        return _paper_file(subject, action, dest, context, include_move)

    def _move(_state, _beat, _online, output):
        from pathlib import Path

        output = Path(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(b"video")
        return {"path": str(output), "model": "remotion"}

    monkeypatch.setattr("app.services.look_models.generate_paper_cut", _paper)
    monkeypatch.setattr("app.services.look_models.animate", _animate_file)
    from app.services.compare_tracks import build_compare
    from app.services.shortform_pipeline import refresh_storyline

    state = _state("fresh")
    made = build_compare(state)
    shown = [beat for beat in made["beats"] if beat["online"].get("show")]
    assert len(shown) == 1
    assert shown[0]["online"]["rows"]
    assert shown[0]["online"]["move_url"]
    assert any(item.template_id == "look_effect" for item in state.graphics)
    assert state.ai_ingestion["storyline"]["applied"]
    assert any("Move:" in item[1] for item in calls)
    bible = state.ai_ingestion["compare"].get("cast_bible") or []
    assert bible
    placed = next(item for item in state.graphics if item.template_id == "look_effect")
    assert placed.parameters.get("overlay_kind") in {"graphic", "animation", "graphic_and_animation"}
    speaker = next(beat for beat in made["beats"] if not beat["online"].get("show"))
    assert not speaker["online"].get("move_url")
    first_calls = len(calls)
    refresh_storyline(state)
    assert len(calls) > first_calls
    again = state.ai_ingestion["compare"]["beats"]
    shown_again = [beat for beat in again if beat["online"].get("show")]
    assert len(shown_again) == 2
    assert all(beat["online"].get("rows") and beat["online"].get("move_url") for beat in shown_again)
    assert len([item for item in state.graphics if item.template_id == "look_effect"]) == 2
    assert state.ai_ingestion["storyline"]["applied"] == state.ai_ingestion["storyline"]["active"]
    assert state.ai_ingestion["compare"].get("cast_bible")


def test_a_missed_move_animates_the_paper_still(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.tactile_explainer.story_plan", _plans())

    def still_only(subject, action, dest, context=None, include_move=True, seed=0):
        made = _paper_file(subject, action, dest, context)
        made["move"] = ""
        made["move_model"] = ""
        return made

    def paper_move(still_path, output_path, seconds=3.2, rows=None):
        from pathlib import Path

        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(b"paper-move-from-the-still-padding")
        return {"path": str(output), "model": "paper"}

    monkeypatch.setattr("app.services.look_models.generate_paper_cut", still_only)
    monkeypatch.setattr("app.services.look_models.animate", lambda *_args, **_kwargs: {"error": "The move did not come back."})
    monkeypatch.setattr("app.services.look_models.animate_paper_still", paper_move)
    from app.services.compare_tracks import build_compare, make_move, make_picture

    state = _state("found")
    build_compare(state)
    make_picture(state, 0)
    moved = make_move(state, 0)
    online = moved["beats"][0]["online"]
    assert online["move_model"] == "paper"
    assert online["move_url"].endswith("compare_0.mp4")
    assert "walk" in (online.get("animation") or "")
    assert len(online.get("animation_prompt") or "") > len(online.get("prompt") or "")
    assert "Who, Does, Move, and When" in (online.get("animation_prompt") or "")
    assert "On this line." in (online.get("animation_prompt") or "")


def test_the_review_brief_names_the_action_on_the_line():
    from app.services.compare_tracks import scene_review_brief

    brief = scene_review_brief(
        {"rows": [{"who": "guest", "does": "greet everyone", "move": "Wave"}]},
        "when you walk into a room, greet everyone in it",
    )
    assert "greet everyone" in brief
    assert "waving hello" in brief
    assert "when you walk into a room, greet everyone in it" in brief
    assert "story names" in brief
    looked = scene_review_brief(
        {"look": "flat_vector", "rows": [{"who": "guest", "does": "greet everyone", "move": "Wave"}]},
        "when you walk into a room, greet everyone in it",
    )
    assert "Look: Flat vector." in looked
    assert "selected look" in looked


def test_scene_search_starts_with_the_spoken_line():
    from app.services.compare_tracks import scene_queries

    queries = scene_queries(
        {
            "subject": "guest and room",
            "action": "walk",
            "rows": [
                {"who": "guest", "does": "walk into a room", "move": "Walk across", "when": "when you walk into a room"},
                {"who": "guest", "does": "greet everyone", "move": "Wave", "when": "greet everyone in it"},
            ],
        },
        "when you walk into a room, greet everyone in it",
    )
    assert "waving hello" in queries[0]
    assert "when you walk into a room, greet everyone in it" in queries
    assert "guest and room" in " ".join(queries)


def test_a_browser_save_keeps_the_comparison():
    from app.services.shortform_pipeline import carry_storyline
    kept = carry_storyline({"status": "completed"}, {"compare": {"beats": [{"text": "Hello"}]}, "storyline": {"story": "A door.", "versions": [{"id": "a"}]}})
    assert kept["compare"]["beats"][0]["text"] == "Hello"
    assert kept["storyline"]["story"] == "A door."
    making = carry_storyline(
        {"compare": {"making": 0, "beats": [{"text": "Old", "online": {"note": "The graphic did not come back."}}]}},
        {"compare": {"making": 2, "beats": [{"text": "New", "online": {"media_url": "/picture.jpg"}}]}},
    )
    assert making["compare"]["making"] == 2
    assert making["compare"]["beats"][0]["online"]["media_url"] == "/picture.jpg"


def test_a_retry_drops_the_previous_story_pictures():
    from app.services.compare_tracks import drop_look_overlays, place_made_scenes

    previous = SimpleNamespace(
        id="old-look",
        template_id="look_effect",
        start=2.0,
        end=4.0,
        parameters={"effect": "paper_purple", "look_overlay": True, "media_path": "/tmp/old.jpg"},
    )
    title = SimpleNamespace(id="title", template_id="kinetic_typography", start=0.2, end=2.0, parameters={})
    state = _state("retry-drop")
    state.graphics = [title, previous]
    state.ai_ingestion = {"compare": {"making": 1, "beats": []}}
    drop_look_overlays(state)
    assert state.graphics == [title]
    state.graphics = [title, previous]
    assert place_made_scenes(state) == 0
    assert previous in state.graphics


def test_a_letter_free_backup_still_stays_when_the_search_finds_none(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.tactile_explainer.story_plan", _plans())
    monkeypatch.setattr("app.services.compare_tracks.find_online_scene", lambda *_args, **_kwargs: {})
    monkeypatch.setattr("app.services.look_models.animate", _animate_file)

    def backup(subject, action, dest, context=None, include_move=True, seed=0):
        made = _paper_file(subject, action, dest, context, include_move, seed)
        made["model"] = "flux"
        return made

    monkeypatch.setattr("app.services.look_models.generate_paper_cut", backup)
    from app.services.compare_tracks import build_compare

    state = _state("backup-still")
    made = build_compare(state)
    shown = next(beat for beat in made["beats"] if beat["online"].get("show"))
    assert shown["online"]["still_model"] == "flux"
    assert shown["online"]["media_path"]
    assert any(item.template_id == "look_effect" for item in state.graphics)


def test_a_paper_still_is_kept_ahead_of_a_stock_photo(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.tactile_explainer.story_plan", _plans())
    monkeypatch.setattr("app.services.look_models.animate", _animate_file)
    searched = []

    def backup(subject, action, dest, context=None, include_move=True, seed=0):
        made = _paper_file(subject, action, dest, context, include_move, seed)
        made["model"] = "flux"
        return made

    def found(*_args, **_kwargs):
        searched.append(True)
        return {}

    monkeypatch.setattr("app.services.look_models.generate_paper_cut", backup)
    monkeypatch.setattr("app.services.compare_tracks.find_online_scene", found)
    from app.services.compare_tracks import build_compare

    state = _state("paper-ahead")
    made = build_compare(state)
    shown = next(beat for beat in made["beats"] if beat["online"].get("show"))
    assert shown["online"]["still_model"] == "flux"
    assert searched == []


def test_a_short_line_does_not_drop_the_next_scene(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    from app.services.compare_tracks import place_made_scenes

    first = tmp_path / "one.jpg"
    second = tmp_path / "two.jpg"
    first.write_bytes(b"one")
    second.write_bytes(b"two")
    state = _state("short-line")
    state.graphics = []
    state.ai_ingestion = {
        "compare": {
            "beats": [
                {"index": 0, "start": 1.0, "end": 1.4, "text": "Hello there", "online": {"show": True, "media_path": str(first), "subject": "door"}},
                {"index": 1, "start": 1.5, "end": 4.0, "text": "Open the door", "online": {"show": True, "media_path": str(second), "subject": "door"}},
            ]
        }
    }
    assert place_made_scenes(state) == 2
    placed = [item for item in state.graphics if item.template_id == "look_effect"]
    assert len(placed) == 2
    assert placed[0].end <= placed[1].start + 0.001


def test_daughters_use_the_girls_reference_picture(tmp_path):
    from app.services.compare_tracks import _picture_context

    anchor = tmp_path / "girls.jpg"
    anchor.write_bytes(b"girls-anchor")
    document = {
        "story_online": "Parents teach the girls already at three and four.",
        "cast": ["girls"],
        "cast_map": {"daughter": "girls", "daughters": "girls", "girls": "girls"},
        "cast_bible": [{
            "name": "girls",
            "visualDescription": "girls: two small children about three and four. Age: three and four.",
            "anchorImagePath": str(anchor),
        }],
        "beats": [{"text": "So every night our daughters include someone", "before": "", "after": ""}],
    }
    online = {
        "subject": "daughters",
        "action": "Hold",
        "rows": [{"who": "daughters", "does": "Hold", "move": "Hold", "when": "our daughters", "ink": "mustard"}],
    }
    context = _picture_context(document, document["beats"][0], online)
    assert online["rows"][0]["who"] == "girls"
    assert online["subject"] == "girls"
    assert str(anchor) in context["anchors"]
    assert "three and four" in context["bible"]
    assert "girls" in (online.get("animation_prompt") or "")


def test_a_flat_vector_look_draws_the_story_line(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.tactile_explainer.story_plan", _plans())
    seen = []

    def drawn(subject, action, dest, context=None, include_move=True, seed=0):
        seen.append(dict(context or {}))
        return _paper_file(subject, action, dest, context, include_move, seed)

    monkeypatch.setattr("app.services.look_models.generate_paper_cut", drawn)
    monkeypatch.setattr("app.services.look_models.animate", _animate_file)
    from app.services.compare_tracks import build_compare, make_picture

    state = _state("flat")
    state.settings.overlay_styles = ["flat_cartoon", "sfx"]
    build_compare(state)
    made = make_picture(state, 0, {"subject": "room", "action": "walk", "words": "greet", "motion": "rise"})
    online = made["beats"][0]["online"]
    assert online["look"] == "flat_vector"
    assert seen
    assert seen[-1].get("look") == "flat_vector"
    assert online["media_path"]
    picture = [item for item in state.graphics if item.template_id == "look_effect"]
    assert picture
    assert picture[0].parameters["effect"] == "flat_cartoon"


def test_a_stock_look_searches_the_story_line(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.tactile_explainer.story_plan", _plans())
    calls = []
    monkeypatch.setattr("app.services.look_models.generate_paper_cut", lambda *args, **kwargs: calls.append(args))

    def found(project_id, queries, kind, brief):
        from pathlib import Path

        path = tmp_path / "stock.jpg"
        Image.new("RGB", (16, 16), (20, 40, 60)).save(path)
        return {"path": str(path), "model": "pexels", "note": ""}

    monkeypatch.setattr("app.services.compare_tracks.find_online_scene", found)
    from app.services.compare_tracks import build_compare, make_picture

    state = _state("stock")
    state.settings.overlay_styles = ["stock_scene", "sfx"]
    build_compare(state)
    made = make_picture(state, 0, {"subject": "room", "action": "walk", "words": "greet", "motion": "rise"})
    online = made["beats"][0]["online"]
    assert calls == []
    assert online["look"] == "stock"
    assert "stock" in (online.get("prompt") or "")
    assert online["media_path"]
    picture = [item for item in state.graphics if item.template_id == "look_effect"]
    assert picture[0].parameters["effect"] == "stock_scene"


def test_merge_and_divide_keep_the_spoken_words_and_the_captions(monkeypatch):
    monkeypatch.setattr("app.services.tactile_explainer.story_plan", _plans())
    from app.services.compare_tracks import divide_scene, merge_scenes, store_readings

    state = _state("merge-divide")
    store_readings(
        state,
        "A guest walks into a room.",
        "The visit comes first.",
        {
            0: {"show": True, "characters": "room", "action": "walk", "kind": "picture", "reason": "The line names a room."},
            1: {"show": True, "characters": "seat", "action": "offer", "kind": "picture", "reason": "The line names a seat."},
        },
        save_version=True,
    )
    captions = [(caption.text, caption.start, caption.end) for caption in state.captions]
    merged = merge_scenes(state, 0)
    assert len(merged["beats"]) == 1
    assert merged["beats"][0]["text"] == "when you walk into a room, greet everyone in it get up and offer your seat"
    assert merged["beats"][0]["start"] == 0.2
    assert merged["beats"][0]["end"] == 5.2
    assert [(caption.text, caption.start, caption.end) for caption in state.captions] == captions
    assert len(state.ai_ingestion["storyline"]["beats"]) == 1
    assert state.ai_ingestion["storyline"]["beats"][0]["text"] == merged["beats"][0]["text"]

    divided = divide_scene(state, 0, 10)
    assert len(divided["beats"]) == 2
    assert divided["beats"][0]["text"] == "when you walk into a room, greet everyone in it"
    assert divided["beats"][1]["text"] == "get up and offer your seat"
    assert divided["beats"][0]["end"] == divided["beats"][1]["start"]
    assert [(caption.text, caption.start, caption.end) for caption in state.captions] == captions
    assert [beat["text"] for beat in state.ai_ingestion["storyline"]["beats"]] == [beat["text"] for beat in divided["beats"]]


def test_the_last_scene_cannot_merge_and_one_word_cannot_divide(monkeypatch):
    monkeypatch.setattr("app.services.tactile_explainer.story_plan", _plans())
    from app.services.compare_tracks import divide_scene, merge_scenes, store_readings

    state = _state("merge-limits")
    store_readings(state, "A guest walks into a room.", "The visit comes first.", {}, save_version=True)
    try:
        merge_scenes(state, 1)
        raise AssertionError("the last scene merged")
    except ValueError as exc:
        assert "next scene" in str(exc)
    state.ai_ingestion["compare"]["beats"][0]["text"] = "Hello"
    try:
        divide_scene(state, 0, 1)
        raise AssertionError("one word divided")
    except ValueError as exc:
        assert "two spoken words" in str(exc)


def test_an_edited_prompt_is_kept_for_the_next_picture(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.tactile_explainer.story_plan", _plans())
    seen = []

    def paper(subject, action, dest, context=None, include_move=True, seed=0):
        seen.append((context or {}).get("prompt") or "")
        return _paper_file(subject, action, dest, context, include_move=include_move, seed=seed)

    monkeypatch.setattr("app.services.look_models.generate_paper_cut", paper)
    from app.services.compare_tracks import build_compare, make_move, make_picture, save_prompts

    state = _state("edited-prompt")
    build_compare(state)
    look = "Edited still of the guest walking into the room, with the same story and cast."
    move = look + " Animate this still. Keep every character. Who, Does, Move, and When stay on this line."
    save_prompts(state, 0, look, move)
    online = state.ai_ingestion["compare"]["beats"][0]["online"]
    assert online["prompt"] == look
    assert online["animation_prompt"] == move
    assert online["prompt_edited"] is True
    make_picture(state, 0)
    assert seen[-1] == look
    moved = []
    monkeypatch.setattr("app.services.look_models.animate", lambda prompt, *_args, **_kwargs: moved.append(prompt) or {"error": "skip"})
    monkeypatch.setattr("app.services.look_models.animate_paper_still", lambda *_args, **_kwargs: {"path": str(tmp_path / "move.mp4"), "model": "paper"})
    (tmp_path / "move.mp4").write_bytes(b"paper-move-from-the-still-padding")
    make_move(state, 0)
    assert moved[-1] == move
    try:
        save_prompts(state, 0, look, "too short")
        raise AssertionError("a shorter animation prompt was saved")
    except ValueError as exc:
        assert "same detail" in str(exc)


def test_cast_anchors_regenerate_when_look_changes(monkeypatch, tmp_path):
    monkeypatch.setattr("app.core.config.settings.projects_dir", tmp_path)
    seen_looks = []

    def fake_gen(subject, action, dest, context=None, include_move=True, seed=0):
        look = (context or {}).get("look") or ""
        seen_looks.append(look)
        dest.mkdir(parents=True, exist_ok=True)
        out = dest / "still.png"
        out.write_bytes(f"img-{look}-{subject}".encode())
        return {"still": str(out), "model": "gemini-3.1-flash-image", "move": "", "move_model": "", "prompt": f"prompt-{look}"}

    monkeypatch.setattr("app.services.look_models.generate_paper_cut", fake_gen)
    from app.services.compare_tracks import make_cast_anchors

    state = _state("anchor-look-switch")
    state.ai_ingestion = {
        "compare": {
            "story_online": "A guest waves.",
            "cast": ["guest"],
            "cast_bible": [{"characterId": "guest", "name": "guest", "visualDescription": "friendly guest"}],
            "beats": [{"index": 0, "text": "guest waves"}],
        }
    }
    state.settings.overlay_styles = ["paper_purple", "sfx"]
    first = make_cast_anchors(state)
    assert first[0]["anchorLook"] == "paper_cut"
    assert "cast_paper_cut_guest" in first[0]["anchorImagePath"]

    # Switching look to flat_vector must generate a new look-scoped anchor rather than reusing paper_cut
    state.settings.overlay_styles = ["flat_cartoon", "sfx"]
    second = make_cast_anchors(state)
    assert second[0]["anchorLook"] == "flat_vector"
    assert "cast_flat_vector_guest" in second[0]["anchorImagePath"]
    assert seen_looks == ["paper_cut", "flat_vector"]


def test_retry_story_versions_use_distinct_asset_stems_and_vision_reject_retries_once(monkeypatch, tmp_path):
    monkeypatch.setattr("app.core.config.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.tactile_explainer.story_plan", _plans())
    gen_prompts = []

    def fake_gen(subject, action, dest, context=None, include_move=True, seed=0):
        from PIL import Image

        gen_prompts.append((context or {}).get("prompt") or "")
        dest.mkdir(parents=True, exist_ok=True)
        out = dest / "still.png"
        Image.new("RGB", (32, 32), (20 * len(gen_prompts) % 255, 80, 140)).save(out)
        return {"still": str(out), "model": "gemini-3.1-flash-image", "move": "", "move_model": "", "prompt": (context or {}).get("prompt") or f"draw {subject}"}

    checks = []

    def fake_reject(path, look=""):
        checks.append(look)
        return "multi-panel grid or contact sheet" if len(checks) == 1 else ""

    monkeypatch.setattr("app.services.look_models.generate_paper_cut", fake_gen)
    monkeypatch.setattr("app.services.compare_tracks.picture_reject_reason", fake_reject)
    from app.services.compare_tracks import make_picture, store_readings
    from app.services.shortform_pipeline import store_story

    state = _state("version-assets")
    store_story(state, "Story one", "Why one", [{"index": 0, "start": 0.2, "end": 1.2, "text": "Open the door", "show": True, "characters": "door", "action": "open"}], False)
    store_story(state, "Story two", "Why two", [{"index": 0, "start": 0.2, "end": 1.2, "text": "Open the door", "show": True, "characters": "door", "action": "open"}], False)
    store_readings(state, "Story two", "Why two", {0: {"show": True, "characters": "door", "action": "open", "motion": "Swing open", "label": "door"}}, save_version=False)

    doc = make_picture(state, 0)
    online = doc["beats"][0]["online"]
    assert len(checks) == 2
    assert "Strictly avoid: multi-panel grid or contact sheet." in gen_prompts[1]
    assert online["media_url"].endswith("compare_0.png")
    assert online["media_url"] != "/api/media/version-assets/asset/compare_0.png"


def test_picture_looks_use_remotion_instead_of_veo_krea_and_clear_stale_move_on_reject(monkeypatch, tmp_path):
    monkeypatch.setattr("app.core.config.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.tactile_explainer.story_plan", _plans())
    ai_move_calls = []
    remotion_calls = []

    monkeypatch.setattr("app.services.look_models.animate", lambda *a, **k: ai_move_calls.append(a) or {"error": "should not call veo/krea"})

    def fake_remotion(_state, beat, online, output):
        remotion_calls.append((online.get("look"), online.get("motion_card", {}).get("cadenceFps")))
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(b"remotion-flat-vector-mp4-bytes-padding")
        return {"path": str(output), "model": "remotion"}

    monkeypatch.setattr("app.services.remotion_render.render_line_move", fake_remotion)
    monkeypatch.setattr("app.services.look_models.generate_paper_cut", _paper_file)
    from app.services.compare_tracks import build_compare, make_move, make_picture

    state = _state("remotion-flat")
    state.settings.overlay_styles = ["flat_cartoon", "sfx"]
    build_compare(state)
    make_picture(state, 0, {"subject": "Money and Person", "action": "hold banknote", "motion": "push", "words": "money"})
    moved = make_move(state, 0)
    online = moved["beats"][0]["online"]
    assert ai_move_calls == []
    assert remotion_calls and remotion_calls[-1][0] == "flat_vector"
    assert online["move_model"] == "remotion"
    assert online["move_url"].endswith("compare_0.mp4")

    # If a subsequent picture generation rejects/fails, stale move_url must be cleared instead of pretending to be new
    monkeypatch.setattr("app.services.look_models.generate_paper_cut", lambda *a, **k: {"still": "", "error": "Rejected generated picture (wrong style)."})
    monkeypatch.setattr("app.services.compare_tracks.find_online_scene", lambda *a, **k: {})
    online["still_model"] = "flux"
    failed = make_picture(state, 0, {"subject": "Money and Person", "action": "changed action", "motion": "hold", "words": "money"})
    failed_online = failed["beats"][0]["online"]
    assert failed_online["media_url"] == ""
    assert failed_online["move_url"] == ""
    assert "Rejected" in failed_online["note"]


def test_animation_prompt_keeps_directed_look_prompt_and_remotion_motion_plan(monkeypatch, tmp_path):
    monkeypatch.setattr("app.core.config.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.tactile_explainer.story_plan", _plans())
    directed_text = (
        "Clean 2D flat-vector editorial illustration on warm cream background. "
        "A stylized figure holds a warm gold book where banknotes transform into golden hourglass gears. "
        "Single clean minimalist 9:16 vertical composition, text-free."
    )
    monkeypatch.setattr("app.services.look_models.direct_scene_prompt", lambda *a, **k: directed_text)
    from app.services.compare_tracks import _picture_context, build_compare, save_scene

    state = _state("sync-prompts")
    state.settings.overlay_styles = ["flat_cartoon", "sfx"]
    build_compare(state)
    save_scene(
        state,
        0,
        {
            "subject": "Money and Person",
            "action": "Person with money",
            "motion": "money in hand",
            "rows": [{"who": "Money and Person", "does": "Person with money", "move": "money in hand", "when": "First, your money or your life."}],
        },
    )
    doc = state.ai_ingestion["compare"]
    beat = doc["beats"][0]
    online = beat["online"]
    assert online["prompt"] == directed_text
    assert online["animation_prompt"].startswith(directed_text)
    assert "Remotion animation (Flat vector" in online["animation_prompt"]
    assert "Turnaround:" not in online["animation_prompt"]

    # Calling _picture_context afterwards (as make_picture does) must NOT revert animation_prompt to the verbose rulebook
    _picture_context(doc, beat, online)
    assert online["animation_prompt"].startswith(directed_text)
    assert "Remotion animation (Flat vector" in online["animation_prompt"]
    assert "Turnaround:" not in online["animation_prompt"]


def test_rejected_picture_is_kept_for_preview_and_can_be_accepted_or_discarded(monkeypatch, tmp_path):
    monkeypatch.setattr("app.core.config.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.tactile_explainer.story_plan", _plans())
    monkeypatch.setattr("app.services.compare_tracks.find_online_scene", lambda *a, **k: {})

    def fake_gen(subject, action, dest, context=None, include_move=True, seed=0):
        dest.mkdir(parents=True, exist_ok=True)
        out = dest / "still.jpg"
        Image.new("RGB", (32, 32), (180, 120, 90)).save(out)
        return {"still": str(out), "model": "flux", "move": "", "move_model": "", "prompt": "flat vector scene"}

    monkeypatch.setattr("app.services.look_models.generate_paper_cut", fake_gen)
    monkeypatch.setattr(
        "app.services.compare_tracks.picture_reject_reason",
        lambda path, look="": "The image looks like a 3D paper-craft render rather than flat vector.",
    )
    from pathlib import Path
    from app.services.compare_tracks import accept_rejected_picture, discard_rejected_picture, make_picture, store_readings

    state = _state("rejected-preview")
    state.settings.overlay_styles = ["flat_cartoon", "sfx"]
    store_readings(state, "Money vs life.", "Why.", {0: {"show": True, "characters": "Money", "action": "Hold"}}, save_version=True)

    doc = make_picture(state, 0)
    online = doc["beats"][0]["online"]
    assert online["media_url"] == ""
    assert online["rejected_media_url"].endswith("_candidate.jpg")
    assert "3D paper-craft" in online["rejected_reason"]
    candidate_path = Path(online["rejected_media_path"])
    assert candidate_path.is_file()

    # Accept the rejected picture
    accepted = accept_rejected_picture(state, 0)
    a_online = accepted["beats"][0]["online"]
    assert a_online["media_url"].endswith("compare_0.jpg")
    assert a_online["rejected_media_url"] == ""
    assert not candidate_path.is_file()
    assert Path(a_online["media_path"]).is_file()

    # Reject again and discard
    doc2 = make_picture(state, 0)
    cand2 = Path(doc2["beats"][0]["online"]["rejected_media_path"])
    assert cand2.is_file()
    discarded = discard_rejected_picture(state, 0)
    assert discarded["beats"][0]["online"]["rejected_media_url"] == ""
    assert not cand2.is_file()


def test_rerun_story_with_keep_cuts_preserves_merged_and_divided_lines(monkeypatch):
    seen_lines = []

    def fake_plan(lines, **kwargs):
        seen_lines.append([row["text"] for row in lines])
        return {
            "story": "A cohesive story built on the edited cuts.",
            "why": "Follows the exact merged and divided lines.",
            "cast": [{"name": "guest", "look": "blue coat"}],
            "boards": {
                0: {"show": True, "characters": "guest", "action": "greet everyone", "motion": "wave", "label": "greet"},
            },
        }

    monkeypatch.setattr("app.services.tactile_explainer.story_plan", fake_plan)
    from app.services.compare_tracks import divide_scene, merge_scenes, store_readings
    from app.services.shortform_pipeline import refresh_storyline

    state = _state("rerun-cuts")
    store_readings(
        state,
        "Original story.",
        "Original why.",
        {0: {"show": True, "characters": "room", "action": "walk"}},
        save_version=True,
    )
    assert state.ai_ingestion["compare"]["lines_edited"] is False

    # Merge the two captions into one, then divide at word 4
    merged = merge_scenes(state, 0)
    assert len(merged["beats"]) == 1
    assert merged["lines_edited"] is True
    divided = divide_scene(state, 0, 4)
    assert len(divided["beats"]) == 2
    assert divided["lines_edited"] is True
    custom_texts = [beat["text"] for beat in divided["beats"]]
    assert custom_texts[0] == "when you walk into"
    assert custom_texts[1].startswith("a room, greet")

    # Rerun complete story keeping the user's merged/divided lines
    refresh_storyline(state, scenes=False, keep_cuts=True)
    assert seen_lines[-1] == custom_texts
    new_compare = state.ai_ingestion["compare"]
    assert [beat["text"] for beat in new_compare["beats"]] == custom_texts
    assert new_compare["lines_edited"] is False
    assert [beat["text"] for beat in state.ai_ingestion["storyline"]["beats"]] == custom_texts

    # Rerun with keep_cuts=False resets to the original raw captions
    refresh_storyline(state, scenes=False, keep_cuts=False)
    assert seen_lines[-1] == [c.text for c in state.captions]
    assert [beat["text"] for beat in state.ai_ingestion["compare"]["beats"]] == [c.text for c in state.captions]


def test_place_made_scenes_assigns_industry_layouts_and_ignores_film_finish_block(monkeypatch, tmp_path):
    monkeypatch.setattr("app.core.config.settings.projects_dir", tmp_path)
    from app.services.compare_tracks import place_made_scenes, save_scene_layout

    p0 = tmp_path / "s0.png"
    p1 = tmp_path / "s1.png"
    p0.write_bytes(b"img0")
    p1.write_bytes(b"img1")
    film = SimpleNamespace(id="look_film_0", template_id="look_effect", start=0.0, end=2.2, parameters={"effect": "film", "look_overlay": True})
    state = _state("layout-placement")
    state.settings.overlay_styles = ["flat_cartoon", "film", "sfx"]
    state.graphics = [film]
    state.ai_ingestion = {
        "compare": {
            "look": "flat_vector",
            "beats": [
                {"index": 0, "start": 0.0, "end": 4.8, "text": "Two finance audiobooks", "online": {"show": True, "media_path": str(p0), "subject": "Reader and Audiobook"}},
                {"index": 1, "start": 5.0, "end": 9.5, "text": "Here is the crossover chart", "online": {"show": True, "media_path": str(p1), "subject": "Crossover Chart"}},
            ],
        }
    }
    assert place_made_scenes(state) == 2
    placed = [g for g in state.graphics if g.id.startswith("compare_")]
    assert placed[0].start == 0.0
    assert placed[0].end == 4.8
    assert placed[0].parameters["overlay_layout"] == "split_50_50"
    assert placed[1].parameters["overlay_layout"] == "full_cutaway"
    assert state.ai_ingestion["compare"]["beats"][0]["online"]["overlay_layout_resolved"] == "split_50_50"

    # Per-scene override persists and immediately updates timeline graphic
    save_scene_layout(state, 0, "floating_card")
    updated = [g for g in state.graphics if g.id.startswith("compare_")]
    assert updated[0].parameters["overlay_layout"] == "floating_card"
    assert state.ai_ingestion["compare"]["beats"][0]["online"]["overlay_layout"] == "floating_card"
