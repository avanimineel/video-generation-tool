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
    from app.services.knowledge_sync import load_look_overrides

    explicit = os.getenv("STILL_EXHAUSTED_FALLBACK", "").strip().lower()
    if explicit in LAST_RESORT_MODES:
        return explicit
    look_id = str(look or "").strip().lower()
    overrides = load_look_overrides(look_id)
    ov_fb = str(overrides.get("last_resort_fallback") or "").strip().lower()
    if ov_fb in LAST_RESORT_MODES:
        return ov_fb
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


def read_look_one_pager(look_id: str) -> str:
    """Load the on-demand 1-Pager Look Bible Markdown for a single Story Look."""
    from pathlib import Path

    key = str(look_id or "").strip().lower()
    if not key or "/" in key or "\\" in key or ".." in key:
        raise ValueError(f"Invalid look_id: {look_id}")
    custom_dir = os.getenv("LOOK_REFERENCES_DIR", "").strip()
    if custom_dir:
        path = Path(custom_dir) / f"{key}.md"
    else:
        repo_root = Path(__file__).resolve().parents[3]
        path = repo_root / ".agents" / "skills" / "story-looks" / "references" / f"{key}.md"
    if not path.is_file():
        raise ValueError(f"One-pager not found for look_id '{look_id}'.")
    return path.read_text(encoding="utf-8")


def single_look_spec(look_id: str, *, include_one_pager: bool = False) -> dict[str, Any]:
    """Return the complete authoritative specification for one Story Look."""
    from app.services.knowledge_sync import load_director_notes
    from app.services.look_models import look_brief, look_details, look_style, style_dna
    from app.services.motion_card import look_motion_preset
    from app.services.overlay_styles import LOOKS, LOOK_OVERLAY_TOKENS

    key = str(look_id or "").strip().lower()
    look_meta = next((dict(item) for item in LOOKS if item["id"] == key), None)
    if not look_meta:
        raise ValueError(f"Unknown look_id '{look_id}'. Available: {[item['id'] for item in LOOKS]}")
    spec = {
        "id": key,
        "meta": look_meta,
        "card": look_details(key),
        "drawing": look_style(key),
        "style_dna": style_dna(key),
        "director_notes": load_director_notes(key),
        "brief": look_brief(key),
        "motion_preset": look_motion_preset(key),
        "overlay_tokens": dict(LOOK_OVERLAY_TOKENS.get(key) or {}),
        "default_last_resort_fallback": still_exhausted_fallback(key),
        "one_pager_uri": f"pipeline://looks/{key}/one-pager",
    }
    if include_one_pager:
        try:
            spec["one_pager"] = read_look_one_pager(key)
        except Exception:
            spec["one_pager"] = ""
    return spec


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
        "/usr/share/fonts/cantarell/Cantarell-ExtraBold.otf",
        "/usr/share/fonts/cantarell/Cantarell-Bold.otf",
        "/usr/share/fonts/adobe-source-code-pro/SourceCodePro-Black.otf",
        "/usr/share/fonts/adobe-source-code-pro/SourceCodePro-Bold.otf",
        "/usr/share/fonts/google-noto-vf/NotoSans[wght].ttf",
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


def _wrap_lines(text: str, max_chars: int = 16, max_lines: int = 4) -> list[str]:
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


def _draw_four_point_star(draw, cx: int, cy: int, radius: int, fill, outline=(20, 20, 24, 255), shadow=True):
    inner = max(4, int(radius * 0.24))
    pts = [
        (cx, cy - radius), (cx + inner, cy - inner), (cx + radius, cy), (cx + inner, cy + inner),
        (cx, cy + radius), (cx - inner, cy + inner), (cx - radius, cy), (cx - inner, cy - inner),
    ]
    if shadow:
        spts = [(x + 6, y + 8) for x, y in pts]
        draw.polygon(spts, fill=(20, 20, 24, 180))
    draw.polygon(pts, fill=fill, outline=outline)


def _draw_tape_strip(canvas, center: tuple[int, int], angle: float, size: tuple[int, int], fill: tuple[int, int, int, int]):
    from PIL import Image, ImageDraw

    w, h = size
    tape = Image.new("RGBA", (w + 16, h + 16), (0, 0, 0, 0))
    tdraw = ImageDraw.Draw(tape)
    # Subtle serrated zine tape edges
    pts = [(8, 8)]
    for x in range(18, w + 4, 18):
        pts.append((x, 6 if (x // 18) % 2 == 0 else 10))
    pts.append((w + 8, 8))
    pts.append((w + 8, h + 8))
    for x in range(w, 12, -18):
        pts.append((x, h + 10 if (x // 18) % 2 == 0 else h + 6))
    pts.append((8, h + 8))
    tdraw.polygon(pts, fill=fill, outline=(20, 20, 24, 110))
    rotated = tape.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    x0 = int(center[0] - rotated.width / 2)
    y0 = int(center[1] - rotated.height / 2)
    canvas.alpha_composite(rotated, (x0, y0))


def _torn_rect_points(x0: int, y0: int, x1: int, y1: int, jitter: int = 12, step: int = 54) -> list[tuple[int, int]]:
    pts = []
    idx = 0
    for x in range(x0, x1, step):
        pts.append((x, y0 + (jitter if idx % 2 == 0 else -jitter // 2)))
        idx += 1
    for y in range(y0, y1, step):
        pts.append((x1 + (jitter if idx % 2 == 0 else -jitter // 2), y))
        idx += 1
    for x in range(x1, x0, -step):
        pts.append((x, y1 + (jitter if idx % 2 == 0 else -jitter // 2)))
        idx += 1
    for y in range(y1, y0, -step):
        pts.append((x0 + (jitter if idx % 2 == 0 else -jitter // 2), y))
        idx += 1
    return pts


def stylize_stock_for_look(
    photo_path,
    output_path,
    look: str = "y2k_scrapbook",
    *,
    subject: str = "",
    words: str = "",
) -> dict[str, Any]:
    """Composite a real stock photograph into an authentic look-styled 1080x1920 artwork (Y2K scrapbook cutout, collage, or cinematic)."""
    from pathlib import Path
    from PIL import Image, ImageDraw, ImageEnhance, ImageOps

    src = Path(str(photo_path))
    if not src.is_file():
        raise FileNotFoundError(f"Stock photo not found: {src}")
    look_id = str(look or "y2k_scrapbook").strip().lower() or "y2k_scrapbook"
    width, height = 1080, 1920
    photo = Image.open(src).convert("RGB")
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    tilt_sign = -1.0 if (sum(src.name.encode("utf-8")) % 2 == 0) else 1.0

    if look_id == "y2k_scrapbook":
        # Glossy magazine pop on the real photo
        photo = ImageEnhance.Color(photo).enhance(1.18)
        photo = ImageEnhance.Contrast(photo).enhance(1.08)
        canvas = Image.new("RGBA", (width, height), (243, 239, 230, 255))
        draw = ImageDraw.Draw(canvas)

        # Off-white graph-paper grid + subtle halftone corner dots
        for x in range(0, width, 44):
            draw.line([(x, 0), (x, height)], fill=(222, 217, 207, 255), width=2)
        for y in range(0, height, 44):
            draw.line([(0, y), (width, y)], fill=(222, 217, 207, 255), width=2)
        for gx in range(28, width, 26):
            for gy in range(28, 300, 26):
                draw.ellipse([gx - 2, gy - 2, gx + 2, gy + 2], fill=(20, 20, 24, 34))

        # Ripped neon cyber-pink & acid-lime magazine backing scraps
        pink_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        pdraw = ImageDraw.Draw(pink_layer)
        ppts = _torn_rect_points(88, 285, 996, 1595, jitter=16, step=60)
        pdraw.polygon([(x + 16, y + 18) for x, y in ppts], fill=(20, 20, 24, 215))
        pdraw.polygon(ppts, fill=(255, 62, 165, 255), outline=(20, 20, 24, 255))
        canvas.alpha_composite(pink_layer.rotate(-3.8 * tilt_sign, resample=Image.Resampling.BICUBIC))

        lime_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        ldraw = ImageDraw.Draw(lime_layer)
        lpts = _torn_rect_points(112, 335, 976, 1545, jitter=14, step=56)
        ldraw.polygon([(x + 14, y + 16) for x, y in lpts], fill=(20, 20, 24, 195))
        ldraw.polygon(lpts, fill=(200, 255, 0, 255), outline=(20, 20, 24, 255))
        canvas.alpha_composite(lime_layer.rotate(2.8 * tilt_sign, resample=Image.Resampling.BICUBIC))

        # Real photo as thick white die-cut sticker card with offset shadow
        pw, ph = 816, 1140
        fitted = ImageOps.fit(photo, (pw, ph), method=Image.Resampling.LANCZOS)
        pad = 24
        card = Image.new("RGBA", (pw + pad * 2 + 24, ph + pad * 2 + 28), (0, 0, 0, 0))
        cdraw = ImageDraw.Draw(card)
        # Hard graphic zine drop shadow
        cdraw.rounded_rectangle([18, 22, pw + pad * 2 + 18, ph + pad * 2 + 22], radius=16, fill=(20, 20, 24, 230))
        # Thick white die-cut sticker border
        cdraw.rounded_rectangle([4, 4, pw + pad * 2 + 4, ph + pad * 2 + 4], radius=16, fill=(255, 255, 255, 255), outline=(20, 20, 24, 255), width=5)
        card.paste(fitted, (pad + 4, pad + 4))
        tilted_card = card.rotate(2.2 * tilt_sign, resample=Image.Resampling.BICUBIC, expand=True)
        cx0 = (width - tilted_card.width) // 2
        cy0 = (height - tilted_card.height) // 2 - 20
        canvas.alpha_composite(tilted_card, (cx0, cy0))

        # Translucent chrome/cyan & pink masking tape strips over corners
        _draw_tape_strip(canvas, (210, 355), -28 * tilt_sign, (230, 62), (217, 222, 232, 205))
        _draw_tape_strip(canvas, (875, 1485), -24 * tilt_sign, (230, 62), (255, 62, 165, 175))
        _draw_tape_strip(canvas, (860, 360), 26 * tilt_sign, (190, 54), (0, 212, 255, 165))

        # 4-point chrome / lime / cyber-pink Y2K star stickers + cyan marker accent
        top_draw = ImageDraw.Draw(canvas)
        _draw_four_point_star(top_draw, 905, 480, 64, (200, 255, 0, 255))
        _draw_four_point_star(top_draw, 165, 1440, 56, (255, 62, 165, 255))
        _draw_four_point_star(top_draw, 835, 565, 34, (0, 212, 255, 255))
        _draw_four_point_star(top_draw, 195, 520, 38, (217, 222, 232, 255))

        canvas.convert("RGB").save(out, format="PNG")
    elif look_id == "collage":
        canvas = Image.new("RGBA", (width, height), (239, 230, 214, 255))
        fitted = ImageOps.fit(photo, (840, 1180), method=Image.Resampling.LANCZOS)
        pad = 28
        card = Image.new("RGBA", (840 + pad * 2 + 20, 1180 + pad * 2 + 20), (0, 0, 0, 0))
        cdraw = ImageDraw.Draw(card)
        cdraw.rectangle([16, 18, 840 + pad * 2 + 16, 1180 + pad * 2 + 18], fill=(42, 38, 34, 115))
        cdraw.rectangle([4, 4, 840 + pad * 2 + 4, 1180 + pad * 2 + 4], fill=(255, 255, 255, 255))
        card.paste(fitted, (pad + 4, pad + 4))
        tilted = card.rotate(2.0 * tilt_sign, resample=Image.Resampling.BICUBIC, expand=True)
        canvas.alpha_composite(tilted, ((width - tilted.width) // 2, (height - tilted.height) // 2))
        _draw_tape_strip(canvas, (220, 340), -25 * tilt_sign, (220, 58), (232, 215, 168, 210))
        _draw_tape_strip(canvas, (860, 1540), -22 * tilt_sign, (220, 58), (232, 215, 168, 210))
        canvas.convert("RGB").save(out, format="PNG")
    elif look_id == "cinematic":
        fitted = ImageOps.fit(photo, (width, height), method=Image.Resampling.LANCZOS)
        fitted = ImageEnhance.Contrast(fitted).enhance(1.12)
        fitted = ImageEnhance.Color(fitted).enhance(0.95)
        fitted.save(out, format="PNG")
    else:
        ImageOps.fit(photo, (width, height), method=Image.Resampling.LANCZOS).save(out, format="PNG")

    return {
        "path": str(out),
        "look": look_id,
        "mode": "stock_styled",
        "source_photo": str(src),
    }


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
    canvas = Image.new("RGBA", (width, height), (*bg_rgb, 255))
    draw = ImageDraw.Draw(canvas)

    if look_id == "y2k_scrapbook":
        for x in range(0, width, 44):
            draw.line([(x, 0), (x, height)], fill=(222, 217, 207, 255), width=2)
        for y in range(0, height, 44):
            draw.line([(0, y), (width, y)], fill=(222, 217, 207, 255), width=2)
        ppts = _torn_rect_points(84, 410, 996, 1510, jitter=16, step=64)
        draw.polygon([(x + 14, y + 16) for x, y in ppts], fill=(20, 20, 24, 220))
        draw.polygon(ppts, fill=(255, 62, 165, 255), outline=(20, 20, 24, 255))
        lpts = _torn_rect_points(112, 455, 968, 1465, jitter=14, step=60)
        draw.polygon(lpts, fill=(200, 255, 0, 255), outline=(20, 20, 24, 255))
        draw.rounded_rectangle([146, 540, 938, 1380], radius=16, fill=(255, 255, 255, 255), outline=(20, 20, 24, 255), width=6)
        _draw_tape_strip(canvas, (220, 520), -26, (210, 56), (217, 222, 232, 210))
        _draw_tape_strip(canvas, (860, 1385), -22, (210, 56), (0, 212, 255, 175))
        draw = ImageDraw.Draw(canvas)
        _draw_four_point_star(draw, 890, 525, 58, (0, 212, 255, 255))
        _draw_four_point_star(draw, 185, 1375, 54, (255, 62, 165, 255))
        _draw_four_point_star(draw, 840, 1280, 36, (200, 255, 0, 255))
        ink_rgb = (20, 20, 24)
    elif look_id in {"paper_cut", "collage"}:
        draw.rounded_rectangle([96, 480, 984, 1440], radius=36, fill=(224, 215, 200, 255))
        draw.rounded_rectangle([84, 462, 972, 1422], radius=36, fill=(255, 255, 255, 255), outline=(*accent_rgb, 255), width=8)
        draw.rectangle([140, 530, 916, 562], fill=(59, 110, 156, 255))
        draw.rectangle([140, 1310, 540, 1342], fill=(229, 184, 59, 255))
    elif look_id == "comic":
        draw.rectangle([60, 420, 1020, 1500], fill=(244, 240, 230, 255), outline=(17, 17, 17, 255), width=16)
        draw.polygon([(76, 436), (1004, 436), (1004, 620), (76, 700)], fill=(215, 38, 61, 255))
        draw.polygon([(76, 1320), (1004, 1240), (1004, 1484), (76, 1484)], fill=(29, 78, 137, 255))
    elif look_id == "whiteboard":
        draw.rounded_rectangle([90, 500, 990, 1420], radius=24, fill=(255, 255, 255, 255), outline=(43, 108, 176, 255), width=8)
        draw.line([(160, 1280), (920, 1280)], fill=(197, 48, 48, 255), width=10)
    else:
        card_fill = (32, 42, 56, 255) if dark_bg else (255, 255, 255, 255)
        draw.rounded_rectangle([92, 500, 988, 1420], radius=34, fill=card_fill, outline=(*accent_rgb, 255), width=8)
        draw.rectangle([160, 590, 340, 612], fill=(*accent_rgb, 255))

    headline = " ".join(str(words or subject or spoken or look_label(look_id)).split()).upper() if look_id == "y2k_scrapbook" else " ".join(str(words or subject or spoken or look_label(look_id)).split())
    lines = _wrap_lines(headline, max_chars=14, max_lines=4)
    title_font = _load_font(84)
    sub_font = _load_font(34)

    total_h = len(lines) * 108
    y_cursor = max(620, 940 - total_h // 2)
    for idx, line in enumerate(lines):
        bbox = draw.textbbox((0, 0), line, font=title_font)
        tw = bbox[2] - bbox[0]
        x_pos = (width - tw) // 2
        if look_id == "y2k_scrapbook":
            # Highlighter ransom-strip behind alternating lines
            pill_bg = (200, 255, 0, 255) if idx % 2 == 0 else (0, 212, 255, 235)
            draw.rectangle([x_pos - 22, y_cursor - 6, x_pos + tw + 22, y_cursor + 92], fill=pill_bg, outline=(20, 20, 24, 255), width=4)
        draw.text((x_pos, y_cursor), line, fill=(*ink_rgb, 255), font=title_font)
        y_cursor += 112

    tag = f"{look_label(look_id).upper()} · VISUAL CARD"
    tbbox = draw.textbbox((0, 0), tag, font=sub_font)
    draw.text(((width - (tbbox[2] - tbbox[0])) // 2, 1265), tag, fill=(*accent_rgb, 255), font=sub_font)

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out, format="PNG")
    return {
        "path": str(out),
        "model": "fallback_card",
        "look": look_id,
        "mode": "look_card",
    }
