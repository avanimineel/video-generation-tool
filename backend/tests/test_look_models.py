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


def test_the_next_gemini_key_is_used_when_the_first_is_over_its_limit(monkeypatch, tmp_path):
    from app.services import look_models
    import google.genai as genai

    calls = []

    class FakeModels:
        def __init__(self, key):
            self.key = key

        def generate_content(self, **kwargs):
            calls.append(self.key)
            if self.key == "spent-key":
                raise RuntimeError("429 RESOURCE_EXHAUSTED")

            class Inline:
                data = b"png-bytes"

            class Part:
                inline_data = Inline()

            class Response:
                parts = [Part()]

            return Response()

    class FakeClient:
        def __init__(self, api_key):
            self.models = FakeModels(api_key)

    monkeypatch.setattr(look_models, "_google_keys", lambda: ["spent-key", "fresh-key"])
    monkeypatch.setattr(genai, "Client", FakeClient)
    made, note = look_models._gemini_still("a door", tmp_path / "still.png")
    assert calls == ["spent-key", "fresh-key"]
    assert made["model"] == "gemini-3.1-flash-image"
    assert note == ""
    assert (tmp_path / "still.png").read_bytes() == b"png-bytes"


def test_a_text_reply_from_cursor_is_not_a_picture(monkeypatch, tmp_path):
    from app.services import look_models
    import google.genai as genai

    class FakeModels:
        def generate_content(self, **kwargs):
            raise RuntimeError("429 RESOURCE_EXHAUSTED")

    class FakeClient:
        def __init__(self, api_key):
            self.models = FakeModels()

    monkeypatch.setattr(look_models, "_google_keys", lambda: ["spent-key"])
    monkeypatch.setattr(look_models, "_cursor_still", lambda *args, **kwargs: (None, "Cursor (composer-2.5) was asked and returned words, not a picture."))
    monkeypatch.setattr(genai, "Client", FakeClient)
    made, note = look_models._gemini_still("a door", tmp_path / "still.png")
    assert made is None
    assert "composer-2.5" in note
    assert "words" in note


def test_a_missed_model_is_not_called_during_tests():
    from pathlib import Path
    from app.services.look_models import generate_paper_cut
    assert generate_paper_cut("book", "open", Path("/tmp/paper-cut-test")) is None
