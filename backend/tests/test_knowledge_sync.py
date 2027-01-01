"""Tests for Two-Way Notion Look Bible Card Sync, Live Runtime Overrides, Knowledge API, and MCP tools."""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.services import fallback_policy, knowledge_sync, look_models, motion_card
from app.services.mcp_server import handle_jsonrpc

REAL_REFS_DIR = Path(__file__).resolve().parents[2] / ".agents" / "skills" / "story-looks" / "references"


def _setup_isolated_knowledge(monkeypatch, tmp_path: Path) -> tuple[Path, Path]:
    refs_dir = tmp_path / "references"
    refs_dir.mkdir()
    for src in REAL_REFS_DIR.glob("*.md"):
        shutil.copy2(src, refs_dir / src.name)
    skills_dir = tmp_path / "skills"
    real_skills = REAL_REFS_DIR.parents[1]
    for meta in knowledge_sync.CORE_SKILLS:
        sid = meta["id"]
        src_skill = real_skills / sid / "SKILL.md"
        if src_skill.is_file():
            dest_skill = skills_dir / sid / "SKILL.md"
            dest_skill.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_skill, dest_skill)
    priv_dir = tmp_path / "private"
    priv_dir.mkdir()
    ov_file = priv_dir / "look_overrides.json"
    sk_ov_file = priv_dir / "skill_overrides.json"
    monkeypatch.setenv("LOOK_REFERENCES_DIR", str(refs_dir))
    monkeypatch.setenv("SKILLS_ROOT_DIR", str(skills_dir))
    monkeypatch.setenv("KNOWLEDGE_SYNC_DIR", str(priv_dir))
    monkeypatch.setenv("LOOK_OVERRIDES_FILE", str(ov_file))
    monkeypatch.setenv("SKILL_OVERRIDES_FILE", str(sk_ov_file))
    knowledge_sync._AUTO_PULL_TIMESTAMPS.clear()
    return refs_dir, priv_dir


def test_markdown_notion_blocks_roundtrip_and_field_parsing():
    raw_md = (REAL_REFS_DIR / "y2k_scrapbook.md").read_text(encoding="utf-8")
    blocks = knowledge_sync.markdown_to_notion_blocks(raw_md)
    assert len(blocks) >= 10
    assert blocks[0]["type"] == "heading_1"

    rebuilt = knowledge_sync.notion_blocks_to_markdown(blocks)
    parsed_orig = knowledge_sync.parse_look_bible_fields(raw_md)
    parsed_rebuilt = knowledge_sync.parse_look_bible_fields(rebuilt)

    assert parsed_orig["cadenceFps"] == 10
    assert parsed_orig["reveal"] == "sticker_slap"
    assert parsed_orig["frameStyle"] == "y2k_zine"
    assert parsed_orig["last_resort_fallback"] == "stock_styled"
    assert parsed_rebuilt["cadenceFps"] == parsed_orig["cadenceFps"]
    assert parsed_rebuilt["reveal"] == parsed_orig["reveal"]
    assert parsed_rebuilt["style_dna"] == parsed_orig["style_dna"]


def test_validation_rejects_negative_style_dna_and_bad_fps():
    bad_md = (
        "# Y2K Scrapbook — 1-Pager\n\n"
        "- **100%-Positive Style DNA:** `Y2K collage, no photoreal faces, no 3D render, crisp borders.`\n"
        "- Preset: `cadenceFps: 17`, `reveal: \"sticker_slap\"`, `frameStyle: \"y2k_zine\"`, `bg: \"#F3EFE6\"`\n"
        + ("Extra padding content for length check. " * 4)
    )
    errors = knowledge_sync.validate_look_bible_markdown("y2k_scrapbook", bad_md)
    assert any("100%-positive" in e for e in errors)
    assert any("cadenceFps" in e for e in errors)

    short_errors = knowledge_sync.validate_look_bible_markdown("y2k_scrapbook", "Too short")
    assert len(short_errors) >= 2


def test_update_look_bible_local_activates_live_runtime_overrides(monkeypatch, tmp_path):
    refs_dir, priv_dir = _setup_isolated_knowledge(monkeypatch, tmp_path)
    original = (refs_dir / "y2k_scrapbook.md").read_text(encoding="utf-8")

    edited = (
        original
        .replace("`cadenceFps: 10`", "`cadenceFps: 12`")
        .replace('`reveal: "sticker_slap"`', '`reveal: "pop"`')
        .replace("STILL_EXHAUSTED_FALLBACK=stock_styled", "STILL_EXHAUSTED_FALLBACK=look_card")
    )
    edited = knowledge_sync._apply_property_overrides_to_markdown(
        edited,
        {
            "style_dna": "Custom 2000s neon magazine sticker collage on bright grid paper with electric cyan tape, 9:16 vertical.",
            "reject": "Reject plain stock photos, corporate vectors, and readable text captions.",
        },
    )

    saved = knowledge_sync.update_look_bible_local("y2k_scrapbook", edited, source="test")
    assert saved["backup_path"] and Path(saved["backup_path"]).is_file()
    assert (priv_dir / "look_overrides.json").is_file()

    # Live runtime services immediately pick up the edited Look Bible values
    assert "Custom 2000s neon magazine sticker collage" in look_models.style_dna("y2k_scrapbook")
    assert "Reject plain stock photos" in look_models.look_details("y2k_scrapbook")["reject"]
    preset = motion_card.look_motion_preset("y2k_scrapbook")
    assert preset["cadenceFps"] == 12
    assert preset["reveal"] == "pop"
    assert fallback_policy.still_exhausted_fallback("y2k_scrapbook") == "look_card"
    spec = fallback_policy.single_look_spec("y2k_scrapbook")
    assert spec["motion_preset"]["cadenceFps"] == 12
    assert spec["default_last_resort_fallback"] == "look_card"


def test_notion_auto_create_database_and_two_way_sync(monkeypatch, tmp_path):
    refs_dir, _ = _setup_isolated_knowledge(monkeypatch, tmp_path)

    # Configure fake Notion credentials (Parent Page ID only -> should auto-create database)
    monkeypatch.setattr(
        knowledge_sync,
        "notion_credentials",
        lambda: {
            "api_key": "ntn_fake_secret_token_for_unit_test",
            "database_id": knowledge_sync.read_sync_state().get("database_id") or "",
            "skills_database_id": knowledge_sync.read_sync_state().get("skills_database_id") or "",
            "parent_page_id": "11111111-2222-3333-4444-555555555555",
        },
    )

    fake_db: dict[str, Any] = {"id": "", "pages": {}, "blocks": {}}

    def fake_notion_request(method: str, path: str, api_key: str, payload: dict | None = None, timeout: int = 30) -> dict:
        assert api_key == "ntn_fake_secret_token_for_unit_test"
        if method == "POST" and path == "/databases":
            fake_db["id"] = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
            return {"id": fake_db["id"], "object": "database"}
        if method == "PATCH" and path.startswith("/databases/"):
            return {"id": fake_db["id"], "object": "database"}
        if method == "POST" and path.endswith("/query"):
            return {"results": list(fake_db["pages"].values())}
        if method == "GET" and path.startswith("/pages/"):
            pid = path.split("/pages/")[1]
            return fake_db["pages"][pid]
        if method == "POST" and path == "/pages":
            lid = knowledge_sync._extract_notion_properties(payload["properties"])["look_id"]
            pid = f"page-{lid}"
            page = {
                "id": pid,
                "url": f"https://www.notion.so/{pid}",
                "last_edited_time": "2026-12-31T10:00:00.000Z",
                "properties": payload["properties"],
            }
            fake_db["pages"][pid] = page
            fake_db["blocks"][pid] = [dict(b, id=f"blk-{idx}") for idx, b in enumerate(payload.get("children") or [])]
            return page
        if method == "PATCH" and path.startswith("/pages/"):
            pid = path.split("/pages/")[1]
            fake_db["pages"][pid]["properties"] = payload["properties"]
            fake_db["pages"][pid]["last_edited_time"] = "2026-12-31T10:05:00.000Z"
            return fake_db["pages"][pid]
        if method == "GET" and path.startswith("/blocks/") and "/children" in path:
            pid = path.split("/blocks/")[1].split("/")[0]
            return {"results": fake_db["blocks"].get(pid, [])}
        if method == "DELETE" and path.startswith("/blocks/"):
            return {"archived": True}
        if method == "PATCH" and path.startswith("/blocks/") and "/children" in path:
            pid = path.split("/blocks/")[1].split("/")[0]
            fake_db["blocks"][pid] = [dict(b, id=f"blk-{idx}") for idx, b in enumerate(payload.get("children") or [])]
            return {"results": fake_db["blocks"][pid]}
        raise AssertionError(f"Unexpected Notion request: {method} {path}")

    monkeypatch.setattr(knowledge_sync, "_notion_request", fake_notion_request)

    # 1. Push 2 looks -> auto-creates database & creates 2 Notion cards
    push_res = knowledge_sync.sync_looks_with_notion(direction="push", look_ids=["y2k_scrapbook", "paper_cut"])
    assert push_res["database_id"] == "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
    assert len(push_res["pushed"]) == 2
    assert len(fake_db["pages"]) == 2

    # 2. Simulate user editing the Y2K Scrapbook card directly inside Notion (changing FPS to 8, Fallback to speaker_punch, and Style DNA)
    y2k_page = fake_db["pages"]["page-y2k_scrapbook"]
    y2k_page["last_edited_time"] = "2026-12-31T12:00:00.000Z"
    y2k_page["properties"]["Cadence FPS"] = {"number": 8}
    y2k_page["properties"]["Fallback Mode"] = {"select": {"name": "speaker_punch"}}
    y2k_page["properties"]["Style DNA"] = {
        "rich_text": [{"type": "text", "plain_text": "Notion-edited Y2K holographic zine collage on torn graph paper, 9:16 vertical."}]
    }

    # 3. Bi-directional sync pulls the Notion edit back to local file & activates live runtime overrides
    sync_res = knowledge_sync.sync_looks_with_notion(direction="both", look_ids=["y2k_scrapbook", "paper_cut"])
    assert [p["look_id"] for p in sync_res["pulled"]] == ["y2k_scrapbook"]
    assert "paper_cut" in sync_res["skipped"]
    assert sync_res["errors"] == []

    # Verify both disk markdown and live pipeline runtime reflect Notion's edit!
    updated_md = (refs_dir / "y2k_scrapbook.md").read_text(encoding="utf-8")
    assert "Notion-edited Y2K holographic zine collage" in updated_md
    assert "`cadenceFps: 8`" in updated_md
    assert motion_card.look_motion_preset("y2k_scrapbook")["cadenceFps"] == 8
    assert fallback_policy.still_exhausted_fallback("y2k_scrapbook") == "speaker_punch"
    assert "Notion-edited Y2K holographic zine collage" in look_models.style_dna("y2k_scrapbook")


def test_knowledge_rest_api_and_mcp_tools(monkeypatch, tmp_path):
    refs_dir, _ = _setup_isolated_knowledge(monkeypatch, tmp_path)
    monkeypatch.setattr(knowledge_sync, "notion_configured", lambda: False)

    from app.main import app

    client = TestClient(app)

    res_list = client.get("/api/knowledge/looks")
    assert res_list.status_code == 200
    assert res_list.json()["count"] == 13

    res_one = client.get("/api/knowledge/looks/paper_cut")
    assert res_one.status_code == 200
    paper_md = res_one.json()["markdown"]
    assert "# Look Bible: Paper Cut" in paper_md

    # Update via REST API
    edited_paper = paper_md.replace("`cadenceFps: 12`", "`cadenceFps: 24`")
    res_put = client.put("/api/knowledge/looks/paper_cut", json={"markdown": edited_paper, "push_to_notion": False})
    assert res_put.status_code == 200
    assert motion_card.look_motion_preset("paper_cut")["cadenceFps"] == 24

    # Webhook skips cleanly when Notion is not configured
    res_hook = client.post("/api/knowledge/notion/webhook", json={})
    assert res_hook.status_code == 200
    assert res_hook.json()["skipped"] == "notion not configured"

    # MCP tool: update_look_one_pager
    mcp_edited = edited_paper.replace("`cadenceFps: 24`", "`cadenceFps: 12`")
    mcp_upd = handle_jsonrpc({
        "jsonrpc": "2.0",
        "id": 501,
        "method": "tools/call",
        "params": {
            "name": "update_look_one_pager",
            "arguments": {"look_id": "paper_cut", "markdown": mcp_edited, "push_to_notion": False},
        },
    })
    assert mcp_upd["result"]["isError"] is False
    assert motion_card.look_motion_preset("paper_cut")["cadenceFps"] == 12

    # MCP tool: sync_notion_look_bibles
    monkeypatch.setattr(
        knowledge_sync,
        "sync_looks_with_notion",
        lambda direction="both", look_ids=None, force=False, include_skills=False: {
            "direction": direction,
            "database_id": "db-123",
            "pushed": [{"look_id": "paper_cut", "page_id": "p-1"}],
            "pulled": [],
            "skipped": [],
            "errors": [],
        },
    )
    mcp_sync = handle_jsonrpc({
        "jsonrpc": "2.0",
        "id": 502,
        "method": "tools/call",
        "params": {
            "name": "sync_notion_look_bibles",
            "arguments": {"direction": "push", "look_ids": ["paper_cut"]},
        },
    })
    assert mcp_sync["result"]["isError"] is False
    assert mcp_sync["result"]["structuredContent"]["database_id"] == "db-123"


def test_director_notes_auto_pull_and_core_skills_sync(monkeypatch, tmp_path):
    refs_dir, _ = _setup_isolated_knowledge(monkeypatch, tmp_path)
    monkeypatch.setenv("KNOWLEDGE_AUTO_PULL_IN_TEST", "1")

    monkeypatch.setattr(
        knowledge_sync,
        "notion_credentials",
        lambda: {
            "api_key": "ntn_fake_auto_pull_test_token",
            "database_id": knowledge_sync.read_sync_state().get("database_id") or "",
            "skills_database_id": knowledge_sync.read_sync_state().get("skills_database_id") or "",
            "parent_page_id": "11111111-2222-3333-4444-555555555555",
        },
    )

    store: dict[str, Any] = {"dbs": {}, "pages": {}, "blocks": {}, "counter": 0}

    def fake_notion(method: str, path: str, api_key: str, payload: dict | None = None, timeout: int = 30) -> dict:
        if method == "POST" and path == "/databases":
            store["counter"] += 1
            title = payload["title"][0]["text"]["content"]
            db_id = f"db-00000000-0000-0000-0000-{store['counter']:012d}"
            store["dbs"][db_id] = {"id": db_id, "title": title, "pages": []}
            return {"id": db_id}
        if method == "PATCH" and path.startswith("/databases/"):
            return {"id": path.split("/databases/")[1]}
        if method == "POST" and path.endswith("/query"):
            db_id = path.split("/databases/")[1].split("/query")[0]
            return {"results": [store["pages"][pid] for pid in store["dbs"].get(db_id, {}).get("pages", [])]}
        if method == "POST" and path == "/pages":
            db_id = payload["parent"]["database_id"]
            props = payload["properties"]
            slug = (
                knowledge_sync._extract_notion_properties(props).get("look_id")
                or knowledge_sync._extract_skill_properties(props).get("skill_id")
            )
            pid = f"pg-{db_id[-4:]}-{slug}"
            page = {
                "id": pid,
                "url": f"https://app.notion.com/p/{pid}",
                "last_edited_time": "2027-01-01T10:00:00.000Z",
                "properties": props,
            }
            store["pages"][pid] = page
            store["dbs"][db_id]["pages"].append(pid)
            store["blocks"][pid] = [dict(b, id=f"b-{i}") for i, b in enumerate(payload.get("children") or [])]
            return page
        if method == "GET" and path.startswith("/pages/"):
            return store["pages"][path.split("/pages/")[1]]
        if method == "GET" and path.startswith("/blocks/") and "/children" in path:
            pid = path.split("/blocks/")[1].split("/")[0]
            return {"results": store["blocks"].get(pid, []), "has_more": False}
        if method == "PATCH" and path.startswith("/blocks/") and "/children" in path:
            pid = path.split("/blocks/")[1].split("/")[0]
            store["blocks"].setdefault(pid, []).extend(payload.get("children") or [])
            return {"results": store["blocks"][pid]}
        if method == "DELETE" and path.startswith("/blocks/"):
            return {"archived": True}
        if method == "PATCH" and path.startswith("/pages/"):
            pid = path.split("/pages/")[1]
            store["pages"][pid]["properties"] = payload["properties"]
            return store["pages"][pid]
        raise AssertionError(f"Unexpected call: {method} {path}")

    monkeypatch.setattr(knowledge_sync, "_notion_request", fake_notion)

    # 1. Push look card + all 4 core skills
    sync_out = knowledge_sync.sync_looks_with_notion(direction="push", look_ids=["y2k_scrapbook"], include_skills=True)
    assert len(sync_out["pushed"]) == 1
    assert len(sync_out["skills_sync"]["pushed"]) == 4

    # 2. Edit BOTH the Y2K Look Card's Director Notes AND the shot-direction skill's Live Runtime Notes in Notion
    y2k_pid = next(pid for pid in store["pages"] if pid.endswith("-y2k_scrapbook"))
    store["pages"][y2k_pid]["last_edited_time"] = "2027-01-01T11:30:00.000Z"
    store["pages"][y2k_pid]["properties"]["Director Notes"] = {
        "rich_text": [{"type": "text", "plain_text": "Always use bright cyan masking tape and glossy magazine cutouts."}]
    }
    shot_pid = next(pid for pid in store["pages"] if pid.endswith("-shot-direction"))
    store["pages"][shot_pid]["last_edited_time"] = "2027-01-01T11:31:00.000Z"
    store["pages"][shot_pid]["properties"]["Live Runtime Notes"] = {
        "rich_text": [{"type": "text", "plain_text": "Keep hands and props crisp in the top half."}]
    }

    # 3. Simulate starting the next video run -> zero-click auto-pull triggers!
    pull_info = knowledge_sync.maybe_auto_pull_look("y2k_scrapbook", max_age_seconds=15.0)
    assert pull_info["checked"] is True
    assert pull_info["updated_looks"] == ["y2k_scrapbook"]
    assert "shot-direction" in pull_info["updated_skills"]

    # Second call inside TTL window skips hitting Notion again
    cached_info = knowledge_sync.maybe_auto_pull_look("y2k_scrapbook", max_age_seconds=15.0)
    assert cached_info["checked"] is False

    # 4. Verify Director Notes + Skill Runtime Notes propagate directly into prompts, brief, motion card, and spec!
    combined = knowledge_sync.load_director_notes("y2k_scrapbook")
    assert "bright cyan masking tape" in combined
    assert "Keep hands and props crisp" in combined
    assert "bright cyan masking tape" in look_models.look_brief("y2k_scrapbook")
    assert "bright cyan masking tape" in motion_card._prompt("Hello", "wave", "Host", "y2k_scrapbook", 60)
    assert "bright cyan masking tape" in fallback_policy.single_look_spec("y2k_scrapbook")["director_notes"]

    # 5. Verify YAML frontmatter was preserved on pulled SKILL.md
    shot_md = (Path(tmp_path / "skills" / "shot-direction" / "SKILL.md")).read_text(encoding="utf-8")
    assert shot_md.startswith("---\n")

