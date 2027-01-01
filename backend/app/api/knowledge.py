"""Knowledge & Two-Way Notion Look Bible Card + Core Skills Sync REST API."""
from __future__ import annotations

from typing import List, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.fallback_policy import read_look_one_pager, single_look_spec
from app.services.knowledge_sync import (
    list_look_knowledge,
    list_skill_knowledge,
    load_look_overrides,
    notion_configured,
    pull_looks_from_notion,
    pull_skills_from_notion,
    read_sync_state,
    sync_looks_with_notion,
    sync_skills_with_notion,
    update_look_bible_local,
)

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])


class UpdateLookBibleRequest(BaseModel):
    markdown: str = Field(..., min_length=1)
    push_to_notion: bool = False


class NotionSyncRequest(BaseModel):
    direction: str = Field("both", description="Sync direction: 'both', 'push', or 'pull'")
    look_ids: Optional[List[str]] = None
    force: bool = False
    include_skills: bool = True


class NotionSkillSyncRequest(BaseModel):
    direction: str = Field("both", description="Sync direction: 'both', 'push', or 'pull'")
    skill_ids: Optional[List[str]] = None
    force: bool = False


@router.get("/looks")
async def get_all_look_knowledge():
    return list_look_knowledge()


@router.get("/skills")
async def get_all_skill_knowledge():
    return list_skill_knowledge()


@router.get("/looks/{look_id}")
async def get_single_look_knowledge(look_id: str):
    key = str(look_id or "").strip().lower()
    try:
        spec = single_look_spec(key, include_one_pager=False)
        markdown = read_look_one_pager(key)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from None
    state = read_sync_state()
    sync_info = dict((state.get("looks") or {}).get(key) or {})
    return {
        "look_id": key,
        "markdown": markdown,
        "overrides": load_look_overrides(key),
        "spec": spec,
        "sync": sync_info,
    }


@router.put("/looks/{look_id}")
async def put_single_look_knowledge(look_id: str, req: UpdateLookBibleRequest):
    try:
        return update_look_bible_local(
            look_id,
            req.markdown,
            source="api",
            push_to_notion=req.push_to_notion,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None


@router.post("/notion/sync")
async def sync_notion_look_cards(req: NotionSyncRequest):
    direction = str(req.direction or "both").strip().lower()
    if direction not in {"both", "push", "pull"}:
        raise HTTPException(status_code=400, detail="direction must be 'both', 'push', or 'pull'.")
    try:
        return sync_looks_with_notion(
            direction=direction,
            look_ids=req.look_ids,
            force=req.force,
            include_skills=req.include_skills,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None


@router.post("/notion/sync-skills")
async def sync_notion_studio_skills(req: NotionSkillSyncRequest):
    direction = str(req.direction or "both").strip().lower()
    if direction not in {"both", "push", "pull"}:
        raise HTTPException(status_code=400, detail="direction must be 'both', 'push', or 'pull'.")
    try:
        return sync_skills_with_notion(
            direction=direction,
            skill_ids=req.skill_ids,
            force=req.force,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None


@router.post("/notion/webhook")
async def notion_look_cards_webhook(payload: dict | None = None):
    """Optional webhook / automation endpoint for instant Notion -> Server pulls."""
    if not notion_configured():
        return {"accepted": True, "skipped": "notion not configured"}
    look_ids = None
    if isinstance(payload, dict) and isinstance(payload.get("look_ids"), list):
        look_ids = [str(item) for item in payload["look_ids"] if item]
    try:
        looks_result = pull_looks_from_notion(look_ids=look_ids, force=False)
        skills_result = pull_skills_from_notion(force=False)
        return {"accepted": True, "result": looks_result, "skills_result": skills_result}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None
