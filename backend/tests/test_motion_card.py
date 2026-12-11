"""The motion card is the move for every look. Remotion draws it."""
from types import SimpleNamespace

from app.services import motion_card as card_module
from app.services.motion_card import clean_motion, write_motion


def test_a_card_outside_the_shared_ease_is_refused():
    assert clean_motion({"enter": "spin", "during": "push"}, 30, "claude-sonnet-5-5") is None
    assert clean_motion({"enter": "rise", "during": "spin"}, 30, "claude-sonnet-5-5") is None


def test_a_card_stays_inside_the_shared_ease():
    card = clean_motion(
        {"enter": "RISE", "during": "push", "inFrames": 99, "outFrames": 1, "scale": [2, 0.2], "drift": -90, "ease": "bounce"},
        40,
        "claude-sonnet-5-5",
    )
    assert card["enter"] == "rise"
    assert card["during"] == "push"
    assert card["exit"] == "settle"
    assert card["ease"] == "ease_out"
    assert card["inFrames"] == 12
    assert card["outFrames"] == 4
    assert card["scale"] == [1.12, 1.12]
    assert card["drift"] == -40
    assert card["model"] == "claude-sonnet-5-5"


def test_sonnet_is_asked_before_the_other_writers(monkeypatch):
    asked = []

    def claude(*_args, **_kwargs):
        asked.append("claude")
        return clean_motion({"enter": "settle", "during": "hold", "inFrames": 8, "outFrames": 4, "scale": [1, 1.08], "drift": 0}, 48, "claude-sonnet-5-5")

    monkeypatch.setattr(card_module, "_under_test", lambda: False)
    monkeypatch.setattr(card_module, "_claude", claude)
    monkeypatch.setattr(card_module, "_gemini", lambda *_a, **_k: asked.append("gemini"))
    monkeypatch.setattr(card_module, "_cursor", lambda *_a, **_k: asked.append("cursor"))
    card = write_motion(spoken="Offer the seat", look="kinetic", duration_frames=48)
    assert asked == ["claude"]
    assert card["model"] == "claude-sonnet-5-5"
    assert card["during"] == "hold"


def test_gemini_writes_the_card_when_sonnet_does_not(monkeypatch):
    asked = []

    def gemini(*_args, **_kwargs):
        asked.append("gemini")
        return clean_motion({"enter": "rise", "during": "push", "inFrames": 12, "outFrames": 8, "scale": [1, 1.06], "drift": -24}, 60, "gemini-3-flash-preview")

    monkeypatch.setattr(card_module, "_under_test", lambda: False)
    monkeypatch.setattr(card_module, "_claude", lambda *_a, **_k: asked.append("claude") or None)
    monkeypatch.setattr(card_module, "_gemini", gemini)
    monkeypatch.setattr(card_module, "_cursor", lambda *_a, **_k: asked.append("cursor"))
    card = write_motion(spoken="Walk into the room", look="paper_cut", duration_frames=60)
    assert asked == ["claude", "gemini"]
    assert card["model"] == "gemini-3-flash-preview"
    assert card["enter"] == "rise"


def test_every_look_gets_a_motion_card():
    from app.services.shortform_pipeline import motion_agent, remotion_composition

    paper = SimpleNamespace(id="paper", start=0.0, end=2.0, template_id="look_effect", title="Room", parameters={"effect": "paper_purple", "action": "walk in"})
    kinetic = SimpleNamespace(id="type", start=0.0, end=2.0, template_id="kinetic_typography", title="Seat", parameters={})
    punch = SimpleNamespace(id="punch", start=0.0, end=1.6, template_id="source_reframe", title="Punch-in", parameters={})
    still = SimpleNamespace(id="name", start=0.0, end=2.0, template_id="lower_third", title="Name", parameters={"effect": "name"})
    motion_agent([paper, kinetic, punch, still])
    assert paper.parameters["motion"]["during"] == "push"
    assert kinetic.parameters["motion"]["enter"] == "settle"
    assert kinetic.parameters["motion"]["inFrames"] == 8
    assert punch.parameters["motion"]["scale"][1] == 1.12
    assert punch.parameters["motion"]["inFrames"] == 12
    assert still.parameters["motion"]["during"] == "hold"
    state = SimpleNamespace(captions=[], duration_seconds=2, source_media_path="")
    composition = remotion_composition(state, [paper, kinetic, punch], {}, "documentary")
    assert [track["motion"]["enter"] for track in composition["tracks"]] == ["rise", "settle", "rise"]
    assert composition["tracks"][1]["template"] == "kinetic_typography"
