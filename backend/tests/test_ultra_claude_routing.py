"""Tests for Google AI Ultra Claude routing via headless `agy` CLI with circuit breaker & Gemini fallback."""
from __future__ import annotations

import json
from types import SimpleNamespace

from app.services import editorial_planner as ep
from app.services import look_models, motion_card, tactile_explainer
from app.services.studio import agents as studio_agents


def test_agy_json_uses_structured_output_and_strips_gemini_byok_env(monkeypatch):
    ep.reset_agy_circuit_breaker()
    monkeypatch.setenv("AGY_JSON_LIVE", "1")
    monkeypatch.setenv("GEMINI_API_KEY", "personal-key-must-not-leak-to-agy")
    monkeypatch.setattr(ep, "agy_bin", lambda: "/usr/local/bin/agy")

    seen = {}

    def fake_run(cmd, cwd=None, env=None, stdin=None, capture_output=True, text=True, timeout=None):
        seen["cmd"] = cmd
        seen["env"] = dict(env or {})
        payload = {
            "status": "SUCCESS",
            "response": '{"image_prompt": "Tactile paper diorama."}',
            "structured_output": {"image_prompt": "Tactile paper diorama."},
        }
        return SimpleNamespace(returncode=0, stdout=json.dumps(payload), stderr="")

    import subprocess

    monkeypatch.setattr(subprocess, "run", fake_run)
    result = ep.agy_json(
        "Direct this scene",
        schema={"type": "object", "properties": {"image_prompt": {"type": "string"}}},
        model="claude-sonnet-5-5-medium",
    )
    assert result == {"image_prompt": "Tactile paper diorama."}
    assert "--model" in seen["cmd"] and "claude-sonnet-5-5-medium" in seen["cmd"]
    assert "--json-schema" in seen["cmd"]
    assert "--disable-slash-commands" in seen["cmd"]
    assert "GEMINI_API_KEY" not in seen["env"]


def test_agy_circuit_breaker_falls_over_from_claude_to_ultra_gemini_and_remembers_cooldown(monkeypatch):
    ep.reset_agy_circuit_breaker()
    monkeypatch.setenv("AGY_JSON_LIVE", "1")
    monkeypatch.setattr(ep, "agy_bin", lambda: "/usr/local/bin/agy")

    tried = []

    def fake_cli(binary, prompt, model, schema=None, timeout=90):
        tried.append(model)
        if "claude" in model:
            raise RuntimeError("agy (claude-opus-5-5-medium) status ERROR: rate limit quota reached")
        return {"story": "Money is life energy.", "why": "Clear arc", "boards": []}

    monkeypatch.setattr(ep, "_run_agy_cli", fake_cli)

    # First call tries Claude Opus, trips Claude cooldown, and immediately succeeds on Ultra Gemini Neon
    first, first_model = ep.ultra_json_with_meta("Plan story", stage="story")
    assert first["story"] == "Money is life energy."
    assert first_model == ep.AGY_FALLBACK_MODEL
    assert tried == ["claude-opus-5-5-medium", ep.AGY_FALLBACK_MODEL]

    # Second call skips Claude immediately (cooldown active) and goes straight to Ultra Gemini Neon
    second, second_model = ep.ultra_json_with_meta("Direct scene", stage="director")
    assert second_model == ep.AGY_FALLBACK_MODEL
    assert tried == ["claude-opus-5-5-medium", ep.AGY_FALLBACK_MODEL, ep.AGY_FALLBACK_MODEL]
    ep.reset_agy_circuit_breaker()


def test_ultra_json_falls_back_to_direct_gemini_http_when_agy_unavailable(monkeypatch):
    ep.reset_agy_circuit_breaker()
    monkeypatch.setenv("AGY_JSON_LIVE", "1")
    monkeypatch.setattr(ep, "agy_bin", lambda: None)

    called = {}

    def fake_gemini(prompt, schema=None, timeout=75, temperature=0.2):
        called["prompt"] = prompt
        return {"ok": True}

    monkeypatch.setattr(ep, "gemini_json", fake_gemini)
    data, model = ep.ultra_json_with_meta("Hello", stage="director")
    assert data == {"ok": True}
    assert model == "gemini-2.5-flash"
    assert called["prompt"] == "Hello"


def test_story_director_and_motion_route_through_ultra_claude_when_live(monkeypatch):
    ep.reset_agy_circuit_breaker()
    monkeypatch.setenv("AGY_JSON_LIVE", "1")
    monkeypatch.setenv("MOTION_CARD_LIVE", "1")
    monkeypatch.setattr(ep, "agy_bin", lambda: "/usr/local/bin/agy")
    monkeypatch.setattr(look_models, "_under_test", lambda: False)
    monkeypatch.setattr(motion_card, "_under_test", lambda: False)

    models_called = []

    def fake_cli(binary, prompt, model, schema=None, timeout=90):
        models_called.append(model)
        if "art director locking" in prompt:
            return {"world": "Warm cream tactile paper studio.", "characters": {"Reader": "Cream paper figure in cobalt coat"}}
        if "expert visual director" in prompt:
            return {"image_prompt": "Tactile layered paper-craft diorama of a Reader in a cobalt coat holding a glowing hourglass banknote, 9:16 vertical, text-free."}
        if "Remotion motion card" in prompt:
            return {
                "enter": "rise",
                "during": "push",
                "inFrames": 6,
                "outFrames": 4,
                "scale": [1.0, 1.08],
                "drift": -12,
                "cadenceFps": 10,
                "reveal": "sticker_slap",
                "focusX": 0.5,
                "focusY": 0.55,
            }
        return {"story": "Money is life energy.", "why": "Strong visual arc.", "cast": ["Reader"], "boards": []}

    monkeypatch.setattr(ep, "_run_agy_cli", fake_cli)

    # 1. Story planning -> claude-opus-5-5-medium
    tactile_explainer._call_story_llm("Plan the talk")
    # 2. Visual lock & prompt director -> claude-sonnet-5-5-medium
    lock = look_models.build_visual_lock("Money is life energy", [{"text": "Your money or your life"}], ["Reader"], look="paper_cut")
    prompt = look_models.direct_scene_prompt("Reader", "holds hourglass banknote", {"look": "paper_cut", "spoken": "Your money or your life"})
    # 3. Motion card -> claude-sonnet-5-5-low
    card = motion_card.write_motion(spoken="Y2K test", action="slap sticker", subject="Cassette", look="y2k_scrapbook", duration_frames=60)

    assert models_called == [
        "claude-opus-5-5-medium",
        "claude-sonnet-5-5-medium",
        "claude-sonnet-5-5-medium",
        "claude-sonnet-5-5-low",
    ]
    assert lock["characters"]["Reader"] == "Cream paper figure in cobalt coat"
    assert "hourglass banknote" in prompt
    assert not prompt.startswith("{")
    assert card["model"] == "claude-sonnet-5-5-low"
    assert card["cadenceFps"] == 10
    assert card["reveal"] == "sticker_slap"


def test_direct_scene_prompt_unwraps_double_encoded_json_string(monkeypatch):
    ep.reset_agy_circuit_breaker()
    monkeypatch.setenv("AGY_JSON_LIVE", "1")
    monkeypatch.setattr(ep, "agy_bin", lambda: "/usr/local/bin/agy")
    monkeypatch.setattr(look_models, "_under_test", lambda: False)
    monkeypatch.setattr(
        ep,
        "_run_agy_cli",
        lambda *a, **k: {"image_prompt": '{"image_prompt": "Y2K mixed-media scrapbook collage of a glowing banknote hourglass, 9:16 vertical, text-free."}'},
    )
    prompt = look_models.direct_scene_prompt("Money", "holds banknote", {"look": "y2k_scrapbook", "spoken": "Your money or your life"})
    assert prompt == "Y2K mixed-media scrapbook collage of a glowing banknote hourglass, 9:16 vertical, text-free."


def test_studio_claude_engine_falls_back_to_agy_binary(monkeypatch):
    monkeypatch.setattr(studio_agents.shutil, "which", lambda name: None)
    monkeypatch.setattr(ep, "agy_bin", lambda: "/root/.local/bin/agy")
    assert studio_agents.claude_bin() == "/root/.local/bin/agy"


def test_picture_reject_reason_enforces_4_gate_subject_and_action_qa(monkeypatch, tmp_path):
    from app.services import compare_tracks

    img = tmp_path / "portrait_slop.jpg"
    img.write_bytes(b"\xff\xd8\xff\xd9")
    seen = {}

    def fake_gemini(prompt, timeout=25, image_parts=None, max_requests=2):
        seen["prompt"] = prompt
        return {
            "letters": False,
            "grid": False,
            "wrong_look": False,
            "wrong_subject": True,
            "reason": "Generic anime headshot staring at camera; missing sneakers and entryway action.",
        }

    monkeypatch.setattr(compare_tracks, "_under_test", lambda: False)
    monkeypatch.setattr(ep, "gemini_json", fake_gemini)
    reason = compare_tracks.picture_reject_reason(
        str(img),
        "y2k_scrapbook",
        subject="Host and Guest",
        action="Guest stepping inside wearing sneakers while Host smiles",
        spoken="You don't have to take your shoes off in our home.",
    )
    assert "wrong_subject" in seen["prompt"]
    assert "Host and Guest" in seen["prompt"]
    assert "sneakers" in seen["prompt"]
    assert "Generic anime headshot" in reason

