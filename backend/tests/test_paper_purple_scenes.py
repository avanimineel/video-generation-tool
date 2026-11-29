import json

from app.services.paper_purple_scenes import (
    accept_scene,
    parse_scene_reply,
    plan_paper_scenes,
    scene_prompt,
    usable_model_cards,
)


def _row(index, start, end, text):
    return {"index": index, "start": start, "end": end, "text": text}


def test_a_spoken_line_is_not_mapped_onto_a_fixed_prop():
    lines = [
        _row(0, 0.2, 3.0, "Here are five non-negotiable traditional values."),
        _row(1, 145.18, 149.0, "billion dollar businesses"),
        _row(2, 20.86, 27.4, "If an elder comes into a room and you're seated, offer your seat."),
    ]
    assert plan_paper_scenes(lines) == []
    brief = {
        "subject": "an elder offering a seat",
        "action": "stands and offers the seat",
        "setting": "a room with an open door",
        "entities": ["elder", "open door", "chair"],
    }
    scenes = plan_paper_scenes(lines, briefs={2: brief})
    assert len(scenes) == 1
    assert scenes[0]["subject"] == brief["subject"]
    assert "open door" in scenes[0]["entities"]
    assert scenes[0]["subject"] != "bill"


def test_a_kept_brief_is_shown_to_the_next_video(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.paper_purple_scenes.ledger_path", lambda: tmp_path / "cards.jsonl")
    card = {
        "subject": "an open door",
        "action": "someone sits",
        "setting": "a room",
        "entities": ["open door", "chair"],
    }
    saved = accept_scene(["We visit the village house"], card, project_id="demo")
    assert saved["kept"] is True
    assert saved["card"]["entities"] == ["open door", "chair"]
    again = accept_scene(["We visit the village house"], card)
    assert again["kept"] is False
    ledger = [json.loads(line) for line in (tmp_path / "cards.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(ledger) == 1
    prompt = scene_prompt([{"id": 0, "text": "A later beat"}], ledger)
    assert "open door" in prompt
    assert "chair" not in prompt.split("Beats:")[0] or "open door" in prompt


def test_a_model_brief_keeps_words_outside_the_old_prop_list():
    parsed = parse_scene_reply(
        '{"cards":[{"id":1,"subject":"an open door","action":"a person sits","setting":"a hallway","entities":["open door","chair","gift"]}]}'
    )
    assert parsed[0]["card"]["subject"] == "an open door"
    assert parsed[0]["card"]["entities"] == ["open door", "chair", "gift"]
    assert parse_scene_reply("no json") == []
    assert usable_model_cards(parsed, [3]) == {}
    assert usable_model_cards(parsed, [1])[1]["setting"] == "a hallway"


def test_an_empty_brief_is_not_kept():
    try:
        accept_scene(["Hello"], {"subject": "", "action": "", "setting": "", "entities": []})
    except ValueError as exc:
        assert "brief" in str(exc)
    else:
        raise AssertionError("empty brief was kept")
