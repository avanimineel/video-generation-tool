from app.services.look_models import MOVE_MODELS, STILL_MODELS, assignment
from app.services.overlay_styles import FINISHES, LOOKS


def test_each_look_and_finish_names_its_model_and_clip():
    looks = [item["id"] for item in LOOKS]
    finishes = [item["id"] for item in FINISHES]
    assert looks == [
        "paper_cut", "flat_vector", "kinetic", "whiteboard", "stock", "clay",
        "anime", "comic", "collage", "infographic", "cinematic", "watercolor",
    ]
    for finish in finishes:
        story = assignment("paper_cut", finish, "story")
        caption = assignment("paper_cut", finish, "caption")
        assert story["plan"] == "gemini-3-flash-preview"
        assert caption["plan"] == "Qwen/Qwen2.5-3B-Instruct"
        assert story["still"] == STILL_MODELS[0] == "gemini-3.1-flash-image"
        assert story["still_fallback"] == ["gemini-2.5-flash-image", "@cf/black-forest-labs/flux-2-dev", "krea/krea-3", "flux"]
        assert story["move"] == MOVE_MODELS[0] == "veo-3.1-generate-preview"
        assert story["move_fallback"] == ["veo-2.0-generate-001", "kling/kling-2.5"]
        assert story["finish"].endswith(f"{finish}.png")
        kinetic = assignment("kinetic", finish, "story")
        assert kinetic["still"] == ""
        assert kinetic["move"] == ""
        assert kinetic["finish"].endswith(f"{finish}.png")
        drawn = assignment("flat_vector", finish, "story")
        assert drawn["still"] == STILL_MODELS[0]
        assert drawn["move"] == MOVE_MODELS[0]
        stock = assignment("stock", finish, "story")
        assert stock["still"] == ""
        assert stock["move"] == MOVE_MODELS[0]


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


def test_an_invalid_picture_key_tries_the_next_saved_key(monkeypatch, tmp_path):
    from app.services import look_models
    import google.genai as genai

    calls = []

    class FakeModels:
        def __init__(self, api_key):
            self.api_key = api_key

        def generate_content(self, **kwargs):
            calls.append(self.api_key)
            if self.api_key == "bad-key":
                raise RuntimeError("400 API_KEY_INVALID API key not valid")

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

    monkeypatch.setattr(look_models, "_google_keys", lambda: ["bad-key", "fresh-key"])
    monkeypatch.setattr(genai, "Client", FakeClient)
    made, note = look_models._gemini_still("a door", tmp_path / "still.png")
    assert calls == ["bad-key", "fresh-key"]
    assert made["model"] == "gemini-3.1-flash-image"
    assert note == ""


def test_one_limited_key_does_not_claim_another_was_tried(monkeypatch, tmp_path):
    from app.services import look_models
    import google.genai as genai

    class FakeModels:
        def generate_content(self, **kwargs):
            raise RuntimeError("429 RESOURCE_EXHAUSTED")

    class FakeClient:
        def __init__(self, api_key):
            self.models = FakeModels()

    monkeypatch.setattr(look_models, "_google_keys", lambda: ["spent-key"])
    monkeypatch.setattr(look_models, "_cursor_still", lambda *args, **kwargs: (None, "Cursor (composer-2.5) took too long and did not return a picture."))
    monkeypatch.setattr(genai, "Client", FakeClient)
    made, note = look_models._gemini_still("a door", tmp_path / "still.png")
    assert made is None
    assert "over its limit" in note
    assert "next saved key" not in note
    assert "composer-2.5" in note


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


class _Response:
    def __init__(self, status, payload=None, content=b"", headers=None):
        self.status_code = status
        self._payload = payload
        self.content = content
        self.headers = headers or {}

    def json(self):
        return self._payload


def test_cloudflare_decodes_the_picture(monkeypatch, tmp_path):
    import base64
    from app.services import look_models

    png = base64.b64encode(b"\x89PNG" + b"x" * 40).decode()

    def post(url, **kwargs):
        assert "@cf/black-forest-labs/flux-2-dev" in url
        assert kwargs["headers"]["Authorization"] == "Bearer cf-token-value"
        assert kwargs["files"]["width"][1] == "1080"
        assert kwargs["files"]["height"][1] == "1920"
        return _Response(200, {"result": {"image": png}}, headers={"content-type": "application/json"})

    monkeypatch.setattr(look_models, "_provider_key", lambda name: "a1b2c3d4e5f6789012345678abcdef01" if name.endswith("ACCOUNT_ID") else "cf-token-value")
    monkeypatch.setattr(look_models, "_http", lambda: type("Http", (), {"post": staticmethod(post)}))
    made, note = look_models._cloudflare_still("a door", tmp_path / "still.png")
    assert note == ""
    assert made["model"] == "@cf/black-forest-labs/flux-2-dev"
    assert (tmp_path / "still.png").read_bytes().startswith(b"\x89PNG")


def test_krea_animates_the_still_when_veo_does_not(monkeypatch, tmp_path):
    monkeypatch.setenv("LOOK_MODELS_LIVE", "1")
    from app.services import look_models

    still = tmp_path / "still.png"
    still.write_bytes(b"\x89PNG" + b"x" * 40)
    calls = []

    def post(url, **kwargs):
        calls.append(url)
        if url.endswith("/assets"):
            return _Response(200, {"image_url": "https://cdn.example/still.png"})
        if url.endswith("/kling/kling-2.5"):
            assert kwargs["json"]["start_image"] == "https://cdn.example/still.png"
            assert kwargs["json"]["aspect_ratio"] == "9:16"
            return _Response(200, {"job_id": "job-1", "status": "queued"})
        raise AssertionError(url)

    def get(url, **kwargs):
        if url.endswith("/jobs/job-1"):
            return _Response(200, {"status": "completed", "result": {"urls": ["https://cdn.example/move.mp4"]}})
        if url == "https://cdn.example/move.mp4":
            return _Response(200, content=b"mp4-bytes" + b"x" * 40)
        raise AssertionError(url)

    monkeypatch.setattr(look_models, "_provider_key", lambda name: "krea-studio-token-9f3ab2" if name == "KREA_API_KEY" else "")
    monkeypatch.setattr(look_models, "_veo_move", lambda *args, **kwargs: {"error": "The move model is not available on the saved keys, so this line keeps the graphic."})
    monkeypatch.setattr(look_models, "_http", lambda: type("Http", (), {"post": staticmethod(post), "get": staticmethod(get)}))
    made = look_models.animate("a door opens", still, tmp_path / "move.mp4")
    assert made["model"] == "kling/kling-2.5"
    assert (tmp_path / "move.mp4").read_bytes().startswith(b"mp4-bytes")
    assert any(url.endswith("/kling/kling-2.5") for url in calls)


def test_veo_starts_the_move_from_the_still(monkeypatch, tmp_path):
    from app.services import look_models
    import google.genai as genai

    still = tmp_path / "still.png"
    still.write_bytes(b"\x89PNG" + b"x" * 40)
    seen = {}

    class Video:
        video_bytes = b"mp4-from-still"
        uri = ""

    class Generated:
        video = Video()

    class Response:
        generated_videos = [Generated()]

    class Operation:
        done = True
        response = Response()

    class FakeModels:
        def generate_videos(self, **kwargs):
            seen["image"] = getattr(kwargs.get("source"), "image", None)
            seen["prompt"] = getattr(kwargs.get("source"), "prompt", "")
            return Operation()

    class FakeClient:
        def __init__(self, api_key):
            self.models = FakeModels()
            self.operations = self

        def get(self, operation):
            return operation

    monkeypatch.setenv("LOOK_MODELS_LIVE", "1")
    monkeypatch.setattr(look_models, "_google_keys", lambda: ["fresh-key"])
    monkeypatch.setattr(genai, "Client", FakeClient)
    made = look_models._veo_move("the guest waves", tmp_path / "move.mp4", still)
    assert made["model"] == "veo-3.1-generate-preview"
    assert seen["prompt"] == "the guest waves"
    assert seen["image"] is not None
    assert (tmp_path / "move.mp4").read_bytes() == b"mp4-from-still"


def test_a_missed_gemini_still_tries_cloudflare_then_krea(monkeypatch, tmp_path):
    from app.services import look_models

    monkeypatch.setenv("LOOK_MODELS_LIVE", "1")
    order = []

    def miss(name):
        def _miss(*args, **kwargs):
            order.append(name)
            return None, f"{name} missed"
        return _miss

    def krea(prompt, output_path):
        order.append("krea")
        output_path.write_bytes(b"jpg")
        return {"path": str(output_path), "model": look_models.KREA_STILL_MODEL}, ""

    def moved(prompt, still_path, output_path):
        order.append("animate")
        return {"path": "", "model": "", "error": "no animation"}

    monkeypatch.setattr(look_models, "_gemini_still", miss("gemini"))
    monkeypatch.setattr(look_models, "_cloudflare_still", miss("cloudflare"))
    monkeypatch.setattr(look_models, "_krea_still", krea)
    monkeypatch.setattr(look_models, "_flux_still", miss("flux"))
    monkeypatch.setattr(look_models, "animate", moved)
    made = look_models.generate_paper_cut("door", "opens", tmp_path / "out")
    assert order == ["gemini", "cloudflare", "krea", "animate"]
    assert made["model"] == "krea/krea-3"
    assert made["move_error"] == "no animation"


def test_the_backup_waits_when_the_free_limit_asks(monkeypatch, tmp_path):
    from app.services import look_models

    calls = []
    waits = []

    class Reply:
        def __init__(self, status, content=b"", headers=None, payload=None):
            self.status_code = status
            self.content = content
            self.headers = headers or {}
            self._payload = payload or {}
            self.text = ""

        def json(self):
            return self._payload

    def get(url, timeout=45):
        calls.append(url)
        if len(calls) == 1:
            return Reply(402, payload={"error": {"message": "Free limit reached. Retry after 2s"}})
        return Reply(200, content=b"\xff\xd8" + b"x" * 6000, headers={"content-type": "image/jpeg"})

    monkeypatch.setattr(look_models.time, "sleep", lambda seconds: waits.append(seconds))
    monkeypatch.setattr(look_models, "_http", lambda: None)
    import requests
    monkeypatch.setattr(requests, "get", get)
    made, note = look_models._flux_still("a room", tmp_path / "still.jpg", seed=7)
    assert note == ""
    assert made["model"] == look_models.FLUX_MODEL
    assert waits == [2]
    assert "seed=7" in calls[0]
    assert (tmp_path / "still.jpg").stat().st_size > 5000


def test_the_backup_still_loses_the_corner_mark(tmp_path):
    from PIL import Image, ImageDraw
    from app.services import look_models

    path = tmp_path / "still.jpg"
    image = Image.new("RGB", (80, 120), (20, 80, 90))
    draw = ImageDraw.Draw(image)
    draw.rectangle((40, 108, 78, 118), fill=(255, 255, 255))
    image.save(path, quality=92)
    look_models._strip_backup_mark(path)
    cleaned = Image.open(path)
    assert cleaned.size[1] < 120
    assert cleaned.size[0] == 80


def test_each_look_prompt_keeps_the_story_and_changes_only_the_drawing():
    from app.services.look_models import LOOK_STYLES, look_prompt, move_prompt

    context = {
        "story": "A guest walks into a room.",
        "spoken": "when you walk into a room, greet everyone in it",
        "cast": "guest, room",
        "bible": "guest: the same person in every scene of this story",
        "on_line": "guest, slate: greet everyone in it. Move: Wave. When “greet everyone in it”.",
    }
    paper = look_prompt("guest", "wave", {**context, "look": "paper_cut"})
    flat = look_prompt("guest", "wave", {**context, "look": "flat_vector"})
    clay = look_prompt("guest", "wave", {**context, "look": "clay"})
    assert "A paper-cut scene of guest." in paper
    assert "A flat vector scene of guest." in flat
    assert LOOK_STYLES["flat_vector"] in flat
    assert LOOK_STYLES["clay"] in clay
    assert "Cream paper cutout" not in flat
    for prompt in (paper, flat, clay):
        assert "A guest walks into a room." in prompt
        assert "These characters are in this story: guest, room." in prompt
        assert "On this line. guest, slate:" in prompt
    move = move_prompt("guest", "wave", {**context, "look": "flat_vector"})
    assert flat in move
    assert "Who, Does, Move, and When" in move
    edited = move_prompt("guest", "wave", {**context, "look": "flat_vector", "prompt": "Edited still of the guest."})
    assert edited.startswith("Edited still of the guest.")
    assert "Who, Does, Move, and When" in edited


def test_each_look_card_is_shared_by_the_still_and_the_move():
    from app.services.look_models import LOOK_DETAILS, look_brief, look_prompt, move_prompt
    from app.services.overlay_styles import LOOKS

    assert [item["id"] for item in LOOKS] == list(LOOK_DETAILS)
    flat = look_brief("flat_vector")
    paper = look_brief("paper_cut")
    assert "Look: Flat vector." in flat
    assert "sprite sheet" in flat
    assert "paper-craft photo" in flat
    assert "#2F6FED" in flat
    assert "Turnaround:" in flat
    assert "Reject:" in flat
    assert "Look: Paper cut." in paper
    assert "Cream paper" in paper
    assert "#F5F0E6" in paper
    for look_id, card in LOOK_DETAILS.items():
        brief = look_brief(look_id)
        assert card["palette"] in brief
        assert card["turnaround"] in brief
        assert card["reject"] in brief
        assert card["references"]
    still = look_prompt("book", "open", {"look": "flat_vector", "spoken": "this book opened my eyes"})
    move = move_prompt("book", "open", {"look": "flat_vector", "spoken": "this book opened my eyes"})
    assert flat in still
    assert flat in move
    assert "Keep the selected look for the whole move." in move
    assert "Look: Paper cut." not in still


def test_prompts_are_front_loaded_deduplicated_and_krea_preserves_motion_rows():
    from app.services.look_models import compact_move_prompt, look_brief, look_prompt, move_prompt

    context = {
        "look": "flat_vector",
        "story": "A guest walks into a room and greets everyone.",
        "spoken": "when you walk into a room, greet everyone in it",
        "cast": "guest, room",
        "bible": "guest: tall flat vector character wearing a blue jacket",
        "on_line": "guest, blue: greet everyone in it. Move: Wave. When “greet everyone in it”.",
    }
    still = look_prompt("guest", "wave", context)
    brief = look_brief("flat_vector")
    assert still.count(brief) == 1
    assert still.index("Subject: guest.") < still.index(brief)
    assert still.index("On this line.") < still.index(brief)

    move = move_prompt("guest", "wave", context)
    assert move.count(brief) == 1
    assert move.count("On this line.") == 1
    assert "an animal looks like that animal" not in still
    assert "Before: ." not in still

    padded = ("filler detail " * 140) + " Animate this still. On this line. guest, blue: greet everyone. Move: Wave."
    compacted = compact_move_prompt(padded, 1500)
    assert len(compacted) <= 1500
    assert "Animate this still." in compacted
    assert "Move: Wave." in compacted


def test_per_run_circuit_breaker_skips_exhausted_providers_after_first_scene(monkeypatch, tmp_path):
    from app.services import look_models
    import google.genai as genai

    counts = {"gemini": 0, "cloudflare": 0, "krea": 0}

    class FakeModels:
        def generate_content(self, **kwargs):
            counts["gemini"] += 1
            raise RuntimeError("429 RESOURCE_EXHAUSTED")

    class FakeClient:
        def __init__(self, api_key):
            self.models = FakeModels()

    def fake_post(url, **kwargs):
        if "cloudflare.com" in url:
            counts["cloudflare"] += 1
            return _Response(429, {"errors": [{"message": "limit"}]})
        if "krea.ai" in url:
            counts["krea"] += 1
            return _Response(402, {"message": "API balance empty"})
        raise AssertionError(url)

    monkeypatch.setattr(look_models, "_google_keys", lambda: ["spent-key"])
    monkeypatch.setattr(look_models, "_provider_key", lambda name: "a1b2c3d4e5f6789012345678abcdef01" if "ACCOUNT" in name else "valid-token-value")
    monkeypatch.setattr(look_models, "_cursor_still", lambda *a, **k: (None, "Cursor did not return a picture."))
    monkeypatch.setattr(look_models, "_http", lambda: type("Http", (), {"post": staticmethod(fake_post)}))
    monkeypatch.setattr(genai, "Client", FakeClient)

    look_models.begin_picture_run()
    try:
        # Scene 1 trips Gemini (429), Cloudflare (429), and Krea (402)
        look_models._gemini_still("scene 1", tmp_path / "s1.png")
        look_models._cloudflare_still("scene 1", tmp_path / "c1.png")
        look_models._krea_still("scene 1", tmp_path / "k1.jpg")
        assert counts == {"gemini": 1, "cloudflare": 1, "krea": 1}

        # Scene 2 skips all three immediately without making redundant calls
        _, g_note = look_models._gemini_still("scene 2", tmp_path / "s2.png")
        _, c_note = look_models._cloudflare_still("scene 2", tmp_path / "c2.png")
        _, k_note = look_models._krea_still("scene 2", tmp_path / "k2.jpg")
        assert counts == {"gemini": 1, "cloudflare": 1, "krea": 1}
        assert "over its limit" in g_note
        assert "Cloudflare" in c_note
        assert "Krea" in k_note
    finally:
        look_models.end_picture_run()


def test_compact_still_prompt_strips_rulebook_and_negative_triggers():
    from app.services.look_models import LOOK_STYLE_DNA, compact_still_prompt, look_prompt, style_dna
    from app.services.overlay_styles import LOOKS

    assert set(item["id"] for item in LOOKS) == set(LOOK_STYLE_DNA)
    verbose = look_prompt(
        "Money and Person",
        "Person holding glowing banknote",
        {
            "look": "flat_vector",
            "spoken": "First, your money or your life.",
            "before": "Two finance books.",
            "after": "Which one would you choose?",
            "story": "Money is life energy.",
            "on_line": "Money and Person, slate: Person holding glowing banknote. Move: Hold.",
        },
    )
    cleaned = compact_still_prompt(verbose, "flat_vector", limit=650)
    assert len(cleaned) <= 650
    assert style_dna("flat_vector") in cleaned
    assert "Turnaround:" not in cleaned
    assert "Reject:" not in cleaned
    assert "photoreal" not in cleaned.lower()
    assert "3d shading" not in cleaned.lower()
    # Already concise custom prompts stay intact
    assert compact_still_prompt("Clean 2D flat-vector scene of a golden hourglass banknote.", "flat_vector") == "Clean 2D flat-vector scene of a golden hourglass banknote."
