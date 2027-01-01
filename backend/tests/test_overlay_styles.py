from types import SimpleNamespace

from app.services.overlay_styles import (
    PUNCH_FRAMES,
    ease_out,
    motion_seconds,
    add_look_overlays,
    add_punch_ins,
    apply_kinetic_captions,
    constrain_decisions,
    paint_look_effect,
    recommended_ids,
    styles_for_domain,
)


def test_a_look_is_one_package_and_a_finish_is_one_extra():
    from app.services.overlay_styles import default_look, finish_from_styles, look_from_styles, package_styles
    assert default_look("medical") == "paper_cut"
    assert default_look("sports") == "kinetic"
    styles = package_styles("paper_cut", "confetti", "general")
    assert styles[0] == "paper_purple"
    assert "confetti" in styles
    assert "flat_vector" not in styles
    assert "film" not in styles
    framed = package_styles("paper_cut", "streaming", "general")
    assert framed == ["paper_purple", "sfx", "streaming"]
    from app.services.overlay_styles import look_label
    assert look_label("flat_vector") == "Flat vector"
    assert look_label("paper_cut") == "Paper cut"
    assert look_from_styles(["paper_purple", "film", "sfx"]) == "paper_cut"
    assert finish_from_styles(["paper_purple", "film", "sfx"], "paper_cut") == "film"
    assert look_from_styles(["film"]) == ""


def test_finance_recommends_numbers_and_not_a_product_shot():
    recommended = set(recommended_ids("finance"))
    assert "data_callouts" in recommended
    assert "kinetic_captions" in recommended
    assert "product_swap" not in recommended
    assert {row["id"] for row in styles_for_domain("real estate")} >= {"location_maps", "data_callouts"}


def test_unselected_kinetic_title_is_left_out():
    decision = SimpleNamespace(strategy="KINETIC_TYPOGRAPHY", intervene=True, rationale="", asset=SimpleNamespace())
    constrain_decisions([decision], ["punch_in"], True)
    assert decision.strategy == "NO_INTERVENTION"
    assert decision.intervene is False


def test_a_chosen_place_becomes_a_map_search():
    asset = SimpleNamespace(retrieval_query="", alternate_queries=[], desired_visual_description="")
    decision = SimpleNamespace(strategy="MAP", intervene=True, rationale="", anchor_phrase="Mumbai", display_text="", intent="ILLUSTRATE", asset=asset)
    constrain_decisions([decision], ["location_maps"], True)
    assert decision.strategy == "STOCK_IMAGE"
    assert "Mumbai" in asset.retrieval_query


def test_kinetic_choice_highlights_the_spoken_word():
    style = SimpleNamespace(has_highlight=False, highlight_bounce=False, highlight_active_color="", highlight_scale=1, font_weight="400", animation_type="none")
    caption = SimpleNamespace(style=style)
    state = SimpleNamespace(captions=[caption])
    apply_kinetic_captions(state, ["kinetic_captions"], True)
    assert style.has_highlight is True
    assert style.highlight_bounce is True
    assert style.highlight_active_color == "#F5E642"


def test_looks_stay_separate_and_follow_the_domain():
    ids = {row["id"] for row in styles_for_domain("general")}
    for key in ("camera", "confetti", "paper", "fog", "film", "streaming", "glitch", "storm", "light_leak", "space"):
        assert key in ids
    assert "look_effects" not in ids
    finance = set(recommended_ids("finance"))
    sports = set(recommended_ids("sports"))
    education = set(recommended_ids("education"))
    assert "paper" in finance and "confetti" not in finance
    assert "storm" in sports and "confetti" in sports
    assert "space" in education and "glitch" not in education


def test_a_fixed_chart_is_not_offered_as_a_look():
    from app.services.overlay_styles import finishes_for_domain, look_from_styles, looks_for_domain, package_styles
    ids = {row["id"] for row in styles_for_domain("education")}
    for key in ("flat_vector", "scrapbook", "flat_infographic", "paper_craft"):
        assert key in ids
    offered = {row["id"] for row in looks_for_domain("education")}
    assert offered == {
        "paper_cut", "flat_vector", "kinetic", "whiteboard", "stock", "clay",
        "anime", "comic", "collage", "infographic", "cinematic", "watercolor", "y2k_scrapbook",
    }
    assert look_from_styles(["y2k_scrapbook_scene", "sfx"]) == "y2k_scrapbook"
    assert {row["club"] for row in looks_for_domain("education")} == {"picture", "type"}
    assert look_from_styles(["flat_cartoon", "sfx"]) == "flat_vector"
    assert look_from_styles(["stock_scene"]) == "stock"
    assert "flat_vector" not in package_styles("flat_vector", "", "general")
    assert {row["motion"] for row in looks_for_domain("education")} == {"both"}
    finish_ids = {row["id"] for row in finishes_for_domain("education")}
    assert {"film", "camera", "streaming", "confetti", "storm", "glitch", "light_leak"} <= finish_ids
    assert "fog" not in finish_ids and "paper" not in finish_ids and "flat_vector" not in finish_ids


def test_a_second_layer_does_not_cover_the_first():
    stock = SimpleNamespace(id="stock", template_id="youtube_insert", start=5.5, end=8.0, parameters={})
    captions = [
        SimpleNamespace(start=0.2, end=1.2, text="Welcome to my home.", translated_text=""),
        SimpleNamespace(start=5.5, end=8.0, text="Take your shoes off.", translated_text=""),
    ]
    state = SimpleNamespace(duration_seconds=12, captions=captions)
    graphics = add_look_overlays(state, [stock], ["paper_craft", "film"], True)
    looks = [item for item in graphics if item.template_id == "look_effect"]
    assert [item.parameters["effect"] for item in looks] == ["film"]
    film = looks[0]
    assert film.end <= 5.5 or film.start >= 8.0
    illustrated = SimpleNamespace(strategy="STOCK_IMAGE", intervene=True, rationale="", visual_role="illustration", asset=SimpleNamespace())
    evidence = SimpleNamespace(strategy="STOCK_IMAGE", intervene=True, rationale="", visual_role="evidence", asset=SimpleNamespace())
    constrain_decisions([illustrated, evidence], ["flat_vector"], True)
    assert illustrated.strategy == "STOCK_IMAGE"
    assert evidence.strategy == "STOCK_IMAGE"


def test_a_fixed_chart_is_not_repeated_on_every_caption():
    captions = [
        SimpleNamespace(start=1.0, end=3.0, text="Take your shoes off.", translated_text=""),
        SimpleNamespace(start=4.0, end=6.5, text="Open the door.", translated_text=""),
    ]
    state = SimpleNamespace(duration_seconds=12, captions=captions)
    graphics = add_look_overlays(state, [], ["paper_craft", "flat_vector", "scrapbook", "flat_infographic"], True)
    assert graphics == []
    frame = add_look_overlays(state, [], ["streaming"], True)
    assert [item.parameters["effect"] for item in frame] == ["streaming"]


def test_each_finish_is_placed_once():
    state = SimpleNamespace(duration_seconds=24, captions=[])
    graphics = add_look_overlays(state, [], ["film", "camera"], True)
    effects = [item.parameters["effect"] for item in graphics]
    assert effects == ["camera", "film"]


def test_each_selected_look_is_its_own_overlay():
    state = SimpleNamespace(duration_seconds=24, captions=[])
    graphics = add_look_overlays(state, [], ["film", "camera"], True)
    assert [item.parameters["effect"] for item in graphics[:2]] == ["camera", "film"]
    assert all(item.template_id == "look_effect" for item in graphics)
    kept = add_look_overlays(state, graphics, ["camera"], True)
    assert {item.parameters["effect"] for item in kept} == {"camera"}


def test_paper_cut_skips_network_pictures_and_keeps_evidence():
    from app.services.paper_cut_motion import PAPER_CUT_LINE
    illustrated = SimpleNamespace(strategy="STOCK_IMAGE", intervene=True, rationale="shoes at the door", visual_role="illustration", asset=SimpleNamespace())
    video = SimpleNamespace(strategy="BROLL_VIDEO", intervene=True, rationale="welcome mat", visual_role="illustration", asset=SimpleNamespace())
    evidence = SimpleNamespace(strategy="STOCK_IMAGE", intervene=True, rationale="named fact", visual_role="evidence", asset=SimpleNamespace())
    constrain_decisions([illustrated, video, evidence], ["paper_purple"], True)
    assert illustrated.strategy == "NO_INTERVENTION"
    assert illustrated.rationale == PAPER_CUT_LINE
    assert video.strategy == "NO_INTERVENTION"
    assert evidence.strategy == "STOCK_IMAGE"


def test_a_finish_clip_is_placed_and_a_chart_is_not_drawn():
    from PIL import Image
    image = Image.new("RGB", (64, 96), (8, 8, 8))
    paint_look_effect(image, "light_leak", 1.0)
    assert image.getpixel((4, 4)) != (8, 8, 8)
    craft = Image.new("RGB", (120, 180), (8, 8, 8))
    paint_look_effect(craft, "paper_craft", 1.0)
    assert craft.getpixel((40, 80)) == (8, 8, 8)
    bare = Image.new("RGB", (80, 120), (8, 8, 8))
    paint_look_effect(bare, "paper_purple", 0.5, {"scene_start": 0})
    assert bare.getpixel((40, 60)) == (8, 8, 8)


def test_a_paper_still_keeps_its_shape_on_the_card(tmp_path):
    from PIL import Image

    still = tmp_path / "paper.jpg"
    Image.new("RGB", (40, 80), (200, 40, 40)).save(still)
    canvas = Image.new("RGB", (100, 200), (8, 8, 8))
    paint_look_effect(canvas, "paper_purple", 1.0, {"scene_start": 0, "media_path": str(still)})
    assert canvas.getpixel((18, 30)) == (8, 8, 8)
    assert canvas.getpixel((50, 30))[0] > 150
    assert canvas.getpixel((50, 120)) == (8, 8, 8)


def test_the_overlay_stays_off_the_speaker_head():
    from app.services.overlay_styles import paper_overlay_box

    top = paper_overlay_box((0.306, 0.569))
    assert top["section"] == "top"
    assert top["top"] + top["height"] <= 0.306
    high = paper_overlay_box((0.16, 0.40))
    assert high["section"] == "lower"
    assert high["top"] >= 0.40


def test_a_move_arrives_on_an_ease_out_and_then_holds():
    assert motion_seconds(PUNCH_FRAMES) == 0.4
    assert ease_out(1) == 1
    assert ease_out(0.5) > 0.8


def test_punch_in_adds_a_short_zoom_on_a_number():
    caption = SimpleNamespace(start=2.0, end=4.0, text="Save 20 percent", translated_text="Save 20 percent")
    state = SimpleNamespace(captions=[caption])
    graphics = add_punch_ins(state, [], ["punch_in"], True)
    assert len(graphics) == 1
    assert graphics[0].template_id == "source_reframe"
    assert graphics[0].parameters["end_scale"] == 1.12
    assert graphics[0].parameters["motion_curve"] == "ease_out"
    assert graphics[0].parameters["motion_frames"] == 12


def test_industry_overlay_layout_planner_and_paint_modes(tmp_path):
    from PIL import Image
    from app.services.overlay_styles import choose_overlay_layout, overlay_layout_box, paint_look_effect

    assert choose_overlay_layout("flat_vector", scene_index=0, total_scenes=6, duration=4.5, subject="Reader and Audiobook") == "split_50_50"
    assert choose_overlay_layout("cinematic", scene_index=0, total_scenes=6, duration=4.5, subject="Office") == "full_cutaway"
    assert choose_overlay_layout("flat_vector", scene_index=2, total_scenes=6, duration=4.0, subject="Crossover Chart", prev_layout="split_50_50") == "full_cutaway"
    assert choose_overlay_layout("flat_vector", scene_index=1, total_scenes=6, duration=1.5, subject="Reader and Scale", prev_layout="split_50_50") == "floating_card"
    assert choose_overlay_layout("flat_vector", scene_index=3, total_scenes=6, duration=4.0, subject="Reader", prev_layout="split_50_50", preferred="full_cutaway") == "full_cutaway"
    assert choose_overlay_layout("y2k_scrapbook", scene_index=0, total_scenes=5, duration=3.5, subject="Boombox") == "split_50_50"
    y2k_box = overlay_layout_box("floating_card", "y2k_scrapbook", (0.24, 0.50))
    assert y2k_box["border"] == "#FF3EA5"
    assert y2k_box["radius"] == 8

    card_box = overlay_layout_box("floating_card", "flat_vector", (0.24, 0.50))
    assert card_box["layout"] == "floating_card"
    assert card_box["top"] >= 0.47
    assert card_box["top"] + card_box["height"] <= 0.80
    assert card_box["width"] == 0.62

    still = tmp_path / "scene.png"
    Image.new("RGB", (108, 192), (40, 120, 220)).save(still)
    for mode, check_pt in (("full_cutaway", (10, 180)), ("split_50_50", (50, 40)), ("floating_card", (54, 120))):
        box = overlay_layout_box(mode, "flat_vector", (0.24, 0.50))
        canvas = Image.new("RGB", (108, 192), (10, 10, 10))
        paint_look_effect(
            canvas,
            "flat_cartoon",
            1.0,
            {
                "scene_start": 0.0,
                "scene_end": 4.0,
                "media_path": str(still),
                "overlay_layout": box["layout"],
                "overlay_top": box["top"],
                "overlay_height": box["height"],
                "overlay_width": box["width"],
                "overlay_radius": box["radius"],
                "overlay_border": box["border"],
            },
        )
        assert canvas.getpixel(check_pt)[2] > 150


def test_split_50_50_reframes_speaker_face_into_bottom_half_without_overlap(tmp_path):
    from PIL import Image, ImageDraw
    from app.services.overlay_styles import overlay_layout_box, paint_look_effect, split_speaker_focus_y

    # Verify head stays completely inside bottom-50% crop slice [0.5*p, 0.5*p + 0.5] across diverse framings
    for head_top, head_bottom in ((0.259, 0.540), (0.397, 0.625), (0.10, 0.34), (0.48, 0.72)):
        p = split_speaker_focus_y((head_top, head_bottom))
        vis_top = 0.5 * p
        vis_bottom = vis_top + 0.5
        assert vis_top <= head_top, f"clipped top of head for {(head_top, head_bottom)}: p={p}"
        assert vis_bottom >= head_bottom, f"clipped bottom of head for {(head_top, head_bottom)}: p={p}"
        card = overlay_layout_box("floating_card", "flat_vector", (head_top, head_bottom))
        card_top, card_bottom = card["top"], card["top"] + card["height"]
        assert card_bottom <= head_top + 0.001 or card_top >= head_bottom - 0.001

    # Verify paint_look_effect moves a bright green speaker face from y=28%..48% into the bottom half (y>=50%)
    speaker = Image.new("RGB", (108, 192), (20, 20, 20))
    ImageDraw.Draw(speaker).rectangle((20, 54, 88, 92), fill=(30, 230, 60))
    still = tmp_path / "scene.png"
    Image.new("RGB", (108, 192), (220, 60, 40)).save(still)
    box = overlay_layout_box("split_50_50", "flat_vector", (0.28, 0.48))
    paint_look_effect(
        speaker,
        "flat_cartoon",
        1.0,
        {
            "scene_start": 0.0,
            "scene_end": 4.0,
            "media_path": str(still),
            "overlay_layout": "split_50_50",
            "overlay_height": 0.50,
            "overlay_border": box["border"],
            "speaker_focus_y": box["speaker_focus_y"],
        },
    )
    # Top 50% shows the red scene still
    assert speaker.getpixel((54, 40))[0] > 180
    # Bottom 50% contains the reframed bright green speaker face (not covered!)
    bottom_greens = [speaker.getpixel((54, y))[1] for y in range(100, 185)]
    assert max(bottom_greens) > 180
