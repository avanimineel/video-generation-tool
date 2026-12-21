import os

from app.services.look_training import examples_for, grounded, train_lines, train_media


def _brief(subject):
    return {"subject": subject, "action": "", "setting": "", "entities": [subject]}


def test_a_brief_must_use_words_from_the_spoken_line():
    spoken = "offer your seat to the elder"
    assert grounded(_brief("elder seat"), spoken)
    assert not grounded(_brief("open door"), spoken)


def test_two_grounded_lines_promote_a_look_model(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    lines = ["offer your seat to the elder", "the elder walks in"]

    def analyze(rows, _look):
        return {index: _brief("elder") for index, _text in enumerate(rows)}

    report = train_lines(lines, "paper_cut", analyze)
    assert report["promoted"] is True
    assert report["trained_briefs"] == 2
    saved = examples_for("paper_cut")
    assert saved[0]["card"]["subject"] == "elder"
    again = train_lines(["hello there friend"], "paper_cut", analyze)
    assert again["promoted"] is False
    assert "two spoken lines" in again["reason"]


def test_an_ungrounded_model_does_not_train(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)

    def analyze(rows, _look):
        return {index: _brief("open door") for index, _text in enumerate(rows)}

    report = train_lines(["offer your seat to the elder", "the elder walks in"], "kinetic", analyze)
    assert report["promoted"] is False
    assert examples_for("kinetic") == []


def _captions(*lines):
    return [type("Caption", (), {"text": line, "translated_text": line})() for line in lines]


def test_an_uploaded_video_trains_from_its_own_speech(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    video = tmp_path / "clip.mp4"
    video.write_bytes(b"video")

    def transcribe(path, domain):
        assert path == str(video)
        assert domain == "medical"
        return _captions("offer your seat to the elder", "the elder walks in")

    def analyze(rows, _look):
        return {index: _brief("elder") for index, _text in enumerate(rows)}

    report = train_media(str(video), "paper_cut", "medical", transcribe, analyze)
    assert report["promoted"] is True
    assert report["source"] == "clip.mp4"
    assert examples_for("paper_cut")[0]["card"]["subject"] == "elder"


def test_unreadable_speech_is_not_trained(tmp_path):
    video = tmp_path / "clip.mp4"
    video.write_bytes(b"video")

    def transcribe(_path, _domain):
        raise RuntimeError("whisper down")

    try:
        train_media(str(video), "kinetic", "general", transcribe)
    except ValueError as exc:
        assert "speech" in str(exc).lower()
    else:
        raise AssertionError("unreadable speech was trained")


def test_upload_route_keeps_the_file_out_of_a_project(monkeypatch, tmp_path):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.api import training as training_api

    monkeypatch.setattr("app.core.config.settings.projects_dir", tmp_path)
    seen = {}

    def fake_train(path, look_id, domain):
        seen["path"] = path
        seen["look"] = look_id
        seen["domain"] = domain
        return {"promoted": True, "reason": "Held-back line was not worse.", "look": look_id, "trained_briefs": 2}

    monkeypatch.setattr("app.services.look_training.train_media", fake_train)
    app = FastAPI()
    app.include_router(training_api.router)
    client = TestClient(app)
    uploaded = client.post(
        "/api/training/look-upload?look_id=paper_cut&domain=medical",
        content=b"fake-video",
        headers={"x-filename": "clip.mp4"},
    )
    assert uploaded.status_code == 200
    assert seen["look"] == "paper_cut"
    assert seen["domain"] == "medical"
    assert os.path.isfile(seen["path"])
    assert "look_uploads" in seen["path"]
    rejected = client.post(
        "/api/training/look-upload?look_id=paper_cut",
        content=b"hello",
        headers={"x-filename": "notes.txt"},
    )
    assert rejected.status_code == 400


def test_paper_cut_learns_from_the_spoken_line_when_the_model_has_no_look(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.look_training._ask_model", lambda *_args: {})
    lines = [
        "Here are five non-negotiable traditional values I incorporate into my parenting.",
        "when you walk into a room, greet everyone in it",
        "get up and offer your seat",
    ]
    report = train_lines(lines, "paper_cut")
    assert report["promoted"] is True
    saved = examples_for("paper_cut")
    assert saved[-1]["card"]["subject"] == "seat"
    assert saved[-1]["card"]["action"] == "offer"
    stored = (tmp_path / "look_models" / "paper_cut.json").read_text(encoding="utf-8")
    assert "references" in stored
    assert "shapes.png" in stored or "figure.png" in stored
    from app.services.look_models import paper_prompt
    prompt = paper_prompt("seat", "offer")
    assert "reference images" in prompt
    assert "seat" in prompt


def test_a_trained_look_keeps_its_drawing_card(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    lines = ["offer your seat to the elder", "the elder walks in"]

    def analyze(rows, _look):
        return {index: _brief("elder") for index, _text in enumerate(rows)}

    report = train_lines(lines, "flat_vector", analyze)
    assert report["promoted"] is True
    saved = (tmp_path / "look_models" / "flat_vector.json").read_text(encoding="utf-8")
    assert "Flat vector illustration" in saved
    assert "Look: Flat vector." in saved
    assert "references" not in saved


def test_an_unknown_look_is_refused():
    try:
        train_lines(["one two three", "four five six"], "not_a_look", lambda *_args: {})
    except ValueError as exc:
        assert "look" in str(exc).lower()
    else:
        raise AssertionError("unknown look was trained")
