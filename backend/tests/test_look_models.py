from app.services.look_models import MOVE_MODELS, STILL_MODELS, assignment
from app.services.overlay_styles import FINISHES, LOOKS


def test_each_look_and_finish_names_its_model_and_clip():
    looks = [item["id"] for item in LOOKS]
    finishes = [item["id"] for item in FINISHES]
    assert looks == ["paper_cut", "kinetic"]
    for finish in finishes:
        story = assignment("paper_cut", finish, "story")
        caption = assignment("paper_cut", finish, "caption")
        assert story["plan"] == "gemini-3-flash-preview"
        assert caption["plan"] == "Qwen/Qwen2.5-3B-Instruct"
        assert story["still"] == STILL_MODELS[0] == "gemini-3.1-flash-image"
        assert story["still_fallback"] == ["gemini-2.5-flash-image", "flux"]
        assert story["move"] == MOVE_MODELS[0] == "veo-3.1-generate-preview"
        assert story["move_fallback"] == ["veo-2.0-generate-001"]
        assert story["finish"].endswith(f"{finish}.png")
        kinetic = assignment("kinetic", finish, "story")
        assert kinetic["still"] == ""
        assert kinetic["move"] == ""
        assert kinetic["finish"].endswith(f"{finish}.png")


def test_a_missed_model_is_not_called_during_tests():
    from pathlib import Path
    from app.services.look_models import generate_paper_cut
    assert generate_paper_cut("book", "open", Path("/tmp/paper-cut-test")) is None
