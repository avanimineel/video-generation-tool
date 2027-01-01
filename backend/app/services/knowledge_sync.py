"""Two-Way Notion Knowledge Sync & Live Runtime Look Override Engine.

Keeps `.agents/skills/story-looks/references/<look_id>.md` (the 13 1-Pager Look Bibles)
in two-way sync with a Notion Database of visual Look Cards, AND propagates edits
from either side directly into live runtime overrides (`look_models.py`, `motion_card.py`,
`fallback_policy.py`, and the MCP `video-generation-pipeline` server).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

NOTION_API_BASE = "https://api.notion.com/v1"
NOTION_VERSION = "2022-06-28"

REPO_ROOT = Path(__file__).resolve().parents[3]
BACKEND_DIR = REPO_ROOT / "backend"
REFERENCES_DIR = REPO_ROOT / ".agents" / "skills" / "story-looks" / "references"

_NEGATIVE_DNA_PATTERNS = (
    r"\bno\s+photoreal",
    r"\bno\s+3d\b",
    r"\bno\s+text\b",
    r"\bno\s+letters\b",
    r"\bno\s+watermark",
    r"\bno\s+cartoon\b",
)


def _private_dir() -> Path:
    custom = os.getenv("KNOWLEDGE_SYNC_DIR", "").strip()
    if custom:
        path = Path(custom)
    else:
        path = BACKEND_DIR / ".private"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _references_dir() -> Path:
    custom = os.getenv("LOOK_REFERENCES_DIR", "").strip()
    if custom:
        path = Path(custom)
        path.mkdir(parents=True, exist_ok=True)
        return path
    REFERENCES_DIR.mkdir(parents=True, exist_ok=True)
    return REFERENCES_DIR


def _overrides_file() -> Path:
    custom = os.getenv("LOOK_OVERRIDES_FILE", "").strip()
    if custom:
        return Path(custom)
    return _private_dir() / "look_overrides.json"


def _sync_state_file() -> Path:
    return _private_dir() / "notion_sync_state.json"


def _backup_dir() -> Path:
    path = _private_dir() / "knowledge_backups"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _normalize_notion_id(raw: str) -> str:
    cleaned = re.sub(r"[^a-fA-F0-9]", "", str(raw or "").strip())
    if len(cleaned) == 32:
        return f"{cleaned[0:8]}-{cleaned[8:12]}-{cleaned[12:16]}-{cleaned[16:20]}-{cleaned[20:32]}"
    return str(raw or "").strip()


def notion_credentials() -> dict[str, str]:
    """Read Notion credentials from the private studio credential store / env."""
    from app.core.config import get_provider_key

    state = read_sync_state()
    api_key = get_provider_key("NOTION_API_KEY")
    db_id = _normalize_notion_id(get_provider_key("NOTION_LOOKS_DATABASE_ID") or state.get("database_id") or "")
    parent_id = _normalize_notion_id(get_provider_key("NOTION_PARENT_PAGE_ID"))
    return {
        "api_key": api_key,
        "database_id": db_id,
        "parent_page_id": parent_id,
    }


def notion_configured() -> bool:
    creds = notion_credentials()
    return bool(creds["api_key"] and (creds["database_id"] or creds["parent_page_id"]))


def read_sync_state() -> dict[str, Any]:
    path = _sync_state_file()
    if not path.is_file():
        return {"database_id": "", "looks": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data.setdefault("database_id", "")
            data.setdefault("looks", {})
            return data
    except Exception:
        pass
    return {"database_id": "", "looks": {}}


def write_sync_state(state: dict[str, Any]) -> None:
    path = _sync_state_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------------------
# Live Runtime Overrides (Markdown -> look_models / motion_card / fallback_policy)
# ---------------------------------------------------------------------------

def parse_look_bible_fields(markdown: str) -> dict[str, Any]:
    """Extract live operational fields from a 1-Pager Look Bible Markdown file."""
    text = str(markdown or "")
    fields: dict[str, Any] = {}

    dna_match = re.search(r"\*\*(?:100%-Positive\s+)?Style DNA:\*\*\s*`([^`]+)`", text)
    if dna_match:
        fields["style_dna"] = " ".join(dna_match.group(1).split())

    palette_match = re.search(r"\*\*Locked Palette[^*]*:\*\*\s*(.+)", text)
    if palette_match:
        fields["palette"] = " ".join(palette_match.group(1).split())

    reject_match = re.search(r"\*\*Reject[^*]*:\*\*\s*(.+)", text)
    if reject_match:
        fields["reject"] = " ".join(reject_match.group(1).split())

    fps_match = re.search(r"`cadenceFps:\s*(\d+)`", text)
    if fps_match:
        fields["cadenceFps"] = int(fps_match.group(1))

    reveal_match = re.search(r'`reveal:\s*"([a-z_]+)"`', text)
    if reveal_match:
        fields["reveal"] = reveal_match.group(1)

    frame_match = re.search(r'`frameStyle:\s*"([a-z0-9_]+)"`', text)
    if frame_match:
        fields["frameStyle"] = frame_match.group(1)

    bg_match = re.search(r'`bg:\s*"(#[0-9A-Fa-f]{6})"`', text)
    if bg_match:
        fields["bg"] = bg_match.group(1)

    fb_match = re.search(r"STILL_EXHAUSTED_FALLBACK=(look_card|stock_styled|speaker_punch)", text)
    if fb_match:
        fields["last_resort_fallback"] = fb_match.group(1)

    return fields


def validate_look_bible_markdown(look_id: str, markdown: str) -> list[str]:
    """Validate Look Bible edits before saving locally or applying live overrides."""
    errors: list[str] = []
    text = str(markdown or "").strip()
    if len(text) < 120:
        errors.append("Look Bible content is too short (minimum 120 characters).")
    if not text.startswith("# "):
        errors.append("Look Bible must begin with a top-level '# ' Markdown heading.")
    parsed = parse_look_bible_fields(text)
    dna = str(parsed.get("style_dna") or "")
    if dna:
        low_dna = dna.lower()
        for pat in _NEGATIVE_DNA_PATTERNS:
            if re.search(pat, low_dna):
                errors.append(f"Style DNA must be 100%-positive (remove negative phrase matching '{pat}').")
                break
    fps = parsed.get("cadenceFps")
    if fps is not None and fps not in {8, 10, 12, 24, 30}:
        errors.append(f"cadenceFps must be one of 8, 10, 12, 24, 30 (got {fps}).")
    reveal = parsed.get("reveal")
    if reveal is not None and reveal not in {"none", "wipe", "fade", "pop", "panel", "sticker_slap"}:
        errors.append(f"Unknown reveal '{reveal}'.")
    fb = parsed.get("last_resort_fallback")
    if fb is not None and fb not in {"look_card", "stock_styled", "speaker_punch"}:
        errors.append(f"Unknown last_resort_fallback '{fb}'.")
    return errors


def _read_all_overrides() -> dict[str, dict[str, Any]]:
    if os.getenv("PYTEST_CURRENT_TEST") and not os.getenv("LOOK_OVERRIDES_FILE"):
        return {}
    path = _overrides_file()
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def load_look_overrides(look_id: str) -> dict[str, Any]:
    """Fast lookup of live runtime overrides applied from Notion or local Look Bible edits."""
    key = str(look_id or "").strip().lower()
    if not key:
        return {}
    all_ov = _read_all_overrides()
    entry = all_ov.get(key)
    return dict(entry) if isinstance(entry, dict) else {}


def save_look_overrides(look_id: str, overrides: dict[str, Any], *, source: str = "local") -> dict[str, Any]:
    key = str(look_id or "").strip().lower()
    all_ov = _read_all_overrides()
    clean = {k: v for k, v in (overrides or {}).items() if v not in (None, "")}
    clean["updated_at"] = _now_iso()
    clean["source"] = source
    all_ov[key] = clean
    path = _overrides_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(all_ov, indent=2, ensure_ascii=False), encoding="utf-8")
    return clean


def _apply_property_overrides_to_markdown(markdown: str, prop_overrides: dict[str, Any]) -> str:
    """Reflect structured Notion card property edits directly into the canonical Markdown text."""
    updated = str(markdown or "")
    dna = str(prop_overrides.get("style_dna") or "").strip()
    if dna:
        if re.search(r"(\*\*(?:100%-Positive\s+)?Style DNA:\*\*\s*)`[^`]+`", updated):
            updated = re.sub(r"(\*\*(?:100%-Positive\s+)?Style DNA:\*\*\s*)`[^`]+`", rf"\1`{dna}`", updated, count=1)
    reject = str(prop_overrides.get("reject") or "").strip()
    if reject:
        if re.search(r"(\*\*Reject[^*]*:\*\*\s*).+", updated):
            updated = re.sub(r"(\*\*Reject[^*]*:\*\*\s*).+", rf"\1{reject}", updated, count=1)
    fps = prop_overrides.get("cadenceFps")
    if fps in {8, 10, 12, 24, 30}:
        updated = re.sub(r"`cadenceFps:\s*\d+`", f"`cadenceFps: {fps}`", updated, count=1)
    reveal = str(prop_overrides.get("reveal") or "").strip()
    if reveal in {"none", "wipe", "fade", "pop", "panel", "sticker_slap"}:
        updated = re.sub(r'`reveal:\s*"[a-z_]+"`', f'`reveal: "{reveal}"`', updated, count=1)
    fb = str(prop_overrides.get("last_resort_fallback") or "").strip()
    if fb in {"look_card", "stock_styled", "speaker_punch"}:
        updated = re.sub(r"STILL_EXHAUSTED_FALLBACK=(?:look_card|stock_styled|speaker_punch)", f"STILL_EXHAUSTED_FALLBACK={fb}", updated, count=1)
    return updated


def update_look_bible_local(
    look_id: str,
    markdown: str,
    *,
    source: str = "local",
    push_to_notion: bool = False,
) -> dict[str, Any]:
    """Validate, back up, write `.agents/skills/story-looks/references/<look_id>.md`, and refresh live runtime overrides."""
    from app.services.overlay_styles import LOOKS

    key = str(look_id or "").strip().lower()
    valid_ids = {str(item["id"]) for item in LOOKS}
    if key not in valid_ids:
        raise ValueError(f"Unknown look_id '{look_id}'. Available: {sorted(valid_ids)}")

    errors = validate_look_bible_markdown(key, markdown)
    if errors:
        raise ValueError("; ".join(errors))

    target = _references_dir() / f"{key}.md"
    backup_path = ""
    if target.is_file():
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        bfile = _backup_dir() / f"{key}_{stamp}.md"
        bfile.write_text(target.read_text(encoding="utf-8"), encoding="utf-8")
        backup_path = str(bfile)

    normalized = markdown.rstrip() + "\n"
    target.write_text(normalized, encoding="utf-8")
    parsed = parse_look_bible_fields(normalized)
    saved_ov = save_look_overrides(key, parsed, source=source)

    result: dict[str, Any] = {
        "look_id": key,
        "path": str(target),
        "content_hash": _sha256(normalized),
        "backup_path": backup_path,
        "overrides": saved_ov,
        "source": source,
    }
    if push_to_notion and notion_configured():
        result["notion_sync"] = push_looks_to_notion(look_ids=[key], force=True)
    return result


# ---------------------------------------------------------------------------
# Markdown <-> Notion Blocks Conversion
# ---------------------------------------------------------------------------

def _rich_text(text: str) -> list[dict[str, Any]]:
    """Split text into Notion rich_text chunks (max 1900 chars each)."""
    raw = str(text or "")
    if not raw:
        return []
    return [{"type": "text", "text": {"content": raw[i:i + 1900]}} for i in range(0, len(raw), 1900)]


def markdown_to_notion_blocks(markdown: str) -> list[dict[str, Any]]:
    """Convert a 1-Pager Look Bible Markdown string into clean Notion API blocks."""
    blocks: list[dict[str, Any]] = []
    lines = str(markdown or "").splitlines()
    in_code = False
    code_lines: list[str] = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("```"):
            if in_code:
                blocks.append({
                    "object": "block",
                    "type": "code",
                    "code": {"rich_text": _rich_text("\n".join(code_lines)), "language": "plain text"},
                })
                code_lines = []
                in_code = False
            else:
                in_code = True
            continue
        if in_code:
            code_lines.append(line)
            continue
        if not stripped:
            continue
        if stripped.startswith("### "):
            blocks.append({"object": "block", "type": "heading_3", "heading_3": {"rich_text": _rich_text(stripped[4:])}})
        elif stripped.startswith("## "):
            blocks.append({"object": "block", "type": "heading_2", "heading_2": {"rich_text": _rich_text(stripped[3:])}})
        elif stripped.startswith("# "):
            blocks.append({"object": "block", "type": "heading_1", "heading_1": {"rich_text": _rich_text(stripped[2:])}})
        elif stripped.startswith("- ") or stripped.startswith("* "):
            blocks.append({"object": "block", "type": "bulleted_list_item", "bulleted_list_item": {"rich_text": _rich_text(stripped[2:])}})
        elif re.match(r"^\d+\.\s+", stripped):
            item = re.sub(r"^\d+\.\s+", "", stripped)
            blocks.append({"object": "block", "type": "numbered_list_item", "numbered_list_item": {"rich_text": _rich_text(item)}})
        else:
            blocks.append({"object": "block", "type": "paragraph", "paragraph": {"rich_text": _rich_text(stripped)}})
    return blocks[:95]


def _plain_rich_text(items: list[dict[str, Any]] | None) -> str:
    return "".join(str(part.get("plain_text") or (part.get("text") or {}).get("content") or "") for part in (items or []))


def notion_blocks_to_markdown(blocks: list[dict[str, Any]]) -> str:
    """Convert Notion page blocks back into canonical Look Bible Markdown."""
    out: list[str] = []
    num_idx = 0
    for blk in blocks or []:
        btype = str(blk.get("type") or "")
        body = blk.get(btype) if isinstance(blk.get(btype), dict) else {}
        text = _plain_rich_text(body.get("rich_text"))
        if btype != "numbered_list_item":
            num_idx = 0
        if btype == "heading_1":
            out.append(f"# {text}")
            out.append("")
        elif btype == "heading_2":
            out.append(f"## {text}")
        elif btype == "heading_3":
            out.append(f"### {text}")
        elif btype == "bulleted_list_item":
            out.append(f"- {text}")
        elif btype == "numbered_list_item":
            num_idx += 1
            out.append(f"{num_idx}. {text}")
        elif btype == "code":
            out.append("```")
            out.append(text)
            out.append("```")
        elif btype == "paragraph" and text.strip():
            out.append(text)
    return "\n".join(out).strip() + "\n"


# ---------------------------------------------------------------------------
# Notion HTTP Helpers & Two-Way Sync
# ---------------------------------------------------------------------------

def _notion_headers(api_key: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {api_key}",
        "Notion-Version": NOTION_VERSION,
        "Content-Type": "application/json",
    }


def _notion_request(method: str, path: str, api_key: str, payload: dict | None = None, timeout: int = 30) -> dict:
    url = f"{NOTION_API_BASE}{path}"
    resp = requests.request(method, url, headers=_notion_headers(api_key), json=payload, timeout=timeout)
    if resp.status_code >= 400:
        detail = resp.text[:300]
        raise RuntimeError(f"Notion API {method} {path} HTTP {resp.status_code}: {detail}")
    return resp.json() if resp.text.strip() else {}


def ensure_notion_database() -> str:
    """Return configured Notion database ID, or auto-create the 'Story Looks Knowledge Base' database under NOTION_PARENT_PAGE_ID."""
    creds = notion_credentials()
    if not creds["api_key"]:
        raise ValueError("NOTION_API_KEY is not configured. Open Keys and paste your Notion integration token.")
    if creds["database_id"]:
        return creds["database_id"]
    if not creds["parent_page_id"]:
        raise ValueError("Set either NOTION_LOOKS_DATABASE_ID or NOTION_PARENT_PAGE_ID in Studio Keys.")

    schema = {
        "parent": {"type": "page_id", "page_id": creds["parent_page_id"]},
        "title": [{"type": "text", "text": {"content": "Story Looks Knowledge Base (13 Look Bibles)"}}],
        "properties": {
            "Name": {"title": {}},
            "Look ID": {"rich_text": {}},
            "Cadence FPS": {"number": {"format": "number"}},
            "Reveal": {
                "select": {
                    "options": [
                        {"name": "sticker_slap", "color": "pink"},
                        {"name": "pop", "color": "green"},
                        {"name": "wipe", "color": "blue"},
                        {"name": "panel", "color": "red"},
                        {"name": "fade", "color": "purple"},
                        {"name": "none", "color": "gray"},
                    ]
                }
            },
            "Fallback Mode": {
                "select": {
                    "options": [
                        {"name": "stock_styled", "color": "pink"},
                        {"name": "look_card", "color": "blue"},
                        {"name": "speaker_punch", "color": "gray"},
                    ]
                }
            },
            "Border Hex": {"rich_text": {}},
            "Style DNA": {"rich_text": {}},
            "QA Reject": {"rich_text": {}},
            "Content Hash": {"rich_text": {}},
            "Last Synced": {"date": {}},
        },
    }
    created = _notion_request("POST", "/databases", creds["api_key"], schema)
    db_id = _normalize_notion_id(str(created.get("id") or ""))
    if not db_id:
        raise RuntimeError("Notion did not return a database id.")
    state = read_sync_state()
    state["database_id"] = db_id
    write_sync_state(state)
    return db_id


def _build_notion_properties(look_id: str, markdown: str) -> dict[str, Any]:
    from app.services.fallback_policy import single_look_spec

    spec = single_look_spec(look_id)
    parsed = parse_look_bible_fields(markdown)
    preset = spec["motion_preset"]
    label = str(spec["meta"]["label"])
    fps = int(parsed.get("cadenceFps") or preset.get("cadenceFps") or 30)
    reveal = str(parsed.get("reveal") or preset.get("reveal") or "pop")
    fb_mode = str(parsed.get("last_resort_fallback") or spec["default_last_resort_fallback"] or "look_card")
    border = str((spec.get("overlay_tokens") or {}).get("border") or "#1F2933")
    dna = str(parsed.get("style_dna") or spec.get("style_dna") or "")
    reject = str(parsed.get("reject") or (spec.get("card") or {}).get("reject") or "")

    return {
        "Name": {"title": _rich_text(label)},
        "Look ID": {"rich_text": _rich_text(look_id)},
        "Cadence FPS": {"number": fps},
        "Reveal": {"select": {"name": reveal}},
        "Fallback Mode": {"select": {"name": fb_mode}},
        "Border Hex": {"rich_text": _rich_text(border)},
        "Style DNA": {"rich_text": _rich_text(dna)},
        "QA Reject": {"rich_text": _rich_text(reject)},
        "Content Hash": {"rich_text": _rich_text(_sha256(markdown))},
        "Last Synced": {"date": {"start": _now_iso()}},
    }


def _extract_notion_properties(props: dict[str, Any]) -> dict[str, Any]:
    def _rt(name: str) -> str:
        item = props.get(name) if isinstance(props.get(name), dict) else {}
        return _plain_rich_text(item.get("rich_text") or item.get("title")).strip()

    def _sel(name: str) -> str:
        item = props.get(name) if isinstance(props.get(name), dict) else {}
        sel = item.get("select")
        return str((sel or {}).get("name") or "").strip()

    fps_item = props.get("Cadence FPS") if isinstance(props.get("Cadence FPS"), dict) else {}
    fps_val = fps_item.get("number")
    out: dict[str, Any] = {
        "look_id": _rt("Look ID").lower(),
        "style_dna": _rt("Style DNA"),
        "reject": _rt("QA Reject"),
        "reveal": _sel("Reveal"),
        "last_resort_fallback": _sel("Fallback Mode"),
        "content_hash": _rt("Content Hash"),
    }
    if isinstance(fps_val, (int, float)):
        out["cadenceFps"] = int(fps_val)
    return out


def _replace_page_blocks(api_key: str, page_id: str, new_blocks: list[dict[str, Any]]) -> None:
    existing = _notion_request("GET", f"/blocks/{page_id}/children?page_size=100", api_key)
    for child in existing.get("results") or []:
        cid = child.get("id")
        if cid:
            try:
                _notion_request("DELETE", f"/blocks/{cid}", api_key)
            except Exception:
                pass
    if new_blocks:
        _notion_request("PATCH", f"/blocks/{page_id}/children", api_key, {"children": new_blocks})


def _query_notion_pages(api_key: str, database_id: str) -> dict[str, dict[str, Any]]:
    data = _notion_request("POST", f"/databases/{database_id}/query", api_key, {"page_size": 100})
    by_look: dict[str, dict[str, Any]] = {}
    for page in data.get("results") or []:
        props = page.get("properties") or {}
        extracted = _extract_notion_properties(props)
        lid = extracted.get("look_id")
        if lid:
            by_look[lid] = {"page": page, "props": extracted}
    return by_look


def push_looks_to_notion(look_ids: list[str] | None = None, *, force: bool = False) -> dict[str, Any]:
    """Push local 1-Pager Look Bibles (Server -> Notion) as visual Notion cards."""
    from app.services.overlay_styles import LOOKS

    creds = notion_credentials()
    db_id = ensure_notion_database()
    api_key = creds["api_key"]
    state = read_sync_state()
    state["database_id"] = db_id
    existing_remote = _query_notion_pages(api_key, db_id)

    targets = [str(x).strip().lower() for x in (look_ids or [item["id"] for item in LOOKS])]
    pushed, skipped, errors = [], [], []

    for lid in targets:
        md_file = _references_dir() / f"{lid}.md"
        if not md_file.is_file():
            errors.append({"look_id": lid, "error": "Local 1-pager file missing."})
            continue
        markdown = md_file.read_text(encoding="utf-8")
        local_hash = _sha256(markdown)
        entry = dict((state.get("looks") or {}).get(lid) or {})
        remote_info = existing_remote.get(lid)
        page_id = str((remote_info or {}).get("page", {}).get("id") or entry.get("page_id") or "")

        if not force and page_id and entry.get("local_hash") == local_hash:
            skipped.append(lid)
            continue

        props = _build_notion_properties(lid, markdown)
        blocks = markdown_to_notion_blocks(markdown)
        try:
            if page_id:
                updated = _notion_request("PATCH", f"/pages/{page_id}", api_key, {"properties": props})
                _replace_page_blocks(api_key, page_id, blocks)
                page_url = str(updated.get("url") or entry.get("url") or "")
                last_edited = str(updated.get("last_edited_time") or _now_iso())
            else:
                created = _notion_request(
                    "POST",
                    "/pages",
                    api_key,
                    {"parent": {"database_id": db_id}, "properties": props, "children": blocks},
                )
                page_id = str(created.get("id") or "")
                page_url = str(created.get("url") or "")
                last_edited = str(created.get("last_edited_time") or _now_iso())
            state.setdefault("looks", {})[lid] = {
                "page_id": page_id,
                "url": page_url,
                "local_hash": local_hash,
                "remote_last_edited": last_edited,
                "last_synced_at": _now_iso(),
                "last_direction": "push",
            }
            pushed.append({"look_id": lid, "page_id": page_id, "url": page_url})
        except Exception as exc:
            errors.append({"look_id": lid, "error": str(exc)[:240]})

    write_sync_state(state)
    return {"direction": "push", "database_id": db_id, "pushed": pushed, "skipped": skipped, "errors": errors}


def pull_looks_from_notion(look_ids: list[str] | None = None, *, force: bool = False) -> dict[str, Any]:
    """Pull updated Look Bible cards from Notion (Notion -> Server) and activate live runtime overrides."""
    creds = notion_credentials()
    db_id = ensure_notion_database()
    api_key = creds["api_key"]
    state = read_sync_state()
    state["database_id"] = db_id
    remote_pages = _query_notion_pages(api_key, db_id)

    wanted = {str(x).strip().lower() for x in look_ids} if look_ids else None
    pulled, skipped, errors = [], [], []

    for lid, info in remote_pages.items():
        if wanted is not None and lid not in wanted:
            continue
        page = info["page"]
        page_id = str(page.get("id") or "")
        last_edited = str(page.get("last_edited_time") or "")
        entry = dict((state.get("looks") or {}).get(lid) or {})
        if not force and entry.get("remote_last_edited") == last_edited:
            skipped.append(lid)
            continue
        try:
            blocks_resp = _notion_request("GET", f"/blocks/{page_id}/children?page_size=100", api_key)
            blocks = blocks_resp.get("results") or []
            md = notion_blocks_to_markdown(blocks)
            if len(md.strip()) < 120:
                local_file = _references_dir() / f"{lid}.md"
                if local_file.is_file():
                    md = local_file.read_text(encoding="utf-8")
            md = _apply_property_overrides_to_markdown(md, info["props"])
            saved = update_look_bible_local(lid, md, source="notion", push_to_notion=False)
            state.setdefault("looks", {})[lid] = {
                "page_id": page_id,
                "url": str(page.get("url") or entry.get("url") or ""),
                "local_hash": saved["content_hash"],
                "remote_last_edited": last_edited,
                "last_synced_at": _now_iso(),
                "last_direction": "pull",
            }
            pulled.append({"look_id": lid, "page_id": page_id, "overrides": saved["overrides"]})
        except Exception as exc:
            errors.append({"look_id": lid, "error": str(exc)[:240]})

    write_sync_state(state)
    return {"direction": "pull", "database_id": db_id, "pulled": pulled, "skipped": skipped, "errors": errors}


def sync_looks_with_notion(
    direction: str = "both",
    look_ids: list[str] | None = None,
    *,
    force: bool = False,
) -> dict[str, Any]:
    """Two-way sync between local 1-Pager Look Bibles and Notion Look Cards."""
    mode = str(direction or "both").strip().lower()
    if mode == "push":
        return push_looks_to_notion(look_ids=look_ids, force=force)
    if mode == "pull":
        return pull_looks_from_notion(look_ids=look_ids, force=force)

    # Bi-directional: pull newer Notion edits first (preserving local backups), then push new/changed local looks.
    pull_res = pull_looks_from_notion(look_ids=look_ids, force=False)
    pulled_ids = {item["look_id"] for item in pull_res.get("pulled") or []}
    from app.services.overlay_styles import LOOKS

    all_targets = [str(x).strip().lower() for x in (look_ids or [item["id"] for item in LOOKS])]
    push_targets = [lid for lid in all_targets if lid not in pulled_ids]
    push_res = push_looks_to_notion(look_ids=push_targets, force=force) if push_targets else {"pushed": [], "skipped": [], "errors": []}
    return {
        "direction": "both",
        "database_id": pull_res.get("database_id") or push_res.get("database_id") or "",
        "pulled": pull_res.get("pulled") or [],
        "pushed": push_res.get("pushed") or [],
        "skipped": sorted(set(pull_res.get("skipped") or []) & set(push_res.get("skipped") or [])),
        "errors": (pull_res.get("errors") or []) + (push_res.get("errors") or []),
    }


def list_look_knowledge() -> dict[str, Any]:
    """Return status summary of all 13 Look Bibles, live runtime overrides, and Notion sync mapping."""
    from app.services.overlay_styles import LOOKS

    creds = notion_credentials()
    state = read_sync_state()
    rows = []
    for item in LOOKS:
        lid = str(item["id"])
        md_file = _references_dir() / f"{lid}.md"
        exists = md_file.is_file()
        sync_row = dict((state.get("looks") or {}).get(lid) or {})
        ov = load_look_overrides(lid)
        rows.append({
            "look_id": lid,
            "label": item["label"],
            "has_one_pager": exists,
            "one_pager_uri": f"pipeline://looks/{lid}/one-pager",
            "notion_page_id": sync_row.get("page_id") or "",
            "notion_url": sync_row.get("url") or "",
            "last_synced_at": sync_row.get("last_synced_at") or "",
            "last_direction": sync_row.get("last_direction") or "",
            "override_active": bool(ov),
            "override_source": ov.get("source") or "",
        })
    return {
        "notion_configured": notion_configured(),
        "database_id": creds["database_id"],
        "has_parent_page": bool(creds["parent_page_id"]),
        "count": len(rows),
        "looks": rows,
    }
