from types import SimpleNamespace

from PIL import Image

from app.services.overlay_styles import load_creator_preset, save_creator_preset
from app.services.picture_finish import VOICE_CLEANUP, export_preset, grade_frame
from app.services.shortform_pipeline import build_story, run_shortform_agents


def _caption(start, end, text):
    return SimpleNamespace(start=start, end=end, text=text, translated_text=text, pos_y=0.82)


def _look(effect, start, title="Look"):
    return SimpleNamespace(id=f"{effect}-{start}", start=start, end=start + 1.5, template_id="look_effect", title=title, parameters={"effect": effect})


def _paper_file(subject, action, dest, context=None, include_move=True, seed=0):
    from pathlib import Path
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    still = dest / "still.png"
    move = dest / "move.mp4"
    Image.new("RGBA", (8, 8), (59, 110, 156, 255)).save(still)
    move.write_bytes(b"video")
    return {
        "still": str(still),
        "model": "gemini-3.1-flash-image",
        "move": str(move),
        "move_model": "veo-3.1-generate-preview",
        "prompt": f"{subject} {action}".strip(),
    }


def test_neighboring_captions_join_into_one_beat_without_rewriting():
    captions = [
        _caption(0.2, 2.0, "When you grow old, your health deteriorates"),
        _caption(2.1, 4.0, "in old age medical bills increase"),
        _caption(8.0, 9.5, "Start now"),
    ]
    story = build_story(captions, beats=[[0, 1], [2]])
    assert story["beat_source"] == "given"
    assert story["beats"][0]["lines"] == [
        "When you grow old, your health deteriorates",
        "in old age medical bills increase",
    ]
    assert story["beats"][0]["text"] == "When you grow old, your health deteriorates in old age medical bills increase"
    assert story["beats"][0]["end"] == 4.0
    assert story["beats"][1]["lines"] == ["Start now"]
    assert story["lines"][0]["text"] == "When you grow old, your health deteriorates"
    assert story["lines"][1]["beat"] == story["lines"][0]["index"]


def test_story_uses_spoken_lines_and_names_viral_patterns():
    captions = [
        _caption(0.2, 2.0, "What if you saved 20 percent"),
        _caption(4.0, 6.0, "The study showed a real drop"),
        _caption(8.0, 10.0, "Then the family waited"),
        _caption(12.0, 14.0, "Start now"),
    ]
    story = build_story(captions)
    assert story["spine"]["hook"] == "What if you saved 20 percent"
    assert story["spine"]["proof"] == "The study showed a real drop"
    assert story["spine"]["cta"] == "Start now"
    patterns = {item["text"]: item["patterns"] for item in story["inferences"]}
    assert "specific_number" in patterns["What if you saved 20 percent"]
    assert "direct_address" in patterns["What if you saved 20 percent"]
    assert "stakes" in patterns["What if you saved 20 percent"]


def test_mood_gate_and_gap_run_when_overlays_were_chosen():
    captions = [_caption(0.0, 3.0, "The rate is 20 percent"), _caption(6.0, 8.0, "We win this launch")]
    graphics = [_look("storm", 0.2), _look("confetti", 0.4), _look("confetti", 6.2)]
    state = SimpleNamespace(captions=captions, graphics=[], duration_seconds=12, settings=SimpleNamespace(domain_profile="finance"), ai_ingestion={})
    kept, report = run_shortform_agents(state, graphics, ["storm", "confetti"], True, None)
    effects = [item.parameters["effect"] for item in kept]
    assert effects == ["confetti"]
    assert report["style_pack"] == "direct_response"
    assert report["acceptance"]["gap_ok"] is True
    assert report["remotion"]["fps"] == 30
    assert state.captions[0].pos_y == 0.76
    assert state.ai_ingestion["shortform"]["hook"].startswith("The rate")


def test_emphasis_and_entity_use_the_spoken_line():
    captions = [_caption(0.4, 2.4, "Save 20 percent in Mumbai")]
    state = SimpleNamespace(
        captions=captions,
        graphics=[],
        duration_seconds=8,
        settings=SimpleNamespace(domain_profile="finance", overlay_product_note=""),
        ai_ingestion={},
    )
    chosen = ["punch_in", "data_callouts", "location_maps", "kinetic_captions", "sfx"]
    kept, report = run_shortform_agents(state, [], chosen, True, None)
    titles = [item.title for item in kept]
    assert "20" in titles
    assert "Mumbai" in titles
    punch = next(item for item in kept if item.template_id == "source_reframe")
    assert punch.parameters["end_scale"] == 1.12
    assert punch.parameters["motion_frames"] == 12
    assert punch.parameters["motion_curve"] == "ease_out"
    assert punch.parameters["easing"] == "easing.bezier"
    assert report["agents"] == [
        "story", "brief", "caption", "emphasis", "entity", "relevance", "interrupt", "density",
        "paper_purple", "motion", "stock_vfx", "sound", "platform", "remotion", "measure",
    ]
    assert report["sound"]["status"] == "marked"
    assert report["stock_vfx"]["fallback"] == "clip"


def test_a_story_drops_a_greeting_and_keeps_one_picture(monkeypatch):
    from app.services.shortform_pipeline import paper_purple_agent
    from app.services.tactile_explainer import story_prompt
    hello = _caption(0.2, 1.2, "Hello there")
    enough = _caption(2.0, 5.0, "This book helps me discover what's enough for me")
    state = SimpleNamespace(captions=[hello, enough], settings=SimpleNamespace(picture_plan="story"))
    prompt = story_prompt([{"text": "A person opens the book"}])
    assert "Kinds:" not in prompt
    assert "gauge" not in prompt
    assert "characters" in prompt

    def fake_story(lines):
        assert [line["text"] for line in lines] == ["Hello there", "This book helps me discover what's enough for me"]
        return {
            "story": "The book is the point of the talk.",
            "why": "The greeting stays on the speaker, then the book.",
            "boards": {
                0: {"show": False, "characters": "", "action": "", "motion": "", "label": "", "reason": "A greeting stays on the speaker.", "line": lines[0]["text"], "index": 0},
                1: {"show": True, "characters": "book", "action": "discover", "motion": "The book eases on.", "label": "enough", "reason": "The line names the book.", "line": lines[1]["text"], "index": 1},
            },
        }

    monkeypatch.setattr("app.services.tactile_explainer.story_plan", fake_story)
    monkeypatch.setattr("app.services.look_models.generate_paper_cut", _paper_file)
    kept, report = paper_purple_agent(state, [], {"lines": []}, ["paper_purple"], True, [{"start": 0.2, "end": 1.0, "text": "hello"}])
    assert report["status"] == "story"
    assert report["scenes"] == 0
    assert kept == []
    assert state.ai_ingestion["storyline"]["beats"][0]["kind"] == "speaker"
    assert "greeting" in state.ai_ingestion["storyline"]["beats"][0]["reason"]
    online = state.ai_ingestion["compare"]["beats"][1]["online"]
    assert online["subject"] == "book"
    assert online["action"] == "discover"
    assert online["words"] == "enough"
    assert state.ai_ingestion["compare"]["beats"][1]["local"]["subject"]


def test_a_board_is_kept_only_when_the_model_copies_the_line():
    from app.services.tactile_explainer import board_from_reply, parse_boards
    sentence = "This book helps me discover what's enough for me"
    copied = board_from_reply({"show": True, "characters": "book", "words": "enough"}, sentence)
    assert copied["kind"] == "picture"
    assert copied["characters"] == "book"
    assert copied["label"] == "enough"
    assert board_from_reply({"kind": "gauge", "label": "wallet"}, sentence)["label"] == ""
    assert board_from_reply({"kind": "house", "label": "wallet"}, sentence)["show"] is False
    assert board_from_reply({"kind": "house", "label": "book"}, sentence)["kind"] == "picture"
    lines = [{"text": sentence}, {"text": "reduce expenses and increase income"}]
    reply = '{"story":"Enough against income.","why":"The meter comes first.","boards":[{"id":0,"kind":"gauge","left":"","right":"","label":"enough","reason":"The line is about enough."},{"id":1,"kind":"bars","left":"expenses","right":"income","label":"expenses","reason":"The line names two amounts."}]}'
    found = parse_boards(reply, lines)
    assert found[0]["kind"] == "gauge"
    assert found[0]["reason"] == "The line is about enough."
    assert found[1]["left"] == "expenses"
    assert found[1]["full"] is True


def test_a_repeated_chart_is_replaced_by_a_board_for_each_new_thing(monkeypatch):
    from app.services.shortform_pipeline import paper_purple_agent
    hello = _caption(0.2, 1.2, "Hello there")
    shoes = _caption(2.0, 5.0, "Take your shoes off")
    door = _caption(6.0, 9.0, "Open the door")
    state = SimpleNamespace(captions=[hello, shoes, door], settings=SimpleNamespace(picture_plan="story"), ai_ingestion={})
    chart = SimpleNamespace(id="chart", template_id="look_effect", start=2.0, end=5.0, parameters={"effect": "flat_vector"})
    monkeypatch.setattr("app.services.tactile_explainer.story_plan", lambda lines: {"story": "", "why": "", "boards": {}})
    kept, report = paper_purple_agent(state, [chart], {"lines": []}, ["paper_purple"], True)
    assert report["scenes"] == 0
    assert all((getattr(item, "parameters", None) or {}).get("effect") != "flat_vector" for item in kept)


def test_a_story_picture_does_not_cover_a_stock_clip():
    from app.services.shortform_pipeline import place_storyline, storyline_document
    document = storyline_document("story", "A door.", "The picture follows the greeting.", [
        {"start": 0.2, "end": 1.2, "text": "Hello there", "show": False, "reason": "A greeting stays on the speaker."},
        {"start": 2.0, "end": 5.0, "text": "Open the door", "show": True, "characters": "you", "action": "open", "motion": "The figure eases in.", "reason": "The line names a door."},
    ])
    stock = SimpleNamespace(id="stock", template_id="youtube_insert", start=2.0, end=5.0, parameters={})
    kept, count = place_storyline([stock], document)
    assert count == 0
    assert [item.id for item in kept] == ["stock"]


def test_saving_a_story_keeps_it_on_the_project_and_leaves_the_pictures():
    from app.services.shortform_pipeline import carry_storyline, store_story
    stock = SimpleNamespace(id="stock", template_id="youtube_insert", start=2.0, end=5.0, parameters={})
    state = SimpleNamespace(
        graphics=[stock],
        settings=SimpleNamespace(picture_plan="story"),
        ai_ingestion={"status": "completed"},
    )
    document, count = store_story(state, "A door.", "The greeting stays, then the door.", [
        {"start": 0.2, "end": 1.2, "text": "Hello there", "show": False, "reason": "A greeting stays on the speaker."},
        {"start": 2.0, "end": 5.0, "text": "Open the door", "show": True, "characters": "you", "action": "open", "motion": "The figure eases in.", "reason": "The line names a door."},
    ], False)
    assert count == 0
    assert state.graphics == [stock]
    assert state.ai_ingestion["status"] == "completed"
    assert state.ai_ingestion["storyline"]["story"] == "A door."
    assert document["beats"][1]["characters"] == "you"
    assert document["versions"][0]["name"] == "Story 1"
    assert document["applied"] == ""
    kept = carry_storyline({"status": "completed"}, state.ai_ingestion)
    assert kept["storyline"]["story"] == "A door."
    omitted = carry_storyline({"storyline": {"story": "A new reading."}}, state.ai_ingestion)
    assert omitted["storyline"]["story"] == "A door."
    assert omitted["storyline"]["versions"][0]["name"] == "Story 1"
    sent = carry_storyline({"storyline": {"story": "Kept", "versions": [{"id": "a", "name": "Story 9", "beats": []}]}}, state.ai_ingestion)
    assert sent["storyline"]["story"] == "Kept"


def test_each_save_and_retry_keeps_its_own_story_until_one_is_applied(monkeypatch):
    from app.services.shortform_pipeline import focus_story, refresh_storyline, store_story
    stock = SimpleNamespace(id="stock", template_id="youtube_insert", start=2.0, end=5.0, parameters={})
    state = SimpleNamespace(
        graphics=[stock],
        captions=[_caption(0.2, 1.2, "Hello there"), _caption(2.0, 5.0, "Open the door")],
        settings=SimpleNamespace(picture_plan="story"),
        ai_ingestion={},
    )
    beats = [
        {"start": 0.2, "end": 1.2, "text": "Hello there", "show": False, "reason": "A greeting stays on the speaker."},
        {"start": 2.0, "end": 5.0, "text": "Open the door", "show": True, "characters": "you", "action": "open", "motion": "The figure eases in.", "reason": "The line names a door."},
    ]
    first, count = store_story(state, "A door.", "The greeting stays, then the door.", beats, False)
    assert count == 0
    again, _count = store_story(state, "A door.", "The greeting stays, then the door.", beats, False)
    assert len(again["versions"]) == 1
    second, _count = store_story(state, "A window.", "The greeting stays, then the window.", beats, False, "Window")
    assert [item["name"] for item in second["versions"]] == ["Story 1", "Window"]
    assert second["active"] == second["versions"][1]["id"]
    assert second["applied"] == ""
    assert state.graphics == [stock]

    def fake_story(lines):
        return {
            "story": "The door is the point.",
            "why": "The greeting stays on the speaker.",
            "boards": {
                0: {"show": False, "reason": "A greeting stays on the speaker."},
                1: {"show": True, "characters": "door", "action": "open", "motion": "The door eases open.", "label": "door", "reason": "The line names a door."},
            },
        }

    monkeypatch.setattr("app.services.tactile_explainer.story_plan", fake_story)
    refreshed = refresh_storyline(state)
    assert len(refreshed["versions"]) == 3
    assert refreshed["story"] == "The door is the point."
    assert refreshed["applied"] == ""
    assert state.graphics == [stock]

    opened, count = focus_story(state, first["versions"][0]["id"], False)
    assert count == 0
    assert opened["active"] == first["versions"][0]["id"]
    assert opened["story"] == "A door."
    assert state.graphics == [stock]
    blocked, count = focus_story(state, refreshed["active"], True)
    assert count == 0
    assert blocked["applied"] == refreshed["active"]
    assert state.graphics == [stock]
    state.graphics = []
    monkeypatch.setattr("app.services.look_models.generate_paper_cut", _paper_file)
    applied, count = focus_story(state, refreshed["active"], True)
    assert count == 1
    assert len(applied["versions"]) == 3
    assert state.graphics[-1].parameters["characters"] == "door"
    assert state.graphics[-1].parameters["still_model"] == "gemini-3.1-flash-image"


def test_deleting_one_story_leaves_the_others():
    from app.services.shortform_pipeline import drop_story, store_story
    state = SimpleNamespace(graphics=[], settings=SimpleNamespace(picture_plan="story"), ai_ingestion={})
    beats = [{"start": 0.2, "end": 1.2, "text": "Hello there", "show": False, "reason": "A greeting stays on the speaker."}]
    first, _count = store_story(state, "A door.", "The greeting stays.", beats, False)
    second, _count = store_story(state, "A window.", "The greeting stays.", beats, False, "Window")
    kept = drop_story(state, first["versions"][0]["id"])
    assert [item["name"] for item in kept["versions"]] == ["Window"]
    assert kept["active"] == second["versions"][1]["id"]
    empty = drop_story(state, kept["active"])
    assert empty["versions"] == []
    assert empty["story"] == ""


def test_an_edited_story_replaces_the_paper_board(monkeypatch):
    monkeypatch.setattr("app.services.look_models.generate_paper_cut", _paper_file)
    from app.services.shortform_pipeline import place_storyline, storyline_document
    document = storyline_document("story", "Money or life.", "The picture follows the greeting.", [
        {"start": 0.2, "end": 1.2, "text": "Hello there", "show": False, "reason": "A greeting stays on the speaker."},
        {"start": 2.0, "end": 5.0, "text": "which one would you choose", "show": True, "characters": "you", "action": "choose", "motion": "Two words ease apart.", "reason": "The line names two sides."},
    ])
    old = SimpleNamespace(id="old", template_id="look_effect", parameters={"effect": "paper_purple"})
    other = SimpleNamespace(id="keep", template_id="youtube_insert", parameters={})
    kept, count = place_storyline([old, other], document)
    assert count == 1
    assert [item.id for item in kept][0] == "keep"
    assert kept[1].parameters["still_model"] == "gemini-3.1-flash-image"
    assert kept[1].parameters["characters"] == "you"
    assert kept[1].parameters["reason"].startswith("The line names")


def test_a_one_word_anchor_uses_the_caption_sentence(monkeypatch):
    from app.services.shortform_pipeline import paper_purple_agent
    enough = _caption(15.5, 17.8, "This book helps me discover what's enough for me")
    money = _caption(22.2, 26.5, "can reduce our expenses and increase your passive income")
    state = SimpleNamespace(captions=[enough, money], settings=SimpleNamespace(picture_plan="caption"))
    claims = [
        {"start": 15.7, "end": 17.1, "text": "book"},
        {"start": 22.4, "end": 24.0, "text": "expenses"},
        {"start": 24.2, "end": 25.5, "text": "passive"},
    ]

    def fake_model(lines):
        assert "enough" in lines[0]["text"]
        assert len(lines) == 2
        return {
            0: {"kind": "gauge", "left": "", "right": "", "label": "enough", "line": lines[0]["text"], "index": 0, "full": True, "ink": "#3B6E9C"},
            1: {"kind": "bars", "left": "expenses", "right": "income", "label": "expenses", "line": lines[1]["text"], "index": 1, "full": True, "ink": "#E5B83B"},
        }

    monkeypatch.setattr("app.services.tactile_explainer.boards_from_model", fake_model)
    monkeypatch.setattr("app.services.look_models.generate_paper_cut", _paper_file)
    kept, report = paper_purple_agent(state, [], {"lines": []}, ["paper_purple"], True, claims)
    assert kept == []
    assert report["scenes"] == 0
    assert state.ai_ingestion["compare"]["beats"][0]["online"]["subject"] == "book"
    assert state.ai_ingestion["compare"]["beats"][0]["online"]["words"] == "enough"
    assert state.ai_ingestion["compare"]["beats"][0]["local"]["reason"]


def test_paper_cut_is_built_from_the_spoken_line():
    from app.services.paper_cut_motion import cut_layers, cut_pose, outline
    captions = [
        _caption(0.3, 2.4, "The medical bill grows"),
        _caption(4.0, 6.0, "Hello again"),
    ]
    captions[0].style = SimpleNamespace(font_family="Montserrat", has_highlight=False, highlight_bounce=False, highlight_active_color="", highlight_scale=1, font_weight="400", animation_type="none")
    state = SimpleNamespace(
        captions=captions,
        graphics=[],
        duration_seconds=8,
        settings=SimpleNamespace(domain_profile="medical", overlay_product_note="", picture_plan="caption"),
        ai_ingestion={},
    )
    kept, report = run_shortform_agents(state, [], ["paper_purple", "punch_in"], True, None)
    scenes = [item for item in kept if (item.parameters or {}).get("effect") == "paper_purple"]
    assert scenes == []
    assert report["paper_purple"]["scenes"] == 0
    assert outline("shoes") != outline("plates")
    assert cut_layers("shoes off")[0]["word"] == "shoes"
    assert cut_pose(0.0)["scale"] < 0.2
    assert cut_pose(0.4)["scale"] > 0.9
    assert captions[0].text == "The medical bill grows"
    assert captions[0].style.font_family == "Special Elite"
    assert captions[0].style.background_color == "#FFFFFF"


def test_a_weak_opening_punches_the_strongest_line_inside_seven_seconds():
    captions = [
        _caption(0.2, 2.0, "Hello there"),
        _caption(3.0, 5.0, "You save 20 percent"),
        _caption(12.0, 14.0, "The study showed a real drop"),
    ]
    state = SimpleNamespace(captions=captions, graphics=[], duration_seconds=16, settings=SimpleNamespace(domain_profile="finance", overlay_product_note=""), ai_ingestion={})
    kept, report = run_shortform_agents(state, [], ["punch_in"], True, None)
    punches = [item for item in kept if item.template_id == "source_reframe"]
    assert punches[0].start == 3.0
    assert punches[0].parameters["opening"] is True
    assert punches[0].parameters["focus_y"] == 0.35
    assert report["emphasis"]["opening"]["weak"] is True
    assert all(item.start < 7 or item.start >= 12 for item in punches)


def test_a_look_in_a_pause_is_dropped_and_the_gap_stays_clear():
    captions = [_caption(0.2, 1.4, "Hello there"), _caption(9.0, 11.0, "Then the family waited")]
    state = SimpleNamespace(captions=captions, graphics=[], duration_seconds=12, settings=SimpleNamespace(domain_profile="general"), ai_ingestion={})
    look = SimpleNamespace(id="paper-gap", start=4.0, end=6.0, template_id="look_effect", title="Crumpled paper", parameters={"effect": "paper"})
    kept, report = run_shortform_agents(state, [look], ["paper", "film"], True, None)
    assert "paper-gap" not in [item.id for item in kept]
    assert not any((getattr(item, "parameters", None) or {}).get("interrupt") for item in kept)
    assert report["interrupt"]["dropped"][0]["reason"] == "pause"
    assert report["interrupt"]["added"] == 0


def test_pause_tighten_closes_the_gap_and_keeps_the_words():
    from app.services.shortform_pipeline import apply_pause_tighten
    first = _caption(0.0, 1.0, "Hello there")
    second = _caption(3.0, 4.0, "Save now")
    second.words = [SimpleNamespace(start=3.1, end=3.4)]
    graphic = SimpleNamespace(start=3.0, end=3.8)
    apply_pause_tighten([first, second], [graphic], 0.6, 0.12)
    assert first.text == "Hello there" and second.text == "Save now"
    assert second.start == 1.12
    assert second.words[0].start == 1.22
    assert graphic.start == 1.12


def test_remotion_composition_counts_frames_from_the_captions(tmp_path):
    from app.services.shortform_pipeline import remotion_composition
    captions = [_caption(0.0, 2.0, "Hello there")]
    state = SimpleNamespace(captions=captions, graphics=[], duration_seconds=2, settings=SimpleNamespace(domain_profile="education"), ai_ingestion={}, source_media_path="")
    _, report = run_shortform_agents(state, [], [], False, tmp_path)
    assert report["style_pack"] == "documentary"
    assert report["story"]["spine"]["hook"] == "Hello there"
    assert report["remotion"]["composition"].endswith("remotion_composition.json")
    card = SimpleNamespace(
        id="card", start=0.0, end=1.0, template_id="look_effect", title="A new city",
        parameters={"effect": "paper_cut", "end_scale": 1.12},
    )
    composition = remotion_composition(state, [card], report["story"], "documentary")
    assert composition["durationInFrames"] == 60
    assert composition["captions"][0]["text"] == "Hello there"
    assert composition["captions"][0]["startMs"] == 0
    assert composition["captions"][0]["endMs"] == 2000
    assert composition["tracks"][0]["title"] == ""
    assert composition["tracks"][0]["from"] == 0
    assert composition["tracks"][0]["durationInFrames"] == 30
    assert composition["story"]["hook"] == "Hello there"


def test_grade_warms_direct_response_and_export_is_vertical_1080():
    image = Image.new("RGB", (8, 8), (140, 120, 110))
    warm = grade_frame(image, "direct_response")
    plain = grade_frame(image.copy(), "documentary")
    assert warm.getpixel((4, 4))[0] > plain.getpixel((4, 4))[0]
    assert export_preset(True)["width"] == 1080
    assert export_preset(True)["height"] == 1920
    assert "loudnorm=I=-14" in VOICE_CLEANUP


def test_creator_preset_is_reused_for_the_same_domain(tmp_path):
    state = SimpleNamespace(settings=SimpleNamespace(
        domain_profile="finance",
        overlay_choice_made=True,
        overlay_styles=["punch_in", "kinetic_captions"],
        caption_highlight_color="#F5E642",
        punch_scale=1.12,
    ))
    save_creator_preset(state, tmp_path)
    saved = load_creator_preset("finance", tmp_path)
    assert saved["styles"] == ["punch_in", "kinetic_captions"]
    assert saved["punch_scale"] == 1.12
    assert load_creator_preset("medical", tmp_path) == {}


def test_a_saved_story_keeps_the_look_and_the_last_run():
    from app.services.shortform_pipeline import fill_story_run, store_story

    state = SimpleNamespace(
        id="story-look",
        graphics=[],
        settings=SimpleNamespace(
            picture_plan="story",
            overlay_choice_made=True,
            overlay_styles=["flat_cartoon", "sfx"],
        ),
        ai_ingestion={
            "status": "needs_review",
            "errors": [],
            "summary": {
                "outcome": "needs_attention",
                "scorecard": {"reasons": ["No planned visual reached the timeline."]},
            },
            "compare": {
                "making": 0,
                "beats": [{
                    "index": 1,
                    "online": {
                        "show": True,
                        "look": "flat_vector",
                        "media_path": "/tmp/still.jpg",
                        "move_path": "/tmp/move.mp4",
                        "note": "The move is on this line.",
                    },
                }],
            },
        },
    )
    document, _count = store_story(state, "Two books.", "The titles stay.", [
        {"start": 0.2, "end": 1.2, "text": "Hello there", "show": False, "reason": "A greeting stays on the speaker."},
    ], False)
    assert document["versions"][0]["look"] == "flat_vector"
    assert document["versions"][0]["look_label"] == "Flat vector"
    filled = fill_story_run(state)
    version = filled.ai_ingestion["storyline"]["versions"][0]
    assert version["look_label"] == "Flat vector"
    assert version["status"] == "needs_attention"
    assert "No planned visual reached the timeline." in version["error"]


def test_a_provider_error_keeps_the_readable_message():
    from app.services.shortform_pipeline import _plain_error

    raw = 'AI providers unavailable: gemini-3-flash-preview HTTP 400: {\n  "error": {\n    "message": "API key not valid. Please pass a valid API key."\n  }\n}\n | cursor: Cursor model composer-2.5 timed out after 90s'
    plain = _plain_error(raw)
    assert "API key not valid" in plain
    assert "timed out after 90s" in plain
    assert "INVALID_ARGUMENT" not in plain


def test_try_again_passes_look_previous_critique_guidance_and_refines_weak_draft(monkeypatch):
    from app.services.shortform_pipeline import refresh_storyline, store_story
    from app.services import editorial_planner

    calls = []

    def fake_gemini(prompt, schema=None, timeout=75, image_parts=None, max_requests=None, temperature=0.2):
        calls.append({"prompt": prompt, "temperature": temperature})
        if len(calls) == 1:
            # First draft has weak/empty cast and repeated adjacent scenes -> triggers pre-render quality gate
            return {
                "story": "A short talk about opening the door for guests.",
                "why": "Keep it simple.",
                "cast": [],
                "boards": [
                    {"id": 0, "show": True, "characters": "door", "action": "", "motion": "Hold", "words": "door", "reason": "Door."},
                    {"id": 1, "show": True, "characters": "door", "action": "", "motion": "Hold", "words": "door", "reason": "Door again."},
                ],
            }
        # Refinement pass fixes the issues and scores higher
        return {
            "story": "A guest steps through the doorway and waves to everyone inside the room.",
            "why": "Keep the greeting on the speaker, then show the clear doorway action.",
            "cast": [{"name": "door", "look": "Clean flat vector doorway in ink #1F2933 and blue #2F6FED frame"}],
            "boards": [
                {"id": 0, "show": False, "characters": "", "action": "", "motion": "", "words": "", "reason": "Greeting stays on speaker."},
                {"id": 1, "show": True, "characters": "door", "action": "open", "motion": "The door swings open smoothly, then holds.", "words": "door", "reason": "Clear doorway action."},
            ],
        }

    monkeypatch.setattr(editorial_planner, "gemini_json", fake_gemini)
    state = SimpleNamespace(
        id="retry-improve",
        graphics=[],
        captions=[_caption(0.2, 1.5, "Hello everyone, door"), _caption(1.6, 4.0, "Open the door")],
        settings=SimpleNamespace(picture_plan="story", overlay_choice_made=True, overlay_styles=["flat_cartoon", "sfx"]),
        ai_ingestion={},
    )
    store_story(state, "Old weak story.", "Old reason.", [
        {"index": 0, "start": 0.2, "end": 1.5, "text": "Hello everyone, door", "show": True, "characters": "door", "action": "", "motion": "Hold"},
        {"index": 1, "start": 1.6, "end": 4.0, "text": "Open the door", "show": True, "characters": "door", "action": "", "motion": "Hold"},
    ], False)
    state.ai_ingestion["compare"] = {
        "beats": [
            {"index": 0, "online": {"show": True, "note": "The graphic did not come back."}},
            {"index": 1, "online": {"show": True, "note": "The graphic did not come back."}},
        ]
    }

    refreshed = refresh_storyline(state, scenes=False, guidance="Make the opening punchier and vary scenes.")
    assert len(calls) == 2
    assert calls[0]["temperature"] == 0.55
    assert "Selected visual look: Flat vector." in calls[0]["prompt"]
    assert "Old weak story." in calls[0]["prompt"]
    assert "Make the opening punchier and vary scenes." in calls[0]["prompt"]
    assert "Issues to fix in this draft:" in calls[1]["prompt"]
    assert refreshed["story"] == "A guest steps through the doorway and waves to everyone inside the room."
    assert len(refreshed["versions"]) == 2


def test_story_plan_surfaces_provider_error_instead_of_swallowing(monkeypatch):
    from app.services import editorial_planner
    from app.services.tactile_explainer import story_plan

    def boom(*args, **kwargs):
        raise ValueError("AI providers unavailable: quota exhausted")

    monkeypatch.setattr(editorial_planner, "gemini_json", boom)
    planned = story_plan([{"text": "Open the door"}], look="comic", retry=True)
    assert "AI providers unavailable: quota exhausted" in str(planned.get("note") or "")
    assert all(isinstance(v, dict) for v in (planned.get("boards") or {}).values())


def test_stale_making_recovers_after_restart_and_deduplicates_scene_errors(monkeypatch):
    from app.api.projects import _recover_stale_making
    from app.services.shortform_pipeline import last_story_run

    monkeypatch.setattr("app.api.projects._scene_job_running", lambda _pid: False)
    monkeypatch.setattr("app.services.auto_jobs.active", lambda _pid: False)
    monkeypatch.setattr("app.api.projects.project_manager.save_project", lambda _state: None)

    state = SimpleNamespace(
        id="stuck-project",
        settings=SimpleNamespace(overlay_choice_made=True, overlay_styles=["flat_cartoon", "sfx"]),
        ai_ingestion={
            "storyline": {"active": "s3", "versions": [{"id": "s3", "name": "Story 3", "status": "running", "beats": []}]},
            "compare": {
                "making": 14,
                "beats": [
                    {"index": 0, "online": {"show": True, "note": "The online picture service is over its limit. Krea is over its limit."}},
                    {"index": 1, "online": {"show": True, "note": "The online picture service is over its limit. Cloudflare is over its limit."}},
                ],
            },
        },
    )

    recovered = _recover_stale_making(state)
    assert recovered is True
    assert state.ai_ingestion["compare"]["making"] == 0
    report = last_story_run(state)
    assert report["status"] == "needs_attention"
    assert report["error"].count("The online picture service is over its limit.") == 1


def test_last_story_run_ignores_stale_auto_job_error_after_newer_try_again(monkeypatch):
    from app.services.shortform_pipeline import last_story_run

    monkeypatch.setattr(
        "app.services.auto_jobs.status",
        lambda _pid: {
            "status": "needs_attention",
            "started_epoch": 1700000000.0,
            "error": "AI providers unavailable: gemini-3-flash-preview HTTP 400: API key not valid.",
        },
    )
    state = SimpleNamespace(
        id="stale-auto-job",
        settings=SimpleNamespace(overlay_choice_made=True, overlay_styles=["flat_cartoon", "sfx"]),
        ai_ingestion={
            "status": "completed",
            "errors": [],
            "compare": {
                "making": 0,
                "built_at": "2026-12-25T17:55:00+00:00",
                "beats": [{"index": 0, "online": {"show": True, "media_url": "/api/media/stale/asset/compare_0.png"}}],
            },
        },
    )
    report = last_story_run(state)
    assert report["status"] == "complete"
    assert "API key not valid" not in report["error"]
