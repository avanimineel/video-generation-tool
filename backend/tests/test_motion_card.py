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


def test_the_cursor_key_asks_sonnet_first(monkeypatch):
    asked = []

    def cursor(_prompt, frames, model):
        asked.append(model)
        return clean_motion({"enter": "settle", "during": "hold", "inFrames": 8, "outFrames": 4, "scale": [1, 1.08], "drift": 0}, frames, model)

    monkeypatch.setattr(card_module, "_under_test", lambda: False)
    monkeypatch.setattr(card_module, "_cursor", cursor)
    card = write_motion(spoken="Offer the seat", look="kinetic", duration_frames=48)
    assert asked == ["claude-sonnet-5-5"]
    assert card["model"] == "claude-sonnet-5-5"
    assert card["during"] == "hold"


def test_the_studio_cursor_model_writes_when_sonnet_does_not(monkeypatch):
    asked = []

    def cursor(_prompt, frames, model):
        asked.append(model)
        if model == "composer-2.5":
            return clean_motion({"enter": "rise", "during": "push", "inFrames": 12, "outFrames": 8, "scale": [1, 1.06], "drift": -24}, frames, model)
        return None

    monkeypatch.setenv("CURSOR_MODEL", "composer-2.5")
    monkeypatch.setattr(card_module, "_under_test", lambda: False)
    monkeypatch.setattr(card_module, "_cursor", cursor)
    card = write_motion(spoken="Walk into the room", look="paper_cut", duration_frames=60)
    assert asked == ["claude-sonnet-5-5", "composer-2.5"]
    assert card["model"] == "composer-2.5"
    assert card["enter"] == "rise"


def test_the_motion_card_is_asked_through_the_cursor_key(monkeypatch):
    seen = {}

    def fake(prompt, schema=None, timeout=120, image_parts=None, model=None):
        seen["model"] = model
        seen["prompt"] = prompt
        return {"enter": "rise", "during": "push", "inFrames": 12, "outFrames": 8, "scale": [1, 1.06], "drift": -20}

    monkeypatch.setattr(card_module, "_under_test", lambda: False)
    monkeypatch.setattr("app.services.editorial_planner.cursor_json", fake)
    card = write_motion(spoken="Walk into the room", action="walk", look="paper_cut", duration_frames=60)
    assert seen["model"] == "claude-sonnet-5-5"
    assert "Walk into the room" in seen["prompt"]
    assert card["model"] == "claude-sonnet-5-5"
    assert card["drift"] == -20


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


def test_gemini_motion_writes_look_aware_remotion_card_when_live(monkeypatch):
    monkeypatch.setenv("MOTION_CARD_LIVE", "1")
    monkeypatch.setattr(card_module, "_under_test", lambda: False)
    seen = {}

    def fake_gemini(prompt):
        seen["prompt"] = prompt
        return {
            "enter": "rise",
            "during": "push",
            "inFrames": 10,
            "outFrames": 6,
            "scale": [1.0, 1.09],
            "drift": -18,
            "focusX": 0.5,
            "focusY": 0.6,
            "panX": 12,
            "panY": -14,
            "tiltDeg": 0.0,
            "reveal": "pop",
            "cueAtPct": 0.4,
        }

    monkeypatch.setattr("app.services.editorial_planner.gemini_json", fake_gemini)
    card = write_motion(spoken="First, your money or your life.", action="hold money", subject="Money and Person", look="flat_vector", duration_frames=90)
    assert "flat_vector" in seen["prompt"]
    assert card["model"] == "gemini-2.5-flash"
    assert card["cadenceFps"] == 30
    assert card["focusY"] == 0.6
    assert card["panX"] == 12
    assert card["reveal"] == "pop"
    paper_card = card_module.default_motion(90, look="paper_cut")
    assert paper_card["cadenceFps"] == 12
    assert paper_card["frameStyle"] == "paper_card"
    wb_card = card_module.default_motion(90, look="whiteboard")
    assert wb_card["reveal"] == "wipe"
    y2k_card = card_module.default_motion(90, look="y2k_scrapbook")
    assert y2k_card["cadenceFps"] == 10
    assert y2k_card["reveal"] == "sticker_slap"
    assert y2k_card["frameStyle"] == "y2k_zine"
    assert y2k_card["bg"] == "#F3EFE6"
    assert card_module.look_motion_preset("y2k_scrapbook_scene")["frameStyle"] == "y2k_zine"
    cleaned_y2k = clean_motion(
        {"enter": "rise", "during": "push", "inFrames": 6, "outFrames": 4, "scale": [1.0, 1.08], "drift": -12, "cadenceFps": 10, "reveal": "sticker_slap"},
        60,
        "gemini-2.5-flash",
        look="y2k_scrapbook",
    )
    assert cleaned_y2k["cadenceFps"] == 10
    assert cleaned_y2k["reveal"] == "sticker_slap"
    assert cleaned_y2k["frameStyle"] == "y2k_zine"
