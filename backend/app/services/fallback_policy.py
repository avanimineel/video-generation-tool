"""Canonical Fallback Policy, Last-Resort Override Rules, and Shared Pipeline Spec.

Single source of truth consumed by:
- The video generation backend pipeline
- The Model Context Protocol (MCP) server (stdio + Streamable HTTP /mcp)
- Agent Skills, Always-On Rules, and AGENTS.md
"""
from __future__ import annotations

import os
from typing import Any

LAST_RESORT_MODES = ("look_card", "stock_styled", "speaker_punch")
PHOTO_CUTOUT_LOOKS = ("y2k_scrapbook", "collage", "cinematic")


def still_exhausted_fallback(look: str = "") -> str:
    """Resolve the active last-resort fallback mode when all image providers fail (429/503/402/QA reject)."""
    explicit = os.getenv("STILL_EXHAUSTED_FALLBACK", "").strip().lower()
    if explicit in LAST_RESORT_MODES:
        return explicit
    look_id = str(look or "").strip().lower()
    if look_id in PHOTO_CUTOUT_LOOKS:
        return "stock_styled"
    return "look_card"


FALLBACK_POLICY: dict[str, Any] = {
    "version": "1.0.0",
    "summary": (
        "Deterministic multi-provider fallback policy for the 13-look vertical short-form video pipeline. "
        "Every stage degrades gracefully without crashing or leaving unstyled broken frames."
    ),
    "stages": {
        "llm": {
            "title": "Creative Text / JSON Planning (Story Spine, Visual Lock, Scene Prompts, Motion Cards)",
            "order": [
                {
                    "step": 1,
                    "provider": "Google AI Ultra (Claude 5.5 via headless agy CLI)",
                    "models": {
                        "story": "claude-opus-5-5-medium",
                        "director": "claude-sonnet-5-5-medium",
                        "motion": "claude-sonnet-5-5-low",
                        "studio": "claude-sonnet-5-5-high",
                    },
                    "guardrails": [
                        "Strip GEMINI_API_KEY from agy subprocess env so personal BYOK never disables Ultra third-party Claude access.",
                        "180s per-family cooldown circuit breaker (claude vs gemini pools tracked independently).",
                    ],
                },
                {
                    "step": 2,
                    "provider": "Google AI Ultra (Gemini Neon via headless agy CLI)",
                    "models": {"fallback": "gemini-4-neon-medium"},
                    "guardrails": ["Separate Ultra Gemini quota pool from Claude pool."],
                },
                {
                    "step": 3,
                    "provider": "Direct HTTP Google Gemini API",
                    "models": [
                        "gemini-3-flash-preview",
                        "gemini-2.5-flash",
                        "gemini-2.5-flash-lite",
                        "gemini-flash-latest",
                    ],
                    "guardrails": ["Rotates across all saved GEMINI_API_KEY lines on 429/401/400."],
                },
                {
                    "step": 4,
                    "provider": "Cursor SDK (optional, when CURSOR_API_KEY is configured)",
                    "models": ["composer-2.5"],
                },
                {
                    "step": 5,
                    "provider": "Deterministic Local Fallback",
                    "functions": ["local_story_plan()", "compact_still_prompt()", "default_motion(look)"],
                    "guardrails": ["Never fails; guarantees valid look-matched schema."],
                },
            ],
        },
        "still": {
            "title": "Still Image Generation (11 Generated Picture Looks)",
            "applies_to": [
                "paper_cut", "flat_vector", "whiteboard", "clay", "anime",
                "comic", "collage", "infographic", "cinematic", "watercolor", "y2k_scrapbook",
            ],
            "order": [
                {
                    "step": 1,
                    "provider": "Google Gemini Image API",
                    "models": [
                        "gemini-3.1-flash-image",
                        "gemini-2.5-flash-image",
                        "gemini-3-pro-image",
                        "gemini-2.0-flash-exp-image-generation",
                        "imagen-3.0-generate-002",
                        "nano-banana-pro-preview",
                    ],
                    "guardrails": ["Per-run 429 circuit breaker across all saved keys."],
                },
                {
                    "step": 2,
                    "provider": "Cloudflare Workers AI",
                    "models": ["@cf/black-forest-labs/flux-2-dev"],
                    "guardrails": ["9:16 1080x1920, supports up to 4 cast/style reference PNGs, per-run 429 circuit breaker."],
                },
                {
                    "step": 3,
                    "provider": "Google AI Ultra Nano Banana (built-in image-generator via headless agy / Ultra session)",
                    "models": ["gemini-nano-banana-3"],
                    "guardrails": ["Preferred ahead of free Pollinations flux; per-run 503 capacity circuit breaker; exports unfinished scenes to nano_banana_queue.json."],
                },
                {
                    "step": 4,
                    "provider": "Free Pollinations Flux",
                    "models": ["flux"],
                    "guardrails": ["650-char positive-only compact prompt; strictly gated by 4-Gate Vision QA so generic anime/doll headshots never pass."],
                },
                {
                    "step": 5,
                    "provider": "4-Gate Vision QA Rescue",
                    "actions": [
                        "1 tightened retry avoiding the exact reject reason",
                        "Nano Banana QA rescue",
                        "Preserve rejected candidate preview in UI (Use this picture & animate / Discard)",
                        "Record scene in nano_banana_queue.json",
                    ],
                },
                {
                    "step": 6,
                    "provider": "Last-Resort Default / Override Rule (STILL_EXHAUSTED_FALLBACK)",
                    "actions": ["Applies look_card / stock_styled / speaker_punch rule so no video has a dead blank stretch."],
                },
            ],
        },
        "stock": {
            "title": "Stock Documentary Look & Media Search Priority",
            "order": [
                {"step": 1, "provider": "Pexels"},
                {"step": 2, "provider": "Pixabay"},
                {"step": 3, "provider": "Wikimedia Commons (strictly last stock source; never above Pexels/Pixabay)"},
                {"step": 4, "provider": "Google Gemini Image API / Ultra Nano Banana (only if all 3 stock sources return 0 usable items)"},
                {"step": 5, "provider": "Last-Resort Default / Override Rule"},
            ],
        },
        "vision_qa": {
            "title": "Universal 4-Gate Vision QA (ALL 13 Looks)",
            "provider": "Direct HTTP Google Gemini Vision (gemini-2.5-flash)",
            "gates": {
                "letters": "Reject readable text, words, captions, or watermarks.",
                "grid": "Reject multi-panel grids, sprite sheets, contact sheets, or variation sheets.",
                "wrong_look": "Reject images violating the selected look's card (e.g., generic anime/doll headshots on Y2K scrapbook, 3D paper-craft on Flat vector).",
                "wrong_subject": "Reject images missing the expected subject, action, props, or spoken meaning — explicitly rejecting generic disconnected portraits/headshots staring at the camera.",
            },
            "prompt_hygiene": [
                "Text-free Visual Lock: describe purely visual, iconic prop traits — never specify written words, signage text, or numbers on mats, signs, scrolls, books, or shirts.",
                "Action-first environmental framing: medium or full-body shot showing hands, props, and interaction — never a static centered headshot.",
                "Look change invalidation: track prompt_look per scene and regenerate stale prompts whenever the selected look changes.",
            ],
            "on_api_outage": "Fail-open with unverified flag so Vision API outages never block production.",
        },
        "animation": {
            "title": "Animation / Video Rendering (ALL 13 Looks)",
            "order": [
                {
                    "step": 1,
                    "provider": "Local Remotion Engine (ANIMATION_ENGINE=remotion, default, $0, 1080x1920)",
                    "look_engines": {
                        "y2k_scrapbook": "y2k_zine 10 fps 4-layer stop-motion collage (graph paper -> ripped neon backing -> white-bordered sticker_slap cutout + boil -> staggered corner tape -> beat-cued cyan marker scribble + 4-point chrome/lime/pink sparkles)",
                        "paper_cut": "paper_card 12 fps stepped pop + tactile paper shadow",
                        "collage": "paper_card 12 fps stepped cutout pop",
                        "comic": "comic_ink 24 fps inked panel border",
                        "whiteboard": "clean 30 fps left-to-right marker wipe",
                        "cinematic": "vignette 24 fps film fade",
                        "watercolor": "soft_wash 30 fps wash fade",
                        "flat_vector": "clean 30 fps crisp pop/push",
                        "kinetic": "kinetic_typography 8-frame word ease-out + 12-frame 1.12x number punch",
                    },
                },
                {
                    "step": 2,
                    "provider": "Google Gemini Veo (only when ANIMATION_ENGINE=veo)",
                    "models": ["veo-3.1-generate-preview", "veo-2.0-generate-001"],
                },
                {
                    "step": 3,
                    "provider": "Local FFmpeg animate_paper_still()",
                    "details": "Translates On this line Move rows (walk/wave/rise/drift/hold) into 1080x1920 30fps zoompan MP4.",
                },
                {
                    "step": 4,
                    "provider": "Static Still + LookEffect CSS ease-in/out",
                    "details": "Guaranteed visible fallback if both Remotion and FFmpeg fail.",
                },
            ],
        },
        "last_resort": {
            "title": "Universal Last-Resort Default / Override Rule (When ALL Image Providers Fail)",
            "env_override": "STILL_EXHAUSTED_FALLBACK",
            "default_rule": {
                "photo_cutout_looks": {
                    "looks": list(PHOTO_CUTOUT_LOOKS),
                    "mode": "stock_styled",
                    "behavior": "Pull relevant Pexels -> Pixabay photo for the scene subject/action and animate inside the look's Remotion wrapper (e.g. y2k_zine torn sticker + tape + sparkles); fall back to look_card if stock returns 0 items.",
                },
                "all_other_generated_looks": {
                    "mode": "look_card",
                    "behavior": "Render a look-matched Remotion animated graphic/typography card using the look's exact locked palette, frameStyle, cadenceFps, and reveal. Tag still_model='fallback_card' and export to nano_banana_queue.json for later AI still upgrade.",
                },
            },
            "modes": {
                "look_card": "Zero-cost look-matched Remotion animated card using locked palette, frameStyle, cadenceFps, and key spoken phrase; tagged for Nano Banana upgrade.",
                "stock_styled": "Pexels -> Pixabay real photo wrapped inside the look's Remotion frame/motion engine (falls back to look_card if no stock match).",
                "speaker_punch": "Keep beat cleanly on speaker with kinetic captions + 12-frame 1.0->1.12x punch-in zoom, and queue scene in nano_banana_queue.json.",
            },
        },
    },
}

OVERLAY_RULES: dict[str, Any] = {
    "name": "Face-Safe 4-Mode Short-Form Overlay System",
    "canvas": "9:16 vertical (1080x1920)",
    "safe_zones": {"x": "6%-84%", "y": "8%-79%"},
    "invariants": [
        "Never paint a non-cutaway overlay over the speaker's face.",
        "Always pass speaker_head_band (head_top, head_bottom) from face detection into overlay_layout_box() and split_speaker_focus_y().",
        "Decorative finishes (film, light_leak, etc.) must never push scene 0 away from 0.00s.",
    ],
    "modes": {
        "full_cutaway": {
            "geometry": {"top": 0.0, "height": 1.0, "width": 1.0},
            "use_for": "Charts, diagrams, meters, visual metaphors, and cinematic/stock opening hooks.",
        },
        "split_50_50": {
            "geometry": {"top": 0.0, "height": 0.50, "width": 1.0},
            "use_for": "Opening hooks and primary narrative beats keeping speaker eye contact.",
            "mandatory_face_reframe": (
                "Bottom 50% MUST reframe speaker video centered vertically on speaker_head_band using "
                "split_speaker_focus_y(head_band) in BOTH preview (VideoViewer.tsx) and FFmpeg export (paint_look_effect)."
            ),
        },
        "floating_card": {
            "geometry": {"width": 0.62, "height": "0.20-0.31", "safe_y": "0.08-0.79"},
            "use_for": "Short beats (<=2.4s), chapter transitions, and outro CTAs.",
            "mandatory_face_clearance": (
                "Place strictly above head_top - 0.02 when head_top >= 0.36 or head_bottom > 0.58; "
                "otherwise strictly below head_bottom + 0.02 (clamped <= 0.79)."
            ),
        },
        "speaker_aroll": {
            "use_for": "Greetings, fillers, emotional pauses, and breathing room without graphics.",
        },
    },
}


def single_look_spec(look_id: str) -> dict[str, Any]:
    """Return the complete authoritative specification for one Story Look."""
    from app.services.look_models import LOOK_DETAILS, LOOK_STYLE_DNA, look_brief, look_style
    from app.services.motion_card import look_motion_preset
    from app.services.overlay_styles import LOOKS, LOOK_OVERLAY_TOKENS

    key = str(look_id or "").strip().lower()
    look_meta = next((dict(item) for item in LOOKS if item["id"] == key), None)
    if not look_meta:
        raise ValueError(f"Unknown look_id '{look_id}'. Available: {[item['id'] for item in LOOKS]}")
    return {
        "id": key,
        "meta": look_meta,
        "card": dict(LOOK_DETAILS.get(key) or {}),
        "drawing": look_style(key),
        "style_dna": LOOK_STYLE_DNA.get(key) or "",
        "brief": look_brief(key),
        "motion_preset": look_motion_preset(key),
        "overlay_tokens": dict(LOOK_OVERLAY_TOKENS.get(key) or {}),
        "default_last_resort_fallback": still_exhausted_fallback(key),
    }


def all_looks_spec() -> dict[str, Any]:
    """Return the complete catalog of all 13 Story Looks."""
    from app.services.overlay_styles import LOOKS

    return {
        "count": len(LOOKS),
        "looks": [single_look_spec(str(item["id"])) for item in LOOKS],
    }


def _hex_rgb(value: str, default: tuple[int, int, int] = (244, 241, 234)) -> tuple[int, int, int]:
    raw = str(value or "").strip().lstrip("#")
    if len(raw) == 6:
        try:
            return (int(raw[0:2], 16), int(raw[2:4], 16), int(raw[4:6], 16))
        except ValueError:
            pass
    return default


def _load_font(size: int):
    from PIL import ImageFont

    candidates = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/liberation-sans/LiberationSans-Bold.ttf",
    )
    for path in candidates:
        if os.path.isfile(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _wrap_lines(text: str, max_chars: int = 18, max_lines: int = 4) -> list[str]:
    words = " ".join(str(text or "").split()).split()
    if not words:
        return []
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) <= max_chars or not current:
            current = candidate
        else:
            lines.append(current)
            current = word
            if len(lines) >= max_lines - 1:
                break
    if current and len(lines) < max_lines:
        lines.append(current)
    return lines[:max_lines]


def render_look_fallback_still(
    output_path,
    look: str = "flat_vector",
    *,
    subject: str = "",
    words: str = "",
    spoken: str = "",
) -> dict[str, Any]:
    """Render a deterministic 1080x1920 look-matched fallback graphic card when all image providers are exhausted."""
    from pathlib import Path
    from PIL import Image, ImageDraw

    from app.services.motion_card import look_motion_preset
    from app.services.overlay_styles import LOOK_OVERLAY_TOKENS, look_label

    look_id = str(look or "flat_vector").strip().lower() or "flat_vector"
    preset = look_motion_preset(look_id)
    tokens = LOOK_OVERLAY_TOKENS.get(look_id) or LOOK_OVERLAY_TOKENS["flat_vector"]
    bg_rgb = _hex_rgb(str(preset.get("bg") or "#F4F1EA"))
    accent_rgb = _hex_rgb(str(tokens.get("border") or "#1F2933"), (31, 41, 51))
    dark_bg = (bg_rgb[0] + bg_rgb[1] + bg_rgb[2]) / 3 < 110
    ink_rgb = (245, 242, 236) if dark_bg else (22, 24, 28)

    width, height = 1080, 1920
    canvas = Image.new("RGB", (width, height), bg_rgb)
    draw = ImageDraw.Draw(canvas)

    if look_id == "y2k_scrapbook":
        # Graph-paper grid + cyber pink & acid lime torn-paper accents + chrome stars + sticker card
        for x in range(0, width, 48):
            draw.line([(x, 0), (x, height)], fill=(224, 219, 210), width=2)
        for y in range(0, height, 48):
            draw.line([(0, y), (width, y)], fill=(224, 219, 210), width=2)
        draw.polygon([(90, 460), (1010, 420), (980, 1460), (70, 1500)], fill=(255, 62, 165), outline=(20, 20, 24))
        draw.polygon([(120, 500), (970, 540), (940, 1420), (100, 1380)], fill=(200, 255, 0), outline=(20, 20, 24))
        draw.rectangle([140, 580, 940, 1340], fill=(255, 255, 255), outline=(20, 20, 24), width=10)
        # 4-point chrome / cyan stars
        for cx, cy, r, fill in ((210, 520, 46, (0, 212, 255)), (880, 1390, 54, (200, 255, 0)), (870, 510, 34, (255, 62, 165))):
            pts = [
                (cx, cy - r), (cx + r // 4, cy - r // 4), (cx + r, cy), (cx + r // 4, cy + r // 4),
                (cx, cy + r), (cx - r // 4, cy + r // 4), (cx - r, cy), (cx - r // 4, cy - r // 4),
            ]
            draw.polygon(pts, fill=fill, outline=(20, 20, 24))
        ink_rgb = (20, 20, 24)
    elif look_id in {"paper_cut", "collage"}:
        draw.rounded_rectangle([96, 480, 984, 1440], radius=36, fill=(224, 215, 200))
        draw.rounded_rectangle([84, 462, 972, 1422], radius=36, fill=(255, 255, 255), outline=accent_rgb, width=8)
        draw.rectangle([140, 530, 916, 562], fill=(59, 110, 156))
        draw.rectangle([140, 1310, 540, 1342], fill=(229, 184, 59))
    elif look_id == "comic":
        draw.rectangle([60, 420, 1020, 1500], fill=(244, 240, 230), outline=(17, 17, 17), width=16)
        draw.polygon([(76, 436), (1004, 436), (1004, 620), (76, 700)], fill=(215, 38, 61))
        draw.polygon([(76, 1320), (1004, 1240), (1004, 1484), (76, 1484)], fill=(29, 78, 137))
    elif look_id == "whiteboard":
        draw.rounded_rectangle([90, 500, 990, 1420], radius=24, fill=(255, 255, 255), outline=(43, 108, 176), width=8)
        draw.line([(160, 1280), (920, 1280)], fill=(197, 48, 48), width=10)
    else:
        card_fill = (32, 42, 56) if dark_bg else (255, 255, 255)
        draw.rounded_rectangle([92, 500, 988, 1420], radius=34, fill=card_fill, outline=accent_rgb, width=8)
        draw.rectangle([160, 590, 340, 612], fill=accent_rgb)

    headline = " ".join(str(words or subject or spoken or look_label(look_id)).split())
    lines = _wrap_lines(headline, max_chars=16, max_lines=4)
    title_font = _load_font(74)
    sub_font = _load_font(34)

    y_cursor = 730
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=title_font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        draw.text(((width - tw) // 2, y_cursor), line, fill=ink_rgb, font=title_font)
        y_cursor += max(88, th + 24)

    tag = f"{look_label(look_id).upper()} · VISUAL CARD"
    tbbox = draw.textbbox((0, 0), tag, font=sub_font)
    draw.text(((width - (tbbox[2] - tbbox[0])) // 2, 1210), tag, fill=accent_rgb, font=sub_font)

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out, format="PNG")
    return {
        "path": str(out),
        "model": "fallback_card",
        "look": look_id,
        "mode": "look_card",
    }
