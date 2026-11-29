from app.services.look_training import examples_for, grounded, train_lines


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


def test_an_unknown_look_is_refused():
    try:
        train_lines(["one two three", "four five six"], "not_a_look", lambda *_args: {})
    except ValueError as exc:
        assert "look" in str(exc).lower()
    else:
        raise AssertionError("unknown look was trained")
