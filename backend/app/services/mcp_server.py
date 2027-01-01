"""Model Context Protocol (MCP 2025-03-26) server for the Video Generation Pipeline.

Exposes the exact 13 Story Looks, Visual Lock / Prompt Director rules, 4-Gate Vision QA,
Face-Safe 4-Mode Overlay Planner, Fallback & Last-Resort Override Matrix, Remotion Motion Cards,
and Nano Banana Queue tools over BOTH:
  1. Stdio JSON-RPC (`python3 mcp/video_pipeline_mcp.py`) for Antigravity, Cursor, Claude Code, Codex, Windsurf.
  2. Streamable HTTP JSON-RPC (`POST /mcp` on the FastAPI backend) for remote / web AI agents.

Zero third-party MCP SDK dependencies required (pure Python stdlib + backend services).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

PROTOCOL_VERSION = "2025-03-26"
SERVER_INFO = {
    "name": "video-generation-pipeline",
    "version": "1.0.0",
}

REPO_ROOT = Path(__file__).resolve().parents[3]


def _read_skill_text(rel_path: str) -> str:
    path = REPO_ROOT / rel_path
    if path.is_file():
        return path.read_text(encoding="utf-8")
    return f"Skill file not found at {rel_path}."


RESOURCES: list[dict[str, Any]] = [
    {
        "uri": "pipeline://looks",
        "name": "All 13 Story Looks Catalog",
        "description": "Complete locked palettes, positive-only Style DNA, turnaround, reject rules, overlay tokens, and Remotion motion presets for all 13 looks.",
        "mimeType": "application/json",
    },
    {
        "uri": "pipeline://fallbacks",
        "name": "Complete Fallback & Last-Resort Override Matrix",
        "description": "Ordered fallback chains for Creative LLMs (Ultra Claude 5.5 -> Gemini Neon -> Gemini API), Still Generation (Gemini -> Cloudflare -> Ultra Nano Banana -> Flux -> Last Resort), Stock, 4-Gate Vision QA, Animation (Remotion -> Veo -> FFmpeg), and Universal Last-Resort Overrides.",
        "mimeType": "application/json",
    },
    {
        "uri": "pipeline://rules/overlay",
        "name": "Face-Safe 4-Mode Overlay Placement Rules",
        "description": "9:16 safe zones (x: 6%-84%, y: 8%-79%), full_cutaway, face-centered split_50_50, and face-clearing floating_card geometry rules.",
        "mimeType": "application/json",
    },
    {
        "uri": "pipeline://rules/qa",
        "name": "Universal 4-Gate Vision QA & Prompt Hygiene Rules",
        "description": "Mandatory letters, grid, wrong_look, and wrong_subject QA gates plus text-free Visual Lock and action-first framing rules for all 13 looks.",
        "mimeType": "application/json",
    },
    {
        "uri": "pipeline://skills/story-looks",
        "name": "Skill: story-looks (SKILL.md)",
        "description": "Full studio guide for all 13 Story Looks, palettes, motion bible, and 4-Gate QA.",
        "mimeType": "text/markdown",
    },
    {
        "uri": "pipeline://skills/shot-direction",
        "name": "Skill: shot-direction (SKILL.md)",
        "description": "Shot direction, On this line rows, mapped cast, Ultra Claude routing, and Face-Safe 4-Mode overlays.",
        "mimeType": "text/markdown",
    },
    {
        "uri": "pipeline://skills/nano-banana-finish",
        "name": "Skill: nano-banana-finish (SKILL.md)",
        "description": "Workflow for completing unfinished/rejected story scenes with Nano Banana (Ultra) stills and Remotion animations.",
        "mimeType": "text/markdown",
    },
    {
        "uri": "pipeline://roadmap/veed-parity",
        "name": "Future Roadmap: VEED.io Parity PRD, Skills & 9-Agent MCP Plan",
        "description": "Saved future implementation blueprint (FR-01..FR-12, 10 new skills, 9-agent MCP plan, Phases 1-4).",
        "mimeType": "text/markdown",
    },
]


def _all_resources() -> list[dict[str, Any]]:
    """Static studio resources plus on-demand 1-Pager Look Bibles for all 13 Story Looks."""
    from app.services.overlay_styles import LOOKS

    items = list(RESOURCES)
    for look in LOOKS:
        lid = str(look["id"])
        label = str(look["label"])
        items.append({
            "uri": f"pipeline://looks/{lid}/one-pager",
            "name": f"Look Bible (1-Pager): {label}",
            "description": f"1-page implementation bible for {label} ({lid}): web references, 60/30/10 palette, Style DNA, Remotion/SFX recipe, 4-Gate QA rubric, fallback behavior, and decision scorecard.",
            "mimeType": "text/markdown",
        })
    return items

TOOLS: list[dict[str, Any]] = [
    {
        "name": "list_story_looks",
        "description": "List all 13 supported Story Looks with their source type, Remotion cadence/reveal/frameStyle, overlay border token, and last-resort fallback mode.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "get_look_spec",
        "description": "Get the complete authoritative look specification (locked palette, 100%-positive Style DNA, turnaround, reject rules, Remotion motion preset, overlay tokens) for a single Story Look.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "look_id": {
                    "type": "string",
                    "description": "Look ID (e.g. y2k_scrapbook, paper_cut, flat_vector, comic, cinematic, watercolor, clay, anime, collage, infographic, whiteboard, stock, kinetic).",
                },
                "include_one_pager": {
                    "type": "boolean",
                    "default": False,
                    "description": "Set true to include the full 1-Pager Look Bible Markdown inline.",
                },
            },
            "required": ["look_id"],
        },
    },
    {
        "name": "get_fallback_policy",
        "description": "Return the exact ordered fallback chain and last-resort default/override rule for one stage or the entire pipeline.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "stage": {
                    "type": "string",
                    "enum": ["all", "llm", "still", "stock", "vision_qa", "animation", "last_resort"],
                    "description": "Pipeline stage to inspect (default: 'all').",
                },
                "look_id": {
                    "type": "string",
                    "description": "Optional look ID to resolve the exact default last-resort fallback mode for that look.",
                },
            },
        },
    },
    {
        "name": "plan_overlay_layout",
        "description": "Compute the exact Face-Safe 9:16 overlay layout mode, box geometry, look border/radius tokens, and speaker_focus_y vertical reframe coordinate.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "look_id": {"type": "string", "description": "Selected Story Look ID."},
                "scene_index": {"type": "integer", "default": 0},
                "total_scenes": {"type": "integer", "default": 1},
                "duration": {"type": "number", "default": 3.0},
                "subject": {"type": "string", "default": ""},
                "action": {"type": "string", "default": ""},
                "text": {"type": "string", "default": ""},
                "prev_layout": {"type": "string", "default": ""},
                "preferred": {"type": "string", "default": ""},
                "head_top": {"type": "number", "description": "Normalized speaker head top (0..1)."},
                "head_bottom": {"type": "number", "description": "Normalized speaker head bottom (0..1)."},
            },
            "required": ["look_id"],
        },
    },
    {
        "name": "build_scene_prompt",
        "description": "Build a clean, 100%-positive, text-free 9:16 image prompt and matching Remotion animation prompt for a story scene using the look's locked Style DNA.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "look_id": {"type": "string"},
                "subject": {"type": "string"},
                "action": {"type": "string", "default": ""},
                "spoken": {"type": "string", "default": ""},
                "story": {"type": "string", "default": ""},
                "bible": {"type": "string", "default": ""},
                "on_line": {"type": "string", "default": ""},
                "compact": {"type": "boolean", "default": True},
            },
            "required": ["look_id", "subject"],
        },
    },
    {
        "name": "get_motion_card",
        "description": "Return the look-matched Remotion motion card (cadenceFps, reveal, frameStyle, bg, tiltDeg, scale, drift, focus, cueAtPct) for a scene.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "look_id": {"type": "string"},
                "duration_frames": {"type": "integer", "default": 90},
                "spoken": {"type": "string", "default": ""},
                "action": {"type": "string", "default": ""},
                "subject": {"type": "string", "default": ""},
                "use_llm": {"type": "boolean", "default": False, "description": "Set true to ask Ultra Claude Sonnet 5.5 for custom scene choreography; false returns instant look preset defaults."},
            },
            "required": ["look_id"],
        },
    },
    {
        "name": "validate_still_qa",
        "description": "Run the universal 4-Gate Vision QA check (letters, grid, wrong_look, wrong_subject) on a generated still image path.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "image_path": {"type": "string", "description": "Absolute path to the generated PNG/JPG still."},
                "look_id": {"type": "string"},
                "subject": {"type": "string", "default": ""},
                "action": {"type": "string", "default": ""},
                "spoken": {"type": "string", "default": ""},
            },
            "required": ["image_path", "look_id"],
        },
    },
    {
        "name": "get_nano_banana_queue",
        "description": "Inspect unfinished or QA-rejected scenes awaiting Nano Banana (Ultra) stills & Remotion animations for a project (or list recent projects if project_id is omitted).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string", "default": ""},
            },
        },
    },
    {
        "name": "apply_scene_stills",
        "description": "Attach generated 9:16 still image paths to specific beat indices of a project, render look-matched Remotion animations (e.g. y2k_zine 10fps, paper_card 12fps), and place face-safe overlays onto the timeline.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "stills_by_index": {
                    "type": "object",
                    "description": "Mapping of beat index (as string or int) to absolute image file path, e.g. {\"3\": \"/path/to/beat3.jpg\"}.",
                    "additionalProperties": {"type": "string"},
                },
                "render_remotion": {"type": "boolean", "default": True},
            },
            "required": ["project_id", "stills_by_index"],
        },
    },
    {
        "name": "generate_nano_banana_still",
        "description": "Generate a single 9:16 look-matched still via Google Nano Banana (Gemini API -> headless Ultra agy image-generator with 503 circuit breaker).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "prompt": {"type": "string", "description": "Positive-only 60-90 word visual prompt."},
                "output_path": {"type": "string", "description": "Absolute output file path (.png or .jpg)."},
                "look_id": {"type": "string", "default": "flat_vector"},
                "reference_paths": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional reference image paths for character/palette continuity.",
                },
            },
            "required": ["prompt", "output_path"],
        },
    },
    {
        "name": "render_fallback_look_card",
        "description": "Render the deterministic 1080x1920 look-matched fallback card PNG (Last-Resort Default Override `look_card`) for any of the 13 Story Looks when all external image providers are exhausted.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "look_id": {"type": "string", "description": "Story Look ID (e.g. y2k_scrapbook, paper_cut, comic, flat_vector)."},
                "output_path": {"type": "string", "description": "Absolute output PNG path."},
                "subject": {"type": "string", "default": ""},
                "words": {"type": "string", "default": ""},
                "spoken": {"type": "string", "default": ""},
            },
            "required": ["look_id", "output_path"],
        },
    },
    {
        "name": "stylize_stock_for_look",
        "description": "Composite any real stock photograph into an authentic 1080x1920 look-styled artwork (Y2K scrapbook magazine cutout with graph paper, ripped neon backing, white sticker border, masking tape & 4-point chrome stars; Collage parchment cutout; or Cinematic grade).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "photo_path": {"type": "string", "description": "Absolute path to source photograph."},
                "output_path": {"type": "string", "description": "Absolute output PNG path."},
                "look_id": {"type": "string", "default": "y2k_scrapbook"},
                "subject": {"type": "string", "default": ""},
                "words": {"type": "string", "default": ""},
            },
            "required": ["photo_path", "output_path"],
        },
    },
    {
        "name": "update_look_one_pager",
        "description": "Validate, back up, and update a Story Look's 1-Pager Look Bible (.agents/skills/story-looks/references/<look_id>.md), immediately activating live runtime overrides (Style DNA, QA Reject, Remotion cadence/reveal, fallback mode) and optionally pushing the updated Look Card to Notion.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "look_id": {"type": "string", "description": "Story Look ID (e.g. y2k_scrapbook, paper_cut, flat_vector)."},
                "markdown": {"type": "string", "description": "Updated 1-Pager Look Bible Markdown content."},
                "push_to_notion": {"type": "boolean", "default": False, "description": "Set true to immediately push the updated Look Card to Notion when configured."},
            },
            "required": ["look_id", "markdown"],
        },
    },
    {
        "name": "sync_notion_look_bibles",
        "description": "Two-way sync between the 13 local 1-Pager Look Bibles + 4 Core Studio Skills and Notion Look Cards (auto-creating the Notion databases under NOTION_PARENT_PAGE_ID). Pulled Notion card edits (Style DNA, QA Reject, Cadence FPS, Reveal, Fallback Mode, Director Notes, Live Runtime Notes) immediately update live pipeline rules.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "direction": {
                    "type": "string",
                    "enum": ["both", "push", "pull"],
                    "default": "both",
                    "description": "'both' pulls newer Notion edits then pushes local changes; 'push' updates Notion cards; 'pull' imports Notion edits locally.",
                },
                "look_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional subset of look IDs to sync; omit or pass empty array to sync all 13 looks.",
                },
                "force": {"type": "boolean", "default": False, "description": "Force sync even if content hash / remote timestamp is unchanged."},
                "include_skills": {"type": "boolean", "default": True, "description": "Also sync the 4 Core Studio Skills (story-looks, shot-direction, caption-transcription, nano-banana-finish)."},
            },
        },
    },
]

PROMPTS: list[dict[str, Any]] = [
    {
        "name": "direct_story_scene",
        "description": "Direct a single 9:16 vertical short-form scene using the studio's locked look Style DNA, text-free Visual Lock hygiene, action-first framing, and 4-Gate Vision QA standards.",
        "arguments": [
            {"name": "look_id", "description": "Story Look ID (e.g. y2k_scrapbook, paper_cut, flat_vector)", "required": True},
            {"name": "spoken", "description": "Exact spoken line for this beat", "required": True},
            {"name": "subject", "description": "Named characters/objects on this line", "required": False},
            {"name": "action", "description": "Concrete visual action on this line", "required": False},
        ],
    },
    {
        "name": "finish_story_with_nano_banana",
        "description": "Step-by-step runbook for any AI agent to complete pending/rejected story scenes using Nano Banana + Remotion + Face-Safe 4-Mode overlays.",
        "arguments": [
            {"name": "project_id", "description": "Project ID to inspect and complete", "required": True},
        ],
    },
]


def read_resource(uri: str) -> dict[str, Any]:
    from app.services.fallback_policy import FALLBACK_POLICY, OVERLAY_RULES, all_looks_spec

    if uri == "pipeline://looks":
        return {"uri": uri, "mimeType": "application/json", "text": json.dumps(all_looks_spec(), indent=2)}
    if uri == "pipeline://fallbacks":
        return {"uri": uri, "mimeType": "application/json", "text": json.dumps(FALLBACK_POLICY, indent=2)}
    if uri == "pipeline://rules/overlay":
        return {"uri": uri, "mimeType": "application/json", "text": json.dumps(OVERLAY_RULES, indent=2)}
    if uri == "pipeline://rules/qa":
        return {
            "uri": uri,
            "mimeType": "application/json",
            "text": json.dumps(FALLBACK_POLICY["stages"]["vision_qa"], indent=2),
        }
    if uri == "pipeline://skills/story-looks":
        return {"uri": uri, "mimeType": "text/markdown", "text": _read_skill_text(".agents/skills/story-looks/SKILL.md")}
    if uri == "pipeline://skills/shot-direction":
        return {"uri": uri, "mimeType": "text/markdown", "text": _read_skill_text(".agents/skills/shot-direction/SKILL.md")}
    if uri == "pipeline://skills/nano-banana-finish":
        return {"uri": uri, "mimeType": "text/markdown", "text": _read_skill_text(".agents/skills/nano-banana-finish/SKILL.md")}
    if uri == "pipeline://roadmap/veed-parity":
        return {"uri": uri, "mimeType": "text/markdown", "text": _read_skill_text("docs/roadmap/VEED_PARITY_PRD_AND_MCP_PLAN.md")}
    if uri.startswith("pipeline://looks/") and uri.endswith("/one-pager"):
        from app.services.fallback_policy import read_look_one_pager

        lid = uri[len("pipeline://looks/"):-len("/one-pager")].strip("/")
        return {"uri": uri, "mimeType": "text/markdown", "text": read_look_one_pager(lid)}
    raise KeyError(f"Unknown resource URI: {uri}")


def call_tool(name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    args = arguments or {}
    from app.services.fallback_policy import (
        FALLBACK_POLICY,
        OVERLAY_RULES,
        single_look_spec,
        still_exhausted_fallback,
    )

    if name == "list_story_looks":
        from app.services.motion_card import look_motion_preset
        from app.services.overlay_styles import LOOKS, LOOK_OVERLAY_TOKENS

        rows = []
        for item in LOOKS:
            lid = str(item["id"])
            preset = look_motion_preset(lid)
            tokens = LOOK_OVERLAY_TOKENS.get(lid) or {}
            rows.append({
                "id": lid,
                "label": item["label"],
                "primary": item["primary"],
                "source": item["source"],
                "cadenceFps": preset.get("cadenceFps"),
                "reveal": preset.get("reveal"),
                "frameStyle": preset.get("frameStyle"),
                "border": tokens.get("border"),
                "last_resort_fallback": still_exhausted_fallback(lid),
            })
        return {"count": len(rows), "looks": rows}

    if name == "get_look_spec":
        return single_look_spec(
            str(args.get("look_id") or ""),
            include_one_pager=bool(args.get("include_one_pager", False)),
        )

    if name == "get_fallback_policy":
        stage = str(args.get("stage") or "all").strip().lower()
        look_id = str(args.get("look_id") or "").strip().lower()
        if stage == "all":
            payload = dict(FALLBACK_POLICY)
            if look_id:
                payload["resolved_last_resort_for_look"] = {
                    "look_id": look_id,
                    "mode": still_exhausted_fallback(look_id),
                }
            return payload
        stages = FALLBACK_POLICY["stages"]
        if stage not in stages:
            raise ValueError(f"Unknown stage '{stage}'. Choose from: all, {', '.join(stages.keys())}")
        result = {"stage": stage, **stages[stage]}
        if look_id:
            result["resolved_last_resort_for_look"] = still_exhausted_fallback(look_id)
        return result

    if name == "plan_overlay_layout":
        from app.services.overlay_styles import choose_overlay_layout, overlay_layout_box

        look_id = str(args.get("look_id") or "flat_vector")
        layout = choose_overlay_layout(
            look_id,
            scene_index=int(args.get("scene_index") or 0),
            total_scenes=int(args.get("total_scenes") or 1),
            duration=float(args.get("duration") or 3.0),
            subject=str(args.get("subject") or ""),
            action=str(args.get("action") or ""),
            text=str(args.get("text") or ""),
            prev_layout=str(args.get("prev_layout") or ""),
            preferred=str(args.get("preferred") or ""),
        )
        head_band = None
        if args.get("head_top") is not None and args.get("head_bottom") is not None:
            head_band = (float(args["head_top"]), float(args["head_bottom"]))
        box = overlay_layout_box(layout, look_id, head_band)
        return {
            "look_id": look_id,
            "chosen_layout": layout,
            "box": box,
            "head_band": list(head_band) if head_band else None,
            "safe_zones": OVERLAY_RULES["safe_zones"],
        }

    if name == "build_scene_prompt":
        from app.services.look_models import compact_still_prompt, look_prompt, move_prompt, style_dna
        from app.services.motion_card import default_motion

        look_id = str(args.get("look_id") or "flat_vector")
        subject = str(args.get("subject") or "")
        action = str(args.get("action") or "")
        context = {
            "look": look_id,
            "spoken": str(args.get("spoken") or ""),
            "story": str(args.get("story") or ""),
            "bible": str(args.get("bible") or ""),
            "on_line": str(args.get("on_line") or ""),
            "motion_card": default_motion(90, look=look_id),
        }
        full_prompt = look_prompt(subject, action, context)
        still = compact_still_prompt(full_prompt, look_id, limit=650) if args.get("compact", True) else full_prompt
        anim = move_prompt(subject, action, {**context, "prompt": still})
        return {
            "look_id": look_id,
            "style_dna": style_dna(look_id),
            "still_prompt": still,
            "animation_prompt": anim,
            "rules": FALLBACK_POLICY["stages"]["vision_qa"]["prompt_hygiene"],
        }

    if name == "get_motion_card":
        from app.services.motion_card import default_motion, write_motion

        look_id = str(args.get("look_id") or "flat_vector")
        frames = int(args.get("duration_frames") or 90)
        if args.get("use_llm"):
            card = write_motion(
                spoken=str(args.get("spoken") or ""),
                action=str(args.get("action") or ""),
                subject=str(args.get("subject") or ""),
                look=look_id,
                duration_frames=frames,
            )
        else:
            card = default_motion(frames, look=look_id)
        return {"look_id": look_id, "motion_card": card}

    if name == "validate_still_qa":
        from app.services.compare_tracks import picture_reject_reason

        image_path = str(args.get("image_path") or "")
        look_id = str(args.get("look_id") or "")
        reason = picture_reject_reason(
            image_path,
            look_id,
            subject=str(args.get("subject") or ""),
            action=str(args.get("action") or ""),
            spoken=str(args.get("spoken") or ""),
        )
        return {
            "passed": not bool(reason),
            "reason": reason,
            "gates": ["letters", "grid", "wrong_look", "wrong_subject"],
        }

    if name == "get_nano_banana_queue":
        from app.services.nano_banana_pipeline import export_nano_banana_queue
        from app.services.project_manager import project_manager

        pid = str(args.get("project_id") or "").strip()
        if not pid:
            projects = project_manager.list_projects()
            return {"projects": [{"id": p.id, "name": p.name, "updated_at": str(getattr(p, "updated_at", ""))} for p in projects[:15]]}
        state = project_manager.get_project(pid)
        if not state:
            raise ValueError(f"Project '{pid}' not found.")
        return export_nano_banana_queue(state)

    if name == "apply_scene_stills":
        from app.services.nano_banana_pipeline import apply_nano_banana_results
        from app.services.project_manager import project_manager

        pid = str(args.get("project_id") or "").strip()
        state = project_manager.get_project(pid)
        if not state:
            raise ValueError(f"Project '{pid}' not found.")
        raw_map = args.get("stills_by_index") or {}
        stills_map = {int(k): str(v) for k, v in raw_map.items()}
        summary = apply_nano_banana_results(state, stills_map, render_remotion=bool(args.get("render_remotion", True)))
        project_manager.save_project(state)
        return summary

    if name == "generate_nano_banana_still":
        from app.services.nano_banana_pipeline import nano_banana_still

        prompt = str(args.get("prompt") or "")
        out = Path(str(args.get("output_path") or ""))
        look_id = str(args.get("look_id") or "flat_vector")
        refs = list(args.get("reference_paths") or [])
        made, note = nano_banana_still(prompt, out, references=refs, look=look_id)
        return {
            "success": bool(made and made.get("path")),
            "path": (made or {}).get("path") or "",
            "model": (made or {}).get("model") or "",
            "note": note,
        }

    if name == "render_fallback_look_card":
        from app.services.fallback_policy import render_look_fallback_still

        return render_look_fallback_still(
            str(args.get("output_path") or ""),
            look=str(args.get("look_id") or "flat_vector"),
            subject=str(args.get("subject") or ""),
            words=str(args.get("words") or ""),
            spoken=str(args.get("spoken") or ""),
        )

    if name == "stylize_stock_for_look":
        from app.services.fallback_policy import stylize_stock_for_look

        return stylize_stock_for_look(
            str(args.get("photo_path") or ""),
            str(args.get("output_path") or ""),
            look=str(args.get("look_id") or "y2k_scrapbook"),
            subject=str(args.get("subject") or ""),
            words=str(args.get("words") or ""),
        )

    if name == "update_look_one_pager":
        from app.services.knowledge_sync import update_look_bible_local

        return update_look_bible_local(
            str(args.get("look_id") or ""),
            str(args.get("markdown") or ""),
            source="mcp",
            push_to_notion=bool(args.get("push_to_notion", False)),
        )

    if name == "sync_notion_look_bibles":
        from app.services.knowledge_sync import sync_looks_with_notion

        raw_ids = args.get("look_ids")
        look_ids = [str(x) for x in raw_ids if x] if isinstance(raw_ids, list) and raw_ids else None
        return sync_looks_with_notion(
            direction=str(args.get("direction") or "both"),
            look_ids=look_ids,
            force=bool(args.get("force", False)),
            include_skills=bool(args.get("include_skills", True)),
        )

    raise KeyError(f"Unknown tool: {name}")


def get_prompt(name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    args = arguments or {}
    from app.services.fallback_policy import FALLBACK_POLICY, OVERLAY_RULES, single_look_spec

    if name == "direct_story_scene":
        look_id = str(args.get("look_id") or "y2k_scrapbook")
        spec = single_look_spec(look_id)
        spoken = str(args.get("spoken") or "")
        subject = str(args.get("subject") or "")
        action = str(args.get("action") or "")
        text = (
            f"Direct one 9:16 vertical short-form scene in the locked **{spec['meta']['label']}** (`{look_id}`) look.\n\n"
            f"- **Style DNA (100% positive):** {spec['style_dna']}\n"
            f"- **Locked Palette:** {spec['card'].get('palette')}\n"
            f"- **Turnaround:** {spec['card'].get('turnaround')}\n"
            f"- **Remotion Motion Preset:** {json.dumps(spec['motion_preset'])}\n"
            f"- **Spoken line:** {spoken}\n"
            + (f"- **Subject:** {subject}\n" if subject else "")
            + (f"- **Action:** {action}\n" if action else "")
            + "\n**Mandatory Rules (ALL 13 Looks):**\n"
            + "\n".join(f"- {rule}" for rule in FALLBACK_POLICY["stages"]["vision_qa"]["prompt_hygiene"])
            + "\n- **4-Gate Vision QA:** Must pass `letters`, `grid`, `wrong_look`, and `wrong_subject`.\n"
            + f"- **Overlay Safety:** {OVERLAY_RULES['invariants'][0]}\n"
        )
        return {
            "description": f"Scene direction brief for {look_id}",
            "messages": [{"role": "user", "content": {"type": "text", "text": text}}],
        }

    if name == "finish_story_with_nano_banana":
        pid = str(args.get("project_id") or "")
        text = (
            f"Complete all unfinished/rejected story scenes for project `{pid}`:\n"
            "1. Call `get_nano_banana_queue(project_id)` to fetch pending beats, Style DNA, cast visual lock, and reference image.\n"
            "2. Generate 9:16 stills sequentially (1-2 at a time) matching the locked Style DNA, text-free prop hygiene, and action-first framing.\n"
            "3. Validate each still via `validate_still_qa(image_path, look_id, subject, action, spoken)` (4-gate QA).\n"
            "4. Call `apply_scene_stills(project_id, stills_by_index, render_remotion=True)` to attach stills, render look-matched Remotion MP4s, and place face-safe overlays.\n"
            "5. If all image generators return 429/503, follow `get_fallback_policy(stage='last_resort')`."
        )
        return {
            "description": f"Nano Banana completion playbook for {pid}",
            "messages": [{"role": "user", "content": {"type": "text", "text": text}}],
        }

    raise KeyError(f"Unknown prompt: {name}")


def handle_jsonrpc(message: dict[str, Any]) -> dict[str, Any] | None:
    """Process a single MCP JSON-RPC 2.0 request/notification. Returns None for notifications."""
    if not isinstance(message, dict):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request"}}
    method = str(message.get("method") or "")
    req_id = message.get("id")
    params = message.get("params") if isinstance(message.get("params"), dict) else {}
    is_notification = "id" not in message

    def _ok(result: Any) -> dict[str, Any] | None:
        if is_notification:
            return None
        return {"jsonrpc": "2.0", "id": req_id, "result": result}

    def _err(code: int, msg: str) -> dict[str, Any] | None:
        if is_notification:
            return None
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": msg}}

    try:
        if method == "initialize":
            return _ok({
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {
                    "tools": {"listChanged": False},
                    "resources": {"subscribe": False, "listChanged": False},
                    "prompts": {"listChanged": False},
                },
                "serverInfo": SERVER_INFO,
                "instructions": (
                    "Video Generation Pipeline MCP server. Read pipeline://looks and pipeline://fallbacks "
                    "or call get_look_spec, get_fallback_policy, plan_overlay_layout, build_scene_prompt, "
                    "get_motion_card, validate_still_qa, get_nano_banana_queue, and apply_scene_stills "
                    "to reproduce the exact 13-look studio pipeline on any AI agent."
                ),
            })
        if method in {"notifications/initialized", "notifications/cancelled"}:
            return None
        if method == "ping":
            return _ok({})
        if method == "tools/list":
            return _ok({"tools": TOOLS})
        if method == "tools/call":
            tool_name = str(params.get("name") or "")
            tool_args = params.get("arguments") if isinstance(params.get("arguments"), dict) else {}
            try:
                result = call_tool(tool_name, tool_args)
                return _ok({
                    "content": [{"type": "text", "text": json.dumps(result, indent=2, ensure_ascii=False)}],
                    "structuredContent": result,
                    "isError": False,
                })
            except Exception as exc:
                return _ok({
                    "content": [{"type": "text", "text": f"Error: {exc}"}],
                    "isError": True,
                })
        if method == "resources/list":
            return _ok({"resources": _all_resources()})
        if method == "resources/read":
            uri = str(params.get("uri") or "")
            return _ok({"contents": [read_resource(uri)]})
        if method == "prompts/list":
            return _ok({"prompts": PROMPTS})
        if method == "prompts/get":
            prompt_name = str(params.get("name") or "")
            prompt_args = params.get("arguments") if isinstance(params.get("arguments"), dict) else {}
            return _ok(get_prompt(prompt_name, prompt_args))
        return _err(-32601, f"Method not found: {method}")
    except KeyError as exc:
        return _err(-32602, str(exc))
    except ValueError as exc:
        return _err(-32602, str(exc))
    except Exception as exc:
        return _err(-32603, f"Internal error: {exc}")


def serve_stdio() -> None:
    """Serve MCP over line-delimited JSON-RPC on stdin/stdout."""
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            payload = json.loads(line)
        except json.JSONDecodeError as exc:
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}}
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
            continue
        if isinstance(payload, list):
            responses = [r for r in (handle_jsonrpc(item) for item in payload) if r is not None]
            if responses:
                sys.stdout.write(json.dumps(responses, ensure_ascii=False) + "\n")
                sys.stdout.flush()
        else:
            resp = handle_jsonrpc(payload)
            if resp is not None:
                sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
                sys.stdout.flush()
