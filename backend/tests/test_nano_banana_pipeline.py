"""Tests for the Nano Banana fallback, queue export, and Remotion finish pipeline."""
from pathlib import Path
from types import SimpleNamespace
from PIL import Image


def _state(pid: str):
    return SimpleNamespace(
        id=pid,
        captions=[
            SimpleNamespace(start=0.0, end=3.0, text="Welcome to my house.", translated_text=""),
            SimpleNamespace(start=3.0, end=6.0, text="Leave your shoes on the mat.", translated_text=""),
        ],
        graphics=[],
        settings=SimpleNamespace(overlay_choice_made=True, overlay_styles=["paper_purple", "sfx"], domain_profile="general"),
        ai_ingestion={},
    )


def test_queue_export_and_apply_nano_banana_results(monkeypatch, tmp_path):
    monkeypatch.setattr("app.core.config.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    from app.services.nano_banana_pipeline import (
        apply_nano_banana_results,
        export_nano_banana_queue,
        pending_nano_banana_scenes,
        queue_path,
    )

    state = _state("nb-queue")
    done_img = tmp_path / "nb-queue" / "assets" / "compare_0.png"
    done_mp4 = tmp_path / "nb-queue" / "assets" / "compare_0.mp4"
    done_img.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (32, 32), (240, 230, 210)).save(done_img)
    done_mp4.write_bytes(b"mp4-done-bytes-padding-32xxxxxx")

    state.ai_ingestion = {
        "compare": {
            "look": "paper_cut",
            "visual_lock": {"look": "paper_cut", "style_dna": "Tactile layered paper-craft diorama."},
            "beats": [
                {
                    "index": 0,
                    "start": 0.0,
                    "end": 3.0,
                    "text": "Welcome to my house.",
                    "online": {
                        "show": True,
                        "subject": "Host",
                        "action": "Greets at door",
                        "media_path": str(done_img),
                        "media_url": "/api/media/nb-queue/asset/compare_0.png",
                        "move_path": str(done_mp4),
                        "move_url": "/api/media/nb-queue/asset/compare_0.mp4",
                    },
                },
                {
                    "index": 1,
                    "start": 3.0,
                    "end": 6.0,
                    "text": "Leave your shoes on the mat.",
                    "online": {
                        "show": True,
                        "subject": "Welcome Mat",
                        "action": "Shows neat shoes",
                        "media_path": "",
                        "move_path": "",
                        "note": "The backup picture service took too long.",
                    },
                },
            ],
        }
    }

    pending = pending_nano_banana_scenes(state)
    assert len(pending) == 1
    assert pending[0]["index"] == 1
    assert pending[0]["needs_still"] is True
    assert pending[0]["needs_move"] is True
    assert pending[0]["reference_image"] == str(done_img)

    qfile = export_nano_banana_queue(state)
    assert qfile == queue_path("nb-queue")
    assert qfile.is_file()

    # Apply generated Nano Banana still + mocked Remotion render
    nb_still = tmp_path / "generated_nb_1.jpg"
    Image.new("RGB", (64, 112), (220, 180, 140)).save(nb_still)

    def fake_remotion(_state, _beat, _online, output):
        Path(output).parent.mkdir(parents=True, exist_ok=True)
        Path(output).write_bytes(b"remotion-mp4-bytes-padding-32xx")
        return {"path": str(output), "model": "remotion"}

    monkeypatch.setattr("app.services.remotion_render.render_line_move", fake_remotion)
    result = apply_nano_banana_results(state, {1: str(nb_still)}, render_moves=True)
    assert result["attached"] == [1]
    assert result["animated"] == [1]
    assert result["remaining"] == 0
    assert result["placed"] == 2
    assert not qfile.exists()
    online1 = state.ai_ingestion["compare"]["beats"][1]["online"]
    assert online1["still_model"] == "nano-banana-ultra"
    assert online1["move_model"] == "remotion"
    assert online1["move_url"].endswith("compare_1.mp4")


def test_make_picture_uses_nano_banana_rescue_when_flux_is_rejected(monkeypatch, tmp_path):
    monkeypatch.setattr("app.core.config.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.look_training.settings.projects_dir", tmp_path)
    monkeypatch.setattr("app.services.compare_tracks.find_online_scene", lambda *a, **k: {})

    def bad_flux(subject, action, dest, context=None, include_move=True, seed=0):
        dest.mkdir(parents=True, exist_ok=True)
        out = dest / "still.jpg"
        Image.new("RGB", (32, 32), (20, 20, 20)).save(out)
        return {"still": str(out), "model": "flux", "move": "", "move_model": "", "prompt": "paper cut scene"}

    def good_nb(prompt, output_path, references=None, look=""):
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (32, 32), (245, 240, 230)).save(output_path)
        return {"path": str(output_path), "model": "nano-banana-pro-preview"}, ""

    def fake_reject(path, look=""):
        return "wrong style" if "still_nb" not in str(path) else ""

    monkeypatch.setattr("app.services.look_models.generate_paper_cut", bad_flux)
    monkeypatch.setattr("app.services.nano_banana_pipeline.nano_banana_still", good_nb)
    monkeypatch.setattr("app.services.compare_tracks.picture_reject_reason", fake_reject)

    from app.services.compare_tracks import make_picture, store_readings

    state = _state("nb-rescue")
    store_readings(state, "Host welcomes guest.", "Warm.", {0: {"show": True, "characters": "Host", "action": "Wave"}}, save_version=True)
    doc = make_picture(state, 0)
    online = doc["beats"][0]["online"]
    assert online["still_model"] == "nano-banana-pro-preview"
    assert online["media_url"].endswith("compare_0.png")
    assert online["rejected_media_url"] == ""


def test_still_order_tries_headless_ultra_nano_banana_before_free_flux_with_503_breaker(monkeypatch, tmp_path):
    import json
    import subprocess
    from types import SimpleNamespace
    from app.services import editorial_planner as ep
    from app.services import look_models

    monkeypatch.setenv("LOOK_MODELS_LIVE", "1")
    monkeypatch.setenv("AGY_NANO_BANANA_LIVE", "1")
    monkeypatch.setattr(ep, "agy_bin", lambda: "/usr/local/bin/agy")

    order = []
    monkeypatch.setattr(look_models, "_gemini_still", lambda *a, **k: (order.append("gemini") or None, "gemini 429"))
    monkeypatch.setattr(look_models, "_cloudflare_still", lambda *a, **k: (order.append("cloudflare") or None, "cf 429"))

    def fake_flux(prompt, output_path, seed=0):
        order.append("flux")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(b"\xff\xd8" + b"x" * 1200)
        return {"path": str(output_path), "model": look_models.FLUX_MODEL}, ""

    monkeypatch.setattr(look_models, "_flux_still", fake_flux)

    agy_calls = []

    def fake_run(*args, **kwargs):
        agy_calls.append(1)
        order.append("agy_nano_banana")
        payload = {"status": "SUCCESS", "response": "HTTP 503 No capacity available for model gemini-nano-banana-3"}
        return SimpleNamespace(returncode=0, stdout=json.dumps(payload), stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)

    look_models.begin_picture_run()
    try:
        # Beat 1 tries gemini -> cloudflare -> agy_nano_banana (trips 503 breaker) -> flux
        look_models._still("Y2K mat", tmp_path / "b1", [], seed=1, look="y2k_scrapbook")
        assert order == ["gemini", "cloudflare", "agy_nano_banana", "flux"]
        assert len(agy_calls) == 1

        # Beat 2 skips agy_nano_banana immediately because 503 circuit breaker tripped!
        order.clear()
        look_models._still("Y2K shoes", tmp_path / "b2", [], seed=2, look="y2k_scrapbook")
        assert order == ["gemini", "cloudflare", "flux"]
        assert len(agy_calls) == 1
    finally:
        look_models.end_picture_run()


def test_last_resort_fallback_card_renders_and_stays_queued_for_upgrade(monkeypatch, tmp_path):
    from types import SimpleNamespace
    from app.services import compare_tracks, nano_banana_pipeline as nbp

    monkeypatch.setattr("app.core.config.settings.projects_dir", tmp_path)
    monkeypatch.setenv("LAST_RESORT_LIVE", "1")
    monkeypatch.setenv("STILL_EXHAUSTED_FALLBACK", "look_card")
    monkeypatch.setattr("app.services.look_models.generate_paper_cut", lambda *a, **k: {"still": "", "error": "All providers 429"})
    monkeypatch.setattr(compare_tracks, "find_online_scene", lambda *a, **k: {})

    state = SimpleNamespace(
        id="fallback-proj",
        captions=[SimpleNamespace(start=0.0, end=3.0, text="Here are a few house rules.", translated_text="")],
        graphics=[],
        ai_ingestion={
            "compare": {
                "look": "y2k_scrapbook",
                "story_online": "House rules.",
                "beats": [{
                    "index": 0,
                    "start": 0.0,
                    "end": 3.0,
                    "text": "Here are a few house rules.",
                    "online": {"show": True, "subject": "House Rules", "action": "Host introduces rules", "words": "House Rules", "look": "y2k_scrapbook"},
                }],
            }
        },
        settings=SimpleNamespace(overlay_styles=["y2k_scrapbook_scene", "sfx"], overlay_choice_made=True, picture_plan="story"),
    )
    doc = compare_tracks.make_picture(state, 0)
    online = doc["beats"][0]["online"]
    assert online["still_model"] == "fallback_card"
    assert online["media_path"] and (tmp_path / "fallback-proj" / "assets").exists()
    # Fallback card scenes stay upgradable in pending_nano_banana_scenes()
    pending = nbp.pending_nano_banana_scenes(state)
    assert len(pending) == 1 and pending[0]["index"] == 0
