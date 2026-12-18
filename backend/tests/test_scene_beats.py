"""A spoken line splits into one row per person. The summary stays the summary."""
from app.services.scene_beats import animation_brief, clean_rows, scene_rows


SPOKEN = "Number one, when you walk into a room, greet everyone in it, and when you leave"


def test_a_walk_in_names_each_person():
    rows = scene_rows(
        "Person moving in and person sitting in room",
        "when you walk into a room, greet everyone in it",
        "",
        SPOKEN,
    )
    assert [(row["who"], row["move"], row["when"]) for row in rows] == [
        ("Person moving in", "Rise, then a slow push", "when you walk into a room"),
        ("person sitting in room", "Hold", "greet everyone in it"),
        ("Person moving in", "Drift out", "when you leave"),
    ]
    assert rows[0]["does"] == "when you walk into a room"
    assert rows[1]["does"] == "greet everyone in it"
    assert rows[2]["does"] == "when you leave"
    assert rows[0]["ink"] == "slate"
    assert rows[1]["ink"] == "mustard"
    assert rows[2]["ink"] == "slate"
    brief = animation_brief(rows, {"enter": "rise", "during": "push", "scale": [1, 1.06]})
    assert "Person moving in, slate:" in brief
    assert "person sitting in room, mustard:" in brief
    assert "Card: rise, then push, scale 1 to 1.06." in brief


def test_one_motion_guides_the_walk_and_leaves_the_rest():
    rows = scene_rows(
        "Person moving in and person sitting in room",
        "when you walk into a room, greet everyone in it",
        "Slide in",
        SPOKEN,
    )
    assert rows[0]["move"] == "Slide in"
    assert rows[1]["move"] == "Hold"
    assert rows[2]["move"] == "Drift out"


def test_a_greeting_with_nothing_to_show_has_no_rows():
    assert scene_rows("", "", "", "Hello there") == []


def test_the_still_prompt_names_each_person():
    from app.services.look_models import paper_prompt

    prompt = paper_prompt("guest", "wave", {"on_line": "guest, slate: wave. Move: Hold. When “Hello”."})
    assert "On this line. guest, slate:" in prompt
    assert "Move only these people through these actions." in prompt
    assert "No letters, no numbers, no captions." in prompt


def test_an_edited_row_stays():
    kept = clean_rows([
        {"who": "guest", "does": "wave", "move": "Hold", "when": "Hello", "ink": "mustard"},
        {"who": "", "does": "", "move": "", "when": ""},
    ])
    assert kept == [{
        "who": "guest",
        "does": "wave",
        "move": "Hold",
        "when": "Hello",
        "ink": "mustard",
    }]
