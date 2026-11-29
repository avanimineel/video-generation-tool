from types import SimpleNamespace

from app.services.overlay_styles import add_look_overlays
from app.services.shot_direction import direct_lines
from app.services.shortform_pipeline import build_story


def test_a_greeting_stays_on_the_speaker_and_a_thing_is_one_subject():
    rows = direct_lines([
        {"text": "Welcome to my home.", "intent": "hook", "viral": []},
        {"text": "You don't have to take your shoes off in our home.", "intent": "story", "viral": []},
        {"text": "Leave your shoes by the door.", "intent": "story", "viral": []},
        {"text": "Save 20 percent.", "intent": "claim", "viral": ["specific_number"]},
        {"text": "Open the door for the guest.", "intent": "story", "viral": []},
    ])
    assert rows[0]["draw"] is False
    assert rows[0]["cut"] == "speaker"
    assert rows[1]["draw"] is True
    assert rows[1]["subject"] == "shoes"
    assert rows[1]["cut"] == "cut"
    assert rows[2]["subject"] == "shoes"
    assert rows[2]["cut"] == "match"
    assert rows[3]["anticipation"] is True
    assert rows[3]["subject"] == "20"
    assert rows[4]["arc"] is True
    assert rows[4]["subject"] == "door"


def test_the_story_keeps_the_shot_decision():
    captions = [
        SimpleNamespace(start=0.0, end=1.2, text="Welcome to my home.", translated_text="Welcome to my home."),
        SimpleNamespace(start=5.5, end=8.0, text="Take your shoes off.", translated_text="Take your shoes off."),
    ]
    story = build_story(captions)
    assert story["lines"][0]["draw"] is False
    assert story["lines"][1]["subject"] == "shoes"


def test_a_picture_look_lands_on_the_same_lines():
    captions = [
        SimpleNamespace(start=0.2, end=1.2, text="Welcome to my home.", translated_text=""),
        SimpleNamespace(start=5.5, end=8.0, text="Take your shoes off.", translated_text=""),
    ]
    state = SimpleNamespace(duration_seconds=10, captions=captions)
    graphics = add_look_overlays(state, [], ["paper_craft"], True)
    assert len(graphics) == 1
    assert graphics[0].parameters["effect"] == "paper_craft"
    assert graphics[0].parameters["subject"] == "shoes"
    assert graphics[0].parameters["cut"] == "cut"
