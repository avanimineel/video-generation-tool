"""A spoken line splits into one row per person. The summary stays the summary."""
from app.services.scene_beats import animation_brief, character_bible, clean_rows, overlay_kind, scene_rows


SPOKEN = "Number one, when you walk into a room, greet everyone in it, and when you leave"


def test_a_walk_in_names_each_person():
    rows = scene_rows(
        "Person moving in and person sitting in room",
        "when you walk into a room, greet everyone in it",
        "",
        SPOKEN,
    )
    assert [(row["who"], row["move"], row["when"]) for row in rows[:3]] == [
        ("Person moving in", "Walk across", "when you walk into a room"),
        ("Person moving in", "Wave", "greet everyone in it"),
        ("Person moving in", "Wave, then drift out", "when you leave"),
    ]
    assert rows[3]["who"] == "person sitting in room"
    assert rows[3]["move"] == "Hold"
    assert rows[0]["does"] == "when you walk into a room"
    assert rows[1]["does"] == "greet everyone in it"
    assert rows[2]["does"] == "when you leave"
    assert rows[0]["ink"] == "slate"
    assert rows[1]["ink"] == "slate"
    assert rows[2]["ink"] == "slate"
    assert rows[3]["ink"] == "mustard"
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
    assert rows[1]["move"] == "Wave"
    assert rows[2]["move"] == "Wave, then drift out"


def test_a_greeting_with_nothing_to_show_has_no_rows():
    assert scene_rows("", "", "", "Hello there") == []


def test_the_character_bible_keeps_one_look_for_each_name():
    bible = character_bible(
        "A guest walks into a room.",
        [{"text": "when you walk into a room, greet everyone in it"}],
        [{"name": "guest", "look": "guest: a tall paper figure in slate"}],
    )
    names = [item["name"] for item in bible]
    assert "guest" in names
    guest = next(item for item in bible if item["name"] == "guest")
    assert "tall paper figure" in guest["visualDescription"]
    assert overlay_kind("still.png", "move.mp4") == "graphic_and_animation"
    assert overlay_kind("still.png", "") == "graphic"
    assert overlay_kind("", "move.mp4") == "animation"


def test_the_still_prompt_names_each_person():
    from app.services.look_models import paper_prompt

    prompt = paper_prompt("guest", "wave", {"on_line": "guest, slate: wave. Move: Hold. When “Hello”."})
    assert "On this line. guest, slate:" in prompt
    assert "Move only these characters through these actions." in prompt
    assert "A paper-cut scene of guest." in prompt
    assert "a person has a head and a body" in prompt
    assert "No letters, no numbers, no captions." in prompt
    assert "Do not write the spoken line on the picture." in prompt


def test_the_animation_prompt_keeps_the_still_detail_and_the_rows():
    from app.services.look_models import move_prompt, paper_prompt, paper_move_filter

    context = {
        "story": "A guest walks into a room.",
        "spoken": "when you walk into a room, greet everyone in it",
        "cast": "guest, room",
        "bible": "guest: the same person in every scene of this story",
        "on_line": "guest, slate: greet everyone in it. Move: Wave. When “greet everyone in it”.",
    }
    still = paper_prompt("guest", "wave", context)
    move = move_prompt("guest", "wave", context)
    assert len(move) > len(still)
    assert still in move
    assert "On this line. guest, slate:" in move
    assert "Who, Does, Move, and When" in move
    walked = paper_move_filter([{"move": "Walk across", "does": "walk into a room"}], 90)
    waved = paper_move_filter([{"move": "Wave", "does": "greet everyone"}], 90)
    held = paper_move_filter([{"move": "Hold", "does": "Hold"}], 90)
    assert "on/90" in walked
    assert "sin(on/3)" in waved
    assert "min(zoom+0.0012,1.08)" in held


def test_daughters_keep_the_girls_age_and_look():
    from app.services.scene_beats import age_phrase, cast_aliases, character_bible, follow_story, map_cast_name, story_cast

    story = "Parents teach the girls already at three and four. Later the daughters include a classmate."
    scenes = [
        {"show": True, "kind": "picture", "text": "we teach that to our girls already at three and four", "characters": "", "action": "", "motion": ""},
        {"show": True, "kind": "picture", "text": "So every night our daughters include someone", "characters": "", "action": "", "motion": ""},
    ]
    mapping = cast_aliases(story, scenes)
    assert map_cast_name("daughters", mapping) == "girls"
    assert map_cast_name("daughter", mapping) == "girls"
    assert "three and four" in age_phrase(story, scenes)
    names = story_cast(story, scenes)
    assert "girls" in names
    assert "daughters" not in names
    bible = character_bible(story, scenes, [{"name": "girls", "look": "girls: two small children about three and four"}])
    girls = next(item for item in bible if item["name"] == "girls")
    assert "three and four" in girls["visualDescription"]
    follow_story(story, scenes)
    assert "girls" in scenes[1]["characters"]
    assert "daughters" not in scenes[1]["characters"]
    assert scenes[1]["rows"][0]["who"] == "girls"


def test_every_scene_keeps_the_story_people():
    from app.services.scene_beats import follow_story
    from app.services.look_models import paper_prompt
    from app.services.tactile_explainer import board_from_reply

    scenes = [
        {"show": True, "kind": "picture", "text": SPOKEN, "characters": "room", "action": "walk", "motion": ""},
        {"show": False, "kind": "speaker", "text": "Hello there", "characters": "", "action": "", "motion": ""},
        {"show": True, "kind": "picture", "text": "get up and offer your seat", "characters": "seat", "action": "offer", "motion": ""},
    ]
    people = follow_story("A guest walks into a room.", scenes)
    assert "guest" in people
    assert scenes[0]["characters"].startswith("guest")
    assert scenes[0]["action"] == "walk"
    assert scenes[1]["rows"] == []
    assert "guest" in scenes[2]["characters"]
    assert scenes[2]["action"] == "offer"
    assert "five" not in scenes[0]["characters"]
    seen = {}
    for scene in (scenes[0], scenes[2]):
        assert scene["rows"]
        for row in scene["rows"]:
            assert row["who"] in scene["characters"]
            seen.setdefault(row["who"], row["ink"])
            assert seen[row["who"]] == row["ink"]
    prompt = paper_prompt("guest", "walk", {"story": "A guest walks into a room.", "cast": "guest, room", "bible": "guest: the same person in every scene of this story"})
    assert "These characters are in this story: guest, room." in prompt
    assert "This line uses the characters named on the line." in prompt
    assert "Draw each character the same way in every scene." in prompt
    kept = board_from_reply({"show": True, "characters": "guest", "action": "offer"}, "get up and offer your seat", story="A guest walks into a room.")
    assert kept["characters"] == "guest"
    assert kept["action"] == "offer"


def test_a_missing_cloud_plan_still_names_the_people(monkeypatch):
    def _down(*_args, **_kwargs):
        raise RuntimeError("API key not valid")

    monkeypatch.setattr("app.services.editorial_planner.gemini_json", _down)
    from app.services.tactile_explainer import story_plan

    planned = story_plan([
        {"text": "when you walk into a room, greet everyone in it", "start": 0.2, "end": 2.4},
        {"text": "Hello there", "start": 3.0, "end": 4.0},
        {"text": "get up and offer your seat", "start": 8.0, "end": 10.0},
    ])
    shown = [board for board in planned["boards"].values() if board.get("show")]
    assert planned["story"]
    assert "people" in planned["story"].lower() or shown
    assert shown
    assert any(board.get("characters") or board.get("label") or board.get("action") for board in shown)
    assert "five and these" not in planned["story"]
    assert "spoken line" in planned["story"] or "own line" in planned["story"]
    assert "room" in planned["story"] or "seat" in planned["story"] or "you" in planned["story"]


def test_a_room_scene_keeps_the_people_in_that_line():
    from app.services.scene_beats import follow_story

    scenes = [
        {"show": True, "kind": "picture", "text": "Here are five values I use in parenting.", "characters": "five", "action": "", "motion": ""},
        {"show": True, "kind": "picture", "text": SPOKEN, "characters": "room", "action": "walk", "motion": "The figure eases across, then holds."},
        {"show": True, "kind": "picture", "text": "but I promise you it's a lost art.", "characters": "lost", "action": "", "motion": ""},
    ]
    follow_story(
        "Each scene follows its own spoken line, in the order of the talk.",
        scenes,
    )
    room = scenes[1]
    assert room["action"] == "walk"
    assert "five" not in room["characters"]
    assert "lost" not in room["characters"]
    assert "person walking in" not in room["characters"]
    assert "everyone in the room" not in room["characters"]
    assert "parent" in room["characters"]
    assert any("greet" in (row.get("does") or "") or "greet" in (row.get("when") or "") for row in room["rows"])
    assert any("leave" in (row.get("does") or "") or "leave" in (row.get("when") or "") for row in room["rows"])
    assert scenes[0]["characters"] == "parent"
    assert "lost" not in scenes[2]["characters"]
    assert "parent" in scenes[2]["characters"]


def test_a_story_uses_its_own_people_on_any_talk():
    from app.services.scene_beats import follow_story

    scenes = [
        {"show": True, "kind": "picture", "text": "The doctor walks into the clinic.", "characters": "clinic", "action": "walk", "motion": ""},
        {"show": True, "kind": "choice", "text": "and the patient waits by the door.", "characters": "", "action": "", "motion": ""},
        {"show": False, "kind": "speaker", "text": "If an elder comes into a room and you're seated,", "characters": "", "action": "", "motion": ""},
        {"show": True, "kind": "picture", "text": "and there are no more seats, get up and offer your seat.", "characters": "seats", "action": "offer", "motion": ""},
    ]
    follow_story("A doctor walks into the clinic. The patient waits.", scenes)
    assert scenes[0]["characters"].startswith("doctor")
    assert "patient" in scenes[1]["characters"]
    assert "elder" in scenes[3]["characters"]
    assert "person walking in" not in scenes[3]["characters"]
    assert scenes[3]["action"] == "offer"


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


def test_a_line_names_animals_flowers_and_books():
    from app.services.scene_beats import follow_story, people_in_line

    assert people_in_line("The dog sits by the flower and the book.")[:3] == ["dog", "flower", "book"]
    scenes = [
        {"show": True, "kind": "picture", "text": "The dog sits by the flower.", "characters": "sits", "action": "sit", "motion": ""},
        {"show": True, "kind": "picture", "text": "and the book stays open.", "characters": "open", "action": "", "motion": ""},
    ]
    follow_story("A dog waits by a flower. The book stays open.", scenes)
    assert "dog" in scenes[0]["characters"]
    assert "flower" in scenes[0]["characters"]
    assert "book" in scenes[1]["characters"]
    assert "sits" not in scenes[0]["characters"]
    assert scenes[0]["rows"][0]["who"] in scenes[0]["characters"]


def test_a_room_line_walks_greets_and_leaves():
    from app.services.scene_beats import follow_story, scene_rows

    rows = scene_rows(
        "parent and family and room",
        "walk",
        "The figure eases across, then holds.",
        SPOKEN,
    )
    assert [(row["who"], row["move"]) for row in rows[:3]] == [
        ("parent", "Walk across"),
        ("parent", "Wave"),
        ("parent", "Wave, then drift out"),
    ]
    goodbye = scene_rows("parent and family and room", "", "The two sides ease apart, then hold.", "make sure you say goodbye to everyone individually.")
    assert goodbye[0]["who"] == "parent"
    assert goodbye[0]["move"] == "Wave, then drift out"
    offer = scene_rows("elder and parent and room and seat", "offer", "The figure eases across, then holds.", "and there are no more seats, get up and offer your seat.")
    assert any(row["who"] == "parent" and row["move"] == "Rise" for row in offer)
    assert any(row["who"] == "parent" and row["move"] == "Offer" for row in offer)
    assert any(row["who"] == "seat" and row["move"] == "Hold" for row in offer)
    assert all(row["who"] != "seat" or row["move"] == "Hold" for row in offer)
    assert all(row["who"] != "elder" or row["move"] == "Hold" for row in offer)
    enter = scene_rows("elder and parent and room", "comes", "The figure eases across, then holds.", "If an elder comes into a room and you're seated,")
    assert enter[0]["who"] == "elder"
    assert enter[0]["move"] == "Walk across"
    assert any(row["who"] == "parent" and row["move"] == "Sit" for row in enter)
    dinner = scene_rows("parents and dinner", "", "", "if it doesn't matter even if you're eating dinner, get up, find another spot to eat.")
    assert any(row["who"] == "parents" and row["move"] == "Rise" for row in dinner)
    assert any(row["who"] == "parents" and row["move"] == "Walk across" for row in dinner)
    mentors = scene_rows("mentors", "run", "", "talking to so many mentors who own and run")
    assert mentors[0]["move"] == "Hold"
    scenes = [
        {"show": True, "kind": "picture", "text": SPOKEN, "characters": "room", "action": "walk", "motion": "The figure eases across, then holds."},
        {"show": True, "kind": "picture", "text": "If an elder comes into a room and you're seated,", "characters": "elder", "action": "comes", "motion": ""},
        {"show": True, "kind": "picture", "text": "and there are no more seats, get up and offer your seat.", "characters": "seat", "action": "offer", "motion": ""},
    ]
    follow_story("This story follows parent and family and elder.", scenes)
    assert scenes[0]["rows"][0]["move"] == "Walk across"
    assert any(row["move"] == "Wave" for row in scenes[0]["rows"])
    assert "parent" in scenes[1]["characters"]
    assert any(row["who"] == "parent" and row["move"] == "Sit" for row in scenes[1]["rows"])
    assert any(row["who"] == "parent" and row["move"] in {"Rise", "Offer"} for row in scenes[2]["rows"])


def test_planned_story_cast_and_scene_actions_stay_aligned_on_non_parenting_talks():
    from app.services.scene_beats import character_bible, follow_story, scene_rows

    story = "A listener discovers financial freedom through two finance audiobooks, balancing money against health and life."
    planned_cast = [
        {"name": "listener", "look": "listener: young adult in slate jacket wearing headphones"},
        {"name": "crossover chart", "look": "crossover chart: clean rising blue curve crossing a flat gold expense line"},
        {"name": "health meter", "look": "health meter: glowing leaf-green vitality bar beside gold coins"},
    ]
    scenes = [
        {
            "show": True,
            "kind": "picture",
            "text": "full-time work can become optional and you can retire early.",
            "characters": "listener and crossover chart",
            "action": "closes laptop beside rising passive income curve",
            "motion": "listener closes the laptop and leans back smiling",
        },
        {
            "show": True,
            "kind": "picture",
            "text": "Next, Die with Zero explains that wealth grows as health declines.",
            "characters": "health meter",
            "action": "coins stack up while vitality bar dips",
            "motion": "gold coins rise as the green bar slowly drops",
        },
    ]
    bible = character_bible(story, scenes, planned_cast)
    bible_names = [entry["name"] for entry in bible]
    assert "listener" in bible_names
    assert "crossover chart" in bible_names
    assert "health meter" in bible_names
    listener_entry = next(entry for entry in bible if entry["name"] == "listener")
    assert "slate jacket" in listener_entry["visualDescription"]

    cast = follow_story(story, scenes, name="characters", planned_cast=planned_cast)
    assert "listener" in cast
    assert "you" not in scenes[0]["characters"]
    assert scenes[0]["characters"] == "listener and crossover chart"
    assert scenes[1]["characters"] == "health meter"
    # Action must populate row['does'] instead of collapsing to 'Hold'
    assert scenes[0]["rows"][0]["who"] == "listener"
    assert "closes laptop" in scenes[0]["rows"][0]["does"]
    assert "closes the laptop" in scenes[0]["rows"][0]["move"]
    assert scenes[1]["rows"][0]["who"] == "health meter"
    assert "coins stack up" in scenes[1]["rows"][0]["does"]

    rows = scene_rows("listener", "closes laptop and smiles", "listener leans back", "you can retire early")
    assert rows[0]["does"] == "closes laptop"
    assert rows[0]["move"] == "listener leans back"
