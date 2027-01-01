"""Tests for the Video Generation Pipeline MCP server (Stdio JSON-RPC + Streamable HTTP /mcp)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from app.services.fallback_policy import FALLBACK_POLICY, still_exhausted_fallback
from app.services.mcp_server import PROTOCOL_VERSION, RESOURCES, TOOLS, handle_jsonrpc


def test_mcp_initialize_lists_tools_resources_and_prompts():
    init = handle_jsonrpc({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert init["result"]["protocolVersion"] == PROTOCOL_VERSION
    assert init["result"]["serverInfo"]["name"] == "video-generation-pipeline"
    assert handle_jsonrpc({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None

    tools_resp = handle_jsonrpc({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    tool_names = {t["name"] for t in tools_resp["result"]["tools"]}
    assert {
        "list_story_looks",
        "get_look_spec",
        "get_fallback_policy",
        "plan_overlay_layout",
        "build_scene_prompt",
        "get_motion_card",
        "validate_still_qa",
        "get_nano_banana_queue",
        "apply_scene_stills",
        "generate_nano_banana_still",
        "render_fallback_look_card",
        "stylize_stock_for_look",
        "update_look_one_pager",
        "sync_notion_look_bibles",
    } <= tool_names

    res_resp = handle_jsonrpc({"jsonrpc": "2.0", "id": 3, "method": "resources/list"})
    uris = {r["uri"] for r in res_resp["result"]["resources"]}
    assert {"pipeline://looks", "pipeline://fallbacks", "pipeline://rules/overlay", "pipeline://rules/qa", "pipeline://looks/y2k_scrapbook/one-pager", "pipeline://looks/paper_cut/one-pager"} <= uris

    prompts_resp = handle_jsonrpc({"jsonrpc": "2.0", "id": 4, "method": "prompts/list"})
    pnames = {p["name"] for p in prompts_resp["result"]["prompts"]}
    assert {"direct_story_scene", "finish_story_with_nano_banana"} <= pnames


def test_mcp_tools_return_consistent_13_looks_fallbacks_overlay_and_motion():
    looks_call = handle_jsonrpc({"jsonrpc": "2.0", "id": 10, "method": "tools/call", "params": {"name": "list_story_looks", "arguments": {}}})
    looks_data = looks_call["result"]["structuredContent"]
    assert looks_data["count"] == 13
    assert any(item["id"] == "y2k_scrapbook" and item["cadenceFps"] == 10 for item in looks_data["looks"])

    y2k_spec = handle_jsonrpc({"jsonrpc": "2.0", "id": 11, "method": "tools/call", "params": {"name": "get_look_spec", "arguments": {"look_id": "y2k_scrapbook"}}})
    spec_data = y2k_spec["result"]["structuredContent"]
    assert spec_data["motion_preset"]["frameStyle"] == "y2k_zine"
    assert spec_data["motion_preset"]["reveal"] == "sticker_slap"
    assert spec_data["default_last_resort_fallback"] == "stock_styled"
    assert still_exhausted_fallback("flat_vector") == "look_card"

    fb_call = handle_jsonrpc({"jsonrpc": "2.0", "id": 12, "method": "tools/call", "params": {"name": "get_fallback_policy", "arguments": {"stage": "all", "look_id": "y2k_scrapbook"}}})
    fb_data = fb_call["result"]["structuredContent"]
    assert set(fb_data["stages"].keys()) == set(FALLBACK_POLICY["stages"].keys())
    assert fb_data["resolved_last_resort_for_look"]["mode"] == "stock_styled"

    overlay_call = handle_jsonrpc({
        "jsonrpc": "2.0",
        "id": 13,
        "method": "tools/call",
        "params": {
            "name": "plan_overlay_layout",
            "arguments": {"look_id": "y2k_scrapbook", "scene_index": 0, "total_scenes": 5, "head_top": 0.28, "head_bottom": 0.52},
        },
    })
    ov = overlay_call["result"]["structuredContent"]
    assert ov["chosen_layout"] == "split_50_50"
    assert ov["box"]["border"] == "#FF3EA5"
    assert 0.0 <= ov["box"]["speaker_focus_y"] <= 1.0

    prompt_call = handle_jsonrpc({
        "jsonrpc": "2.0",
        "id": 14,
        "method": "tools/call",
        "params": {"name": "build_scene_prompt", "arguments": {"look_id": "y2k_scrapbook", "subject": "Welcome Mat", "action": "Host greets visitor"}},
    })
    pdata = prompt_call["result"]["structuredContent"]
    assert "Y2K mixed-media scrapbook" in pdata["still_prompt"]
    assert "10 fps" in pdata["animation_prompt"] and "y2k zine" in pdata["animation_prompt"]

    motion_call = handle_jsonrpc({
        "jsonrpc": "2.0",
        "id": 15,
        "method": "tools/call",
        "params": {"name": "get_motion_card", "arguments": {"look_id": "y2k_scrapbook", "duration_frames": 90}},
    })
    mcard = motion_call["result"]["structuredContent"]["motion_card"]
    assert mcard["cadenceFps"] == 10
    assert mcard["frameStyle"] == "y2k_zine"


def test_mcp_resources_and_prompts_read_cleanly():
    from app.services.mcp_server import _all_resources
    from app.services.overlay_styles import LOOKS

    all_res = _all_resources()
    # Every single one of the 13 Story Looks has its own 1-Pager Look Bible resource
    one_pagers = [r for r in all_res if r["uri"].endswith("/one-pager")]
    assert len(one_pagers) == len(LOOKS) == 13
    for res in all_res:
        reply = handle_jsonrpc({"jsonrpc": "2.0", "id": 20, "method": "resources/read", "params": {"uri": res["uri"]}})
        contents = reply["result"]["contents"]
        assert len(contents) == 1
        assert len(contents[0]["text"]) > 80

    spec_with_pager = handle_jsonrpc({
        "jsonrpc": "2.0",
        "id": 22,
        "method": "tools/call",
        "params": {"name": "get_look_spec", "arguments": {"look_id": "y2k_scrapbook", "include_one_pager": True}},
    })
    assert "Quick Decision Scorecard" in spec_with_pager["result"]["structuredContent"]["one_pager"]

    pget = handle_jsonrpc({
        "jsonrpc": "2.0",
        "id": 21,
        "method": "prompts/get",
        "params": {"name": "direct_story_scene", "arguments": {"look_id": "y2k_scrapbook", "spoken": "Here are a few house rules."}},
    })
    msg = pget["result"]["messages"][0]["content"]["text"]
    assert "y2k_scrapbook" in msg
    assert "4-Gate Vision QA" in msg


def test_mcp_stdio_entrypoint_and_http_endpoint():
    repo_root = Path(__file__).resolve().parents[2]
    script = repo_root / "mcp" / "video_pipeline_mcp.py"
    req = json.dumps({"jsonrpc": "2.0", "id": 99, "method": "tools/call", "params": {"name": "list_story_looks", "arguments": {}}}) + "\n"
    proc = subprocess.run(
        [sys.executable, str(script)],
        input=req,
        capture_output=True,
        text=True,
        timeout=15,
        check=True,
    )
    out = json.loads(proc.stdout.strip().splitlines()[-1])
    assert out["id"] == 99
    assert out["result"]["structuredContent"]["count"] == 13

    from app.main import app

    client = TestClient(app)
    info = client.get("/mcp")
    assert info.status_code == 200
    assert info.json()["serverInfo"]["name"] == "video-generation-pipeline"

    post = client.post("/mcp", json={"jsonrpc": "2.0", "id": 100, "method": "resources/read", "params": {"uri": "pipeline://fallbacks"}})
    assert post.status_code == 200
    assert post.headers.get("MCP-Protocol-Version") == PROTOCOL_VERSION
    body = json.loads(post.json()["result"]["contents"][0]["text"])
    assert "last_resort" in body["stages"]

    notif = client.post("/mcp", json={"jsonrpc": "2.0", "method": "notifications/initialized"})
    assert notif.status_code == 202


def test_mcp_render_fallback_look_card_and_generate_nano_banana_still(monkeypatch, tmp_path):
    from PIL import Image
    from app.services import nano_banana_pipeline as nbp

    out_card = tmp_path / "y2k_card.png"
    res = handle_jsonrpc({
        "jsonrpc": "2.0",
        "id": 120,
        "method": "tools/call",
        "params": {
            "name": "render_fallback_look_card",
            "arguments": {
                "look_id": "y2k_scrapbook",
                "output_path": str(out_card),
                "subject": "Welcome Mat",
                "words": "House Rules",
            },
        },
    })
    data = res["result"]["structuredContent"]
    assert data["model"] == "fallback_card"
    assert out_card.is_file()
    assert Image.open(out_card).size == (1080, 1920)

    out_nb = tmp_path / "nb_still.png"
    monkeypatch.setattr(
        nbp,
        "nano_banana_still",
        lambda prompt, output_path, references=None, look="": ({"path": str(output_path), "model": "gemini-nano-banana-3"}, ""),
    )
    nb_res = handle_jsonrpc({
        "jsonrpc": "2.0",
        "id": 121,
        "method": "tools/call",
        "params": {
            "name": "generate_nano_banana_still",
            "arguments": {"prompt": "Y2K scrapbook welcome mat", "output_path": str(out_nb), "look_id": "y2k_scrapbook"},
        },
    })
    nb_data = nb_res["result"]["structuredContent"]
    assert nb_data["success"] is True
    assert nb_data["model"] == "gemini-nano-banana-3"

    raw_photo = tmp_path / "pexels_sneakers.jpg"
    Image.new("RGB", (600, 900), (60, 120, 180)).save(raw_photo)
    out_styled = tmp_path / "y2k_styled.png"
    st_res = handle_jsonrpc({
        "jsonrpc": "2.0",
        "id": 122,
        "method": "tools/call",
        "params": {
            "name": "stylize_stock_for_look",
            "arguments": {"photo_path": str(raw_photo), "output_path": str(out_styled), "look_id": "y2k_scrapbook"},
        },
    })
    st_data = st_res["result"]["structuredContent"]
    assert st_data["mode"] == "stock_styled"
    assert out_styled.is_file()
    assert Image.open(out_styled).size == (1080, 1920)

    from app.services.compare_tracks import scene_queries, scene_review_brief
    qs = scene_queries({"subject": "Takeout Box and Nice Plates", "action": "Takeout Box pours noodles onto a gold-rimmed plate " * 4}, "the nice plates, even if it's just for takeout.")
    assert qs and all(len(q) <= 85 for q in qs)
    brief = scene_review_brief({"look": "y2k_scrapbook", "subject": "Nice Plates"}, "the nice plates", photo_only=True)
    assert "Approve only when the picture is in the selected look" not in brief
    assert "real photograph" in brief

