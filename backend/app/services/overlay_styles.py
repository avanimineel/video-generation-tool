"""Overlay choices asked after captions, matched to the project domain."""
from __future__ import annotations

from pathlib import Path
from typing import Dict, Iterable, List

from app.services.project_manager import project_domain

# Paper-cut overlay sits in the top section and leaves the speaker visible.
PAPER_OVERLAY_TOP = 0.04
PAPER_OVERLAY_HEIGHT = 0.22
PAPER_OVERLAY_WIDTH = 0.88


def paper_overlay_box(head_band=None) -> dict:
    """Top section when it clears the head. A lower section when the head sits high."""
    width = PAPER_OVERLAY_WIDTH
    if not head_band:
        return {"top": PAPER_OVERLAY_TOP, "height": PAPER_OVERLAY_HEIGHT, "width": width, "section": "top"}
    head_top, head_bottom = float(head_band[0]), float(head_band[1])
    if head_top >= 0.28:
        height = max(0.16, min(PAPER_OVERLAY_HEIGHT, head_top - 0.08))
        return {"top": PAPER_OVERLAY_TOP, "height": round(height, 3), "width": width, "section": "top"}
    top = min(0.62, max(head_bottom + 0.03, 0.50))
    height = max(0.16, 0.76 - top)
    return {"top": round(top, 3), "height": round(height, 3), "width": width, "section": "lower"}

# One reusable move. A punch or a word arrives on an ease-out, then holds.
# Paper craft steps instead of sliding. 30 fps is the composition rate.
MOTION_FPS = 30
PUNCH_FRAMES = 12
PUNCH_SCALE = 1.12
TYPE_FRAMES = 8
TYPE_SCALE = 1.08
PAPER_STEP_FPS = 12


def motion_seconds(frames: int) -> float:
    return round(frames / MOTION_FPS, 3)


def ease_out(progress: float) -> float:
    progress = max(0.0, min(1.0, float(progress)))
    return 1 - (1 - progress) ** 3


OVERLAYS: List[Dict[str, object]] = [
    {
        "id": "kinetic_captions",
        "label": "Hormozi-style kinetic captions",
        "detail": "Spoken words pop in one at a time. The active word is highlighted in yellow and bounces.",
        "recommended": ("general", "finance", "business", "fitness", "sports", "education", "real_estate"),
    },
    {
        "id": "punch_in",
        "label": "Punch-in zooms",
        "detail": "The frame eases out from 1.0x to 1.12x in 12 frames, then holds, on a pitch or a number.",
        "recommended": ("general", "finance", "business", "fitness", "sports", "real_estate", "medical", "education"),
    },
    {
        "id": "data_callouts",
        "label": "Charts and price callouts",
        "detail": "A spoken number, percent, price, or discount becomes a counter or a simple chart.",
        "recommended": ("finance", "business", "real_estate", "medical", "education", "sports", "legal"),
    },
    {
        "id": "location_maps",
        "label": "Location fly-ins",
        "detail": "A named city, store, or origin is shown as a map or an aerial view.",
        "recommended": ("real_estate", "sports", "business"),
    },
    {
        "id": "sfx",
        "label": "Sound design",
        "detail": "A short pop or whoosh plays when a title, zoom, or callout appears.",
        "recommended": ("general", "finance", "business", "fitness", "sports", "real_estate"),
    },
    {
        "id": "product_swap",
        "label": "Product-in-hand",
        "detail": "When a product is named, the picture looks for a hand or person holding that product.",
        "recommended": ("business", "fitness"),
    },
    {
        "id": "camera",
        "label": "Camera effect",
        "detail": "A viewfinder frame and focus marks sit on the picture, like a second camera.",
        "recommended": ("general", "business", "fitness", "sports", "real_estate", "education"),
    },
    {
        "id": "confetti",
        "label": "Confetti and glitter",
        "detail": "Short bursts of confetti and glitter on a win, a launch, or a result.",
        "recommended": ("general", "business", "fitness", "sports"),
    },
    {
        "id": "paper",
        "label": "Crumpled paper",
        "detail": "A paper texture and crease lines, for a document, report, or letter.",
        "recommended": ("general", "finance", "education", "legal", "business"),
    },
    {
        "id": "fog",
        "label": "Fog and smoke",
        "detail": "A soft fog bank rises through the lower half of the frame.",
        "recommended": ("general", "fitness", "sports"),
    },
    {
        "id": "film",
        "label": "Film",
        "detail": "Letterbox bars and light grain, like a filmed reel.",
        "recommended": ("general", "education", "business", "real_estate", "legal", "medical"),
    },
    {
        "id": "streaming",
        "label": "Streaming",
        "detail": "A live frame and a lower bar, like a stream or a webinar.",
        "recommended": ("general", "business", "education", "fitness", "sports"),
    },
    {
        "id": "glitch",
        "label": "Glitch",
        "detail": "Short horizontal tears and color shifts on a digital or high-energy line.",
        "recommended": ("general", "business", "fitness", "sports"),
    },
    {
        "id": "storm",
        "label": "Lightning and rain",
        "detail": "Rain streaks and a brief lightning flash for a dramatic line.",
        "recommended": ("general", "fitness", "sports"),
    },
    {
        "id": "light_leak",
        "label": "Light leak",
        "detail": "A warm flare leaks in from the corner of the frame.",
        "recommended": ("general", "business", "real_estate", "education", "fitness"),
    },
    {
        "id": "space",
        "label": "Space",
        "detail": "A dark sky and stars, for a big idea, a future, or a science line.",
        "recommended": ("general", "education", "business"),
    },
    {
        "id": "flat_vector",
        "label": "Flat vector",
        "detail": "Flat shapes for one spoken idea. The shapes do not cover another picture.",
        "recommended": ("general", "finance", "education", "business", "medical"),
    },
    {
        "id": "scrapbook",
        "label": "Scrapbook explainer",
        "detail": "Tape, a photo card, and paper scraps, like a scrapbook explainer.",
        "recommended": ("general", "education", "real_estate", "business", "fitness"),
    },
    {
        "id": "flat_infographic",
        "label": "Editorial flat infographic",
        "detail": "A flat card with bars and a marker, as an animated infographic cutaway.",
        "recommended": ("general", "finance", "education", "business", "medical", "legal", "sports"),
    },
    {
        "id": "paper_craft",
        "label": "Cutout paper-craft",
        "detail": "Layered paper shapes with a shadow, like a handmade paper cutout.",
        "recommended": ("general", "education", "real_estate", "business", "fitness"),
    },
    {
        "id": "paper_purple",
        "label": "Paper purple",
        "detail": "Animated paper boards from the spoken line: a title card, a cover, a typed line, one paper mark, a gauge, two bars, or a pill.",
        "recommended": ("general", "education", "business", "medical", "finance", "fitness"),
    },
    {"id": "flat_cartoon", "label": "Flat vector", "detail": "Clean cartoon shapes drawn from the story line.", "recommended": ("general", "medical", "education", "business")},
    {"id": "whiteboard_scene", "label": "Whiteboard", "detail": "Marker drawings on a white board, from the story line.", "recommended": ("education", "business", "general")},
    {"id": "stock_scene", "label": "Stock documentary", "detail": "A real photo or clip that matches the story line.", "recommended": ("general", "finance", "real_estate", "sports")},
    {"id": "clay_scene", "label": "3D clay", "detail": "Soft clay characters drawn from the story line.", "recommended": ("general", "education", "fitness")},
    {"id": "anime_scene", "label": "Anime", "detail": "Cel-shaded characters drawn from the story line.", "recommended": ("general", "education")},
    {"id": "comic_scene", "label": "Comic", "detail": "Inked comic panels drawn from the story line.", "recommended": ("general", "sports", "education")},
    {"id": "collage_scene", "label": "Collage", "detail": "Cut photos and paper scraps arranged from the story line.", "recommended": ("general", "education", "real_estate")},
    {"id": "infographic_scene", "label": "Infographic", "detail": "Icons and labeled diagrams drawn from the story line.", "recommended": ("finance", "business", "education", "medical")},
    {"id": "cinematic_scene", "label": "Cinematic", "detail": "Photoreal scenes with film light, drawn from the story line.", "recommended": ("general", "business", "real_estate")},
    {"id": "watercolor_scene", "label": "Watercolor", "detail": "Soft painted scenes drawn from the story line.", "recommended": ("general", "education")},
]

LOOK_ORDER = (
    "camera",
    "confetti",
    "paper",
    "fog",
    "film",
    "streaming",
    "glitch",
    "storm",
    "light_leak",
    "space",
    "flat_vector",
    "scrapbook",
    "flat_infographic",
    "paper_craft",
    "paper_purple",
)

_BY_ID = {str(item["id"]): item for item in OVERLAYS}

GATED_STRATEGIES = {
    "kinetic_captions": {"KINETIC_TYPOGRAPHY", "MIXED_TYPOGRAPHY_TITLE"},
    "data_callouts": {"STAT_COUNTER", "CHART", "DATA_VISUALIZATION"},
    "location_maps": {"MAP"},
    "punch_in": {"SOURCE_VIDEO_REFRAME"},
    "product_swap": {"GENERATED_VISUAL"},
}


def known_ids() -> List[str]:
    return [str(item["id"]) for item in OVERLAYS]


def normalize_styles(values: Iterable[str] | None) -> List[str]:
    chosen = []
    for value in values or []:
        key = str(value or "").strip().casefold().replace(" ", "_").replace("-", "_")
        if key in _BY_ID and key not in chosen:
            chosen.append(key)
    return chosen


def styles_for_domain(domain: str | None) -> List[dict]:
    name = project_domain(domain)
    rows = []
    for item in OVERLAYS:
        recommended = name in item["recommended"]
        rows.append({
            "id": item["id"],
            "label": item["label"],
            "detail": item["detail"],
            "recommended": recommended,
        })
    return rows


def recommended_ids(domain: str | None) -> List[str]:
    return [row["id"] for row in styles_for_domain(domain) if row["recommended"]]


# Twelve looks. Each picture look draws the story line, then moves. Kinetic captions keep the spoken words.
LOOKS: List[Dict[str, object]] = [
    {"id": "paper_cut", "label": "Paper cut", "detail": "The story line eases on as paper, then holds. The words stay what was said.", "primary": "paper_purple", "styles": ["paper_purple", "sfx"], "club": "picture", "motion": "both", "source": "generate"},
    {"id": "flat_vector", "label": "Flat vector", "detail": "The story line is drawn as clean cartoon shapes, then moved.", "primary": "flat_cartoon", "styles": ["flat_cartoon", "sfx"], "club": "picture", "motion": "both", "source": "generate"},
    {"id": "kinetic", "label": "Kinetic captions", "detail": "The spoken word eases out over 8 frames, then holds. A number eases to 1.12x in 12 frames and holds.", "primary": "kinetic_captions", "styles": ["kinetic_captions", "punch_in", "sfx"], "club": "type", "motion": "both", "source": "type"},
    {"id": "whiteboard", "label": "Whiteboard", "detail": "The story line is drawn as marker pictures on a white board, then moved.", "primary": "whiteboard_scene", "styles": ["whiteboard_scene", "sfx"], "club": "picture", "motion": "both", "source": "generate"},
    {"id": "stock", "label": "Stock documentary", "detail": "The story line finds a real photo or clip, Pexels then Pixabay then Wikimedia, then moves it.", "primary": "stock_scene", "styles": ["stock_scene", "sfx"], "club": "picture", "motion": "both", "source": "stock"},
    {"id": "clay", "label": "3D clay", "detail": "The story line is drawn as soft clay characters, then moved.", "primary": "clay_scene", "styles": ["clay_scene", "sfx"], "club": "picture", "motion": "both", "source": "generate"},
    {"id": "anime", "label": "Anime", "detail": "The story line is drawn as cel-shaded characters, then moved.", "primary": "anime_scene", "styles": ["anime_scene", "sfx"], "club": "picture", "motion": "both", "source": "generate"},
    {"id": "comic", "label": "Comic", "detail": "The story line is drawn as inked comic panels, then moved.", "primary": "comic_scene", "styles": ["comic_scene", "sfx"], "club": "picture", "motion": "both", "source": "generate"},
    {"id": "collage", "label": "Collage", "detail": "The story line is arranged as cut photos and paper scraps, then moved.", "primary": "collage_scene", "styles": ["collage_scene", "sfx"], "club": "picture", "motion": "both", "source": "generate"},
    {"id": "infographic", "label": "Infographic", "detail": "The story line is drawn as icons and labeled diagrams, then moved.", "primary": "infographic_scene", "styles": ["infographic_scene", "sfx"], "club": "picture", "motion": "both", "source": "generate"},
    {"id": "cinematic", "label": "Cinematic", "detail": "The story line is drawn as a photoreal scene with film light, then moved.", "primary": "cinematic_scene", "styles": ["cinematic_scene", "sfx"], "club": "picture", "motion": "both", "source": "generate"},
    {"id": "watercolor", "label": "Watercolor", "detail": "The story line is painted as a soft watercolor scene, then moved.", "primary": "watercolor_scene", "styles": ["watercolor_scene", "sfx"], "club": "picture", "motion": "both", "source": "generate"},
]


def look_source(look_id: str) -> str:
    """generate, stock, or type. An unknown look has none."""
    look = _LOOK_BY_ID.get(str(look_id or "").strip())
    return str((look or {}).get("source") or "")


def picture_look(look_id: str) -> bool:
    """A picture look draws or finds a still for the story line."""
    return look_source(look_id) in {"generate", "stock"}


def look_primary(look_id: str) -> str:
    """The overlay id stored when this look is chosen."""
    look = _LOOK_BY_ID.get(str(look_id or "").strip())
    return str((look or {}).get("primary") or "")


def look_overlay_ids() -> set:
    """Picture-look overlay ids. A retry takes these off before the new scenes go on."""
    return {str(item["primary"]) for item in LOOKS if str(item.get("source") or "") in {"generate", "stock"}}


def generated_look_primaries() -> set:
    """Looks that draw the story line. Illustration stock stays off those videos."""
    return {str(item["primary"]) for item in LOOKS if str(item.get("source") or "") == "generate"}

# One finish. A frame is a still. A hit is one short move. Neither is repeated on every caption.
FINISHES: List[Dict[str, object]] = [
    {"id": "film", "label": "Film letterbox", "detail": "Still bars and light grain across the video.", "style": "film", "kind": "frame", "motion": "still"},
    {"id": "camera", "label": "Camera viewfinder", "detail": "Still focus marks around the speaker.", "style": "camera", "kind": "frame", "motion": "still"},
    {"id": "streaming", "label": "Live frame", "detail": "A still border and a lower bar, once on the video.", "style": "streaming", "kind": "frame", "motion": "still"},
    {"id": "confetti", "label": "Confetti", "detail": "One short burst on a win.", "style": "confetti", "kind": "hit", "motion": "move"},
    {"id": "storm", "label": "Rain and lightning", "detail": "One short burst on a weather line.", "style": "storm", "kind": "hit", "motion": "move"},
    {"id": "glitch", "label": "Glitch", "detail": "One short tear on a digital line.", "style": "glitch", "kind": "hit", "motion": "move"},
    {"id": "light_leak", "label": "Light leak", "detail": "One warm flare, then it holds.", "style": "light_leak", "kind": "hit", "motion": "still"},
]

_LOOK_BY_ID = {str(item["id"]): item for item in LOOKS}
_FINISH_BY_ID = {str(item["id"]): item for item in FINISHES}


def looks_for_domain(domain: str | None) -> List[dict]:
    recommended = set(recommended_ids(domain))
    rows = []
    for item in LOOKS:
        primary = str(item["primary"])
        rows.append({
            "id": item["id"],
            "label": item["label"],
            "detail": item["detail"],
            "primary": primary,
            "styles": package_styles(str(item["id"]), "", domain),
            "fits": primary in recommended,
            "club": item.get("club") or "picture",
            "motion": item.get("motion") or "both",
            "source": item.get("source") or "generate",
        })
    return rows


def finishes_for_domain(domain: str | None) -> List[dict]:
    recommended = set(recommended_ids(domain))
    return [
        {
            "id": item["id"],
            "label": item["label"],
            "detail": item["detail"],
            "style": item["style"],
            "kind": item["kind"],
            "motion": item.get("motion") or "still",
            "fits": str(item["style"]) in recommended,
        }
        for item in FINISHES
    ]


def default_look(domain: str | None) -> str:
    for row in looks_for_domain(domain):
        if row["fits"]:
            return str(row["id"])
    return "kinetic"


def look_label(look_id: str) -> str:
    """The Choose look name for this look id."""
    look = _LOOK_BY_ID.get(str(look_id or "").strip())
    return str((look or {}).get("label") or "")


def look_from_styles(styles: Iterable[str] | None) -> str:
    chosen = set(normalize_styles(styles))
    for item in LOOKS:
        if str(item["primary"]) in chosen:
            return str(item["id"])
    if "kinetic_captions" in chosen:
        return "kinetic"
    return ""


def finish_from_styles(styles: Iterable[str] | None, look_id: str = "") -> str:
    chosen = set(normalize_styles(styles))
    package = set()
    look = _LOOK_BY_ID.get(look_id or look_from_styles(styles))
    if look:
        package = set(look["styles"])
    for item in FINISHES:
        style = str(item["style"])
        if style in chosen and style not in package:
            return str(item["id"])
    return ""


def package_styles(look_id: str, finish_id: str = "", domain: str | None = None) -> List[str]:
    """One look, and at most one finish. The result is the overlay list the pipeline already understands."""
    look = _LOOK_BY_ID.get(str(look_id or "").strip())
    if look is None:
        look = _LOOK_BY_ID[default_look(domain)]
    styles = [str(item) for item in look["styles"]]
    finish = _FINISH_BY_ID.get(str(finish_id or "").strip())
    if finish and str(finish["style"]) not in styles:
        styles.append(str(finish["style"]))
    return normalize_styles(styles)


def creator_preset_path(domain: str, root=None):
    from pathlib import Path
    from app.core.config import settings
    from app.services.project_manager import project_domain
    base = Path(root) if root is not None else Path(settings.projects_dir) / "creator_presets"
    return base / f"{project_domain(domain)}.json"


def load_creator_preset(domain: str, root=None) -> dict:
    path = creator_preset_path(domain, root)
    if not path.is_file():
        return {}
    try:
        import json
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    styles = normalize_styles(data.get("styles"))
    color = str(data.get("caption_highlight_color") or "#F5E642")
    try:
        zoom = float(data.get("punch_scale") or PUNCH_SCALE)
    except (TypeError, ValueError):
        zoom = PUNCH_SCALE
    return {
        "styles": styles,
        "caption_highlight_color": color if color.startswith("#") and len(color) in (4, 7) else "#F5E642",
        "punch_scale": min(PUNCH_SCALE, max(1.05, zoom)),
    }


def save_creator_preset(state, root=None) -> None:
    """Remember this video's overlay set for the next video in the same domain."""
    import json
    settings = getattr(state, "settings", None)
    if not settings or not getattr(settings, "overlay_choice_made", False):
        return
    styles = normalize_styles(getattr(settings, "overlay_styles", None))
    if not styles:
        return
    payload = load_creator_preset(getattr(settings, "domain_profile", None), root)
    payload.update({
        "styles": styles,
        "caption_highlight_color": getattr(settings, "caption_highlight_color", None) or payload.get("caption_highlight_color") or "#F5E642",
        "punch_scale": getattr(settings, "punch_scale", None) or payload.get("punch_scale") or PUNCH_SCALE,
    })
    path = creator_preset_path(getattr(settings, "domain_profile", None), root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2))


def selection_from_state(state) -> tuple:
    settings = getattr(state, "settings", None)
    made = bool(getattr(settings, "overlay_choice_made", False))
    chosen = normalize_styles(getattr(settings, "overlay_styles", None))
    note = str(getattr(settings, "overlay_product_note", "") or "").strip()
    return made, chosen, note


def instruction(chosen: List[str], note: str = "") -> str:
    if not chosen:
        return (
            "The editor turned off the optional overlays. Keep the speaker, and use stock only for a concrete visible action. "
            "Do not add kinetic titles, punch-in zooms, charts, maps, or product-in-hand shots."
        )
    lines = ["The editor chose these overlays. Use a chosen overlay when the spoken line calls for it:"]
    for key in chosen:
        item = _BY_ID[key]
        lines.append(f"- {item['label']}: {item['detail']}")
    if "location_maps" in chosen:
        lines.append("For a named place, request STOCK_IMAGE with a retrieval query such as 'aerial map of <place>'.")
    if "data_callouts" in chosen:
        lines.append("For a spoken number, price, percent, or discount, use STAT_COUNTER or CHART with the exact spoken figure.")
    if "kinetic_captions" not in chosen:
        lines.append("Do not add KINETIC_TYPOGRAPHY titles. The caption track already carries the words.")
    if "product_swap" in chosen:
        product = note or "the named product"
        lines.append(f"When a product is named, search stock for a hand holding {product}. Do not invent a brand screen.")
    looks = [key for key in LOOK_ORDER if key in chosen and key != "paper_purple" and key not in _RETIRED]
    if looks:
        names = ", ".join(str(_BY_ID[key]["label"]) for key in looks)
        lines.append(f"Picture looks already placed on the timeline: {names}. Do not search stock for those textures.")
    lines.append("Leave out any overlay type that was not chosen.")
    return "\n".join(lines)


def constrain_decisions(decisions, chosen: List[str], choice_made: bool):
    """Drop overlay treatments the editor did not choose. Stock illustration stays."""
    if not choice_made:
        return decisions
    allowed = set()
    for key in chosen:
        allowed.update(GATED_STRATEGIES.get(key, set()))
    gated = set().union(*GATED_STRATEGIES.values())
    for decision in decisions:
        strategy = getattr(decision, "strategy", "")
        picture_looks = generated_look_primaries()
        if picture_looks.intersection(chosen) and strategy in ("BROLL_VIDEO", "STOCK_IMAGE"):
            role = str(getattr(decision, "visual_role", "") or "illustration")
            if role not in ("identity", "evidence"):
                from app.services.paper_cut_motion import PAPER_CUT_LINE
                decision.intervene = False
                decision.strategy = "NO_INTERVENTION"
                decision.rationale = PAPER_CUT_LINE if "paper_purple" in chosen else "The chosen look draws this line. A second picture is not added."
                continue
        if strategy == "MAP" and "location_maps" in chosen:
            place = (getattr(decision, "anchor_phrase", "") or getattr(decision, "display_text", "") or "the named place").strip()
            decision.strategy = "STOCK_IMAGE"
            decision.intent = "LOCATE"
            asset = decision.asset
            asset.retrieval_query = asset.retrieval_query or f"aerial map of {place}"
            if not asset.alternate_queries:
                asset.alternate_queries = [f"{place} city map", "street map close up"]
            asset.desired_visual_description = asset.desired_visual_description or f"A clear map or aerial view of {place}."
            continue
        if strategy == "GENERATED_VISUAL" and "product_swap" in chosen:
            decision.strategy = "STOCK_IMAGE"
            asset = decision.asset
            asset.retrieval_query = asset.retrieval_query or "hand holding product close up"
            continue
        if strategy in gated and strategy not in allowed:
            decision.intervene = False
            decision.strategy = "NO_INTERVENTION"
            decision.rationale = "This overlay was not selected for this video."
    return decisions


def apply_kinetic_captions(state, chosen: List[str], choice_made: bool) -> None:
    if not choice_made or "kinetic_captions" not in chosen:
        return
    for caption in getattr(state, "captions", []) or []:
        style = caption.style
        style.has_highlight = True
        style.highlight_bounce = True
        style.highlight_active_color = "#F5E642"
        style.highlight_scale = TYPE_SCALE
        style.font_weight = "900"
        style.animation_type = "pop"


def apply_paper_purple_captions(state, chosen: List[str], choice_made: bool) -> int:
    """Ink the spoken words on a torn cream strip. The words and their times stay as transcribed."""
    if not choice_made or "paper_purple" not in chosen:
        return 0
    changed = 0
    for caption in getattr(state, "captions", []) or []:
        style = getattr(caption, "style", None)
        if style is None:
            continue
        style.font_family = "Special Elite"
        style.font_weight = "400"
        style.text_color = "#1E1E1E"
        style.highlight_active_color = "#3B6E9C"
        style.highlight_past_color = "#1E1E1E"
        style.highlight_future_color = "#A39E93"
        style.has_highlight = True
        style.highlight_bounce = False
        style.highlight_scale = 1.0
        style.animation_type = "none"
        style.has_background = True
        style.background_color = "#FFFFFF"
        style.background_opacity = 1.0
        style.corner_radius = 2
        style.padding_x = 22
        style.padding_y = 14
        style.outline_width = 0
        style.has_shadow = False
        style.shadow_blur = 0
        style.is_uppercase = False
        style.max_lines = 2
        style.contrast_block_mode = "paper_purple"
        style.letter_spacing = 0.2
        changed += 1
    return changed


def add_punch_ins(state, graphics, chosen: List[str], choice_made: bool):
    if not choice_made or "punch_in" not in chosen:
        return graphics
    from app.core.models import MotionGraphicItem
    added = 0
    for caption in getattr(state, "captions", []) or []:
        if added >= 3:
            break
        text = f"{caption.translated_text or ''} {caption.text or ''}"
        if not any(character.isdigit() for character in text) and float(caption.start or 0) > 12:
            continue
        start = float(caption.start or 0)
        end = min(float(caption.end or start), start + 1.6)
        if end - start < motion_seconds(PUNCH_FRAMES):
            continue
        if any(g.template_id == "source_reframe" and g.start < end and g.end > start for g in graphics):
            continue
        graphics.append(MotionGraphicItem(
            id=f"punch_{added}_{int(start * 100)}",
            start=start,
            end=round(end, 2),
            template_id="source_reframe",
            title="Punch-in",
            parameters={
                "editorial_generated": True,
                "retention_camera": True,
                "start_scale": 1.0,
                "end_scale": PUNCH_SCALE,
                "motion_curve": "ease_out",
                "motion_frames": PUNCH_FRAMES,
                "focus_x": 0.5,
                "focus_y": 0.35,
            },
        ))
        added += 1
    return graphics


def mark_sound_hits(graphics, chosen: List[str], choice_made: bool) -> None:
    if not choice_made or "sfx" not in chosen:
        return
    for graphic in graphics:
        if graphic.template_id == "kinetic_typography" and not graphic.parameters.get("title_style"):
            graphic.parameters["title_style"] = "bold_pop"


# These paint one fixed chart. They stay drawable for an old video, and they are not placed again.
_RETIRED = {"flat_vector", "scrapbook", "flat_infographic", "paper_craft", "space", "fog", "paper"}
_PICTURE_LOOKS: set = set()
_OCCUPIED = {"look_effect", "youtube_insert", "split_screen_vertical"}


def _occupied(graphics) -> list:
    """Times already holding a picture. A second layer must not cover these."""
    spans = []
    for graphic in graphics or []:
        if getattr(graphic, "template_id", "") not in _OCCUPIED:
            continue
        start = float(getattr(graphic, "start", 0) or 0)
        end = float(getattr(graphic, "end", start) or start)
        if end > start:
            spans.append((start, end))
    spans.sort()
    return spans


def _hits(start: float, end: float, spans: list) -> bool:
    return any(min(end, stop) - max(start, begin) > 0.05 for begin, stop in spans)


def _open_span(duration: float, spans: list, length: float, earliest: float = 0.4):
    """The first gap long enough for one layer. Nothing is placed on top of another."""
    cursor = earliest
    limit = max(duration - 0.15, earliest)
    for begin, stop in spans:
        if begin - cursor >= length:
            return cursor, min(cursor + length, begin)
        cursor = max(cursor, stop)
    if limit - cursor >= length:
        return cursor, cursor + length
    return None


def _speech_window(captions, spans, length: float = 2.2):
    """One spoken stretch with no picture on it. A finish sits here, or it is left out."""
    for caption in captions or []:
        start = float(getattr(caption, "start", 0) or 0)
        spoken = float(getattr(caption, "end", start) or start)
        end = min(max(spoken, start + 1.0), start + length)
        if end - start < 0.8 or _hits(start, end, spans):
            continue
        return start, end
    return None


def _overlay_on_drawing_lines(state, graphics, pictures: list):
    """Place each picture look on its own spoken line. A busy line is left alone."""
    from app.core.models import MotionGraphicItem
    from app.services.shot_direction import direct_line
    captions = getattr(state, "captions", None) or []
    previous = ""
    placed = 0
    spans = _occupied(graphics)
    for caption in captions:
        text = str(getattr(caption, "translated_text", "") or getattr(caption, "text", "") or "")
        start = float(getattr(caption, "start", 0) or 0)
        decision = direct_line({"text": text, "intent": "hook" if start < 3 else "story", "viral": []}, previous)
        if decision["draw"] and decision["subject"]:
            previous = decision["subject"]
        if not decision["draw"]:
            continue
        picture = pictures[placed % len(pictures)]
        end = min(max(float(getattr(caption, "end", start) or start), start + 0.8), start + 3.2)
        if decision["anticipation"]:
            start = max(0.0, start - 0.1)
        if _hits(start, end, spans):
            continue
        label = str(_BY_ID.get(picture, {}).get("label") or picture)
        graphics.append(MotionGraphicItem(
            id=f"look_{picture}_{placed}",
            start=round(start, 2),
            end=round(end, 2),
            template_id="look_effect",
            title=label,
            parameters={
                "editorial_generated": True,
                "effect": picture,
                "look_overlay": True,
                "subject": decision["subject"],
                "cut": decision["cut"],
                "anticipation_frames": 3 if decision["anticipation"] else 0,
                "arc": decision["arc"],
            },
        ))
        spans.append((graphics[-1].start, graphics[-1].end))
        placed += 1
    return graphics


def add_look_overlays(state, graphics, chosen: List[str], choice_made: bool):
    """Place each selected picture look on its own short span. Unselected looks stay off."""
    graphics = [g for g in graphics if getattr(g, "template_id", "") != "look_effect"]
    selected = [key for key in LOOK_ORDER if key in chosen and key != "paper_purple" and key not in _RETIRED]
    if not choice_made or not selected:
        return graphics
    from app.core.models import MotionGraphicItem
    captions = getattr(state, "captions", None) or []
    pictures = [key for key in selected if key in _PICTURE_LOOKS]
    finishes = [key for key in selected if key not in _PICTURE_LOOKS]
    if pictures and captions:
        graphics = _overlay_on_drawing_lines(state, graphics, pictures)
    if not finishes:
        return graphics
    duration = float(getattr(state, "duration_seconds", 0) or 0)
    if duration < 1 and captions:
        duration = max(float(getattr(caption, "end", 0) or 0) for caption in captions)
    duration = max(duration, 4.0)
    spans = _occupied(graphics)
    for effect in finishes:
        window = _speech_window(captions, spans) if captions else _open_span(duration, spans, 2.2)
        if window is None:
            continue
        start, end = window
        label = str(_BY_ID[effect]["label"])
        graphics.append(MotionGraphicItem(
            id=f"look_{effect}_{len(graphics)}",
            start=round(start, 2),
            end=round(end, 2),
            template_id="look_effect",
            title=label,
            parameters={
                "editorial_generated": True,
                "effect": effect,
                "look_overlay": True,
                "clip": finish_file(effect),
                "clip_url": finish_url(effect),
            },
        ))
        spans.append((start, end))
    return graphics


def finish_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "assets" / "finishes"


def finish_file(effect: str) -> str:
    """The clip for one finish. An unknown finish has no file."""
    path = finish_dir() / f"{effect}.png"
    return str(path) if path.is_file() else ""


def finish_url(effect: str) -> str:
    if not finish_file(effect):
        return ""
    return f"/api/media/finishes/{effect}.png"


def _ease(elapsed: float) -> float:
    step = max(0.0, float(elapsed))
    if step >= 0.45:
        return 1.0
    raw = step / 0.45
    return 1 - (1 - raw) * (1 - raw)


_MOVE_FRAMES: dict = {}


def _move_plate(path: str, elapsed: float):
    """One frame of a generated move. A still is used when the file cannot be read."""
    frames = _MOVE_FRAMES.get(path)
    if frames is None:
        frames = []
        try:
            import av
            container = av.open(path)
            for frame in container.decode(container.streams.video[0]):
                frames.append(frame.to_image().convert("RGBA"))
                if len(frames) >= 240:
                    break
        except Exception:
            frames = []
        _MOVE_FRAMES[path] = frames
    if not frames:
        return None
    return frames[int(max(0.0, elapsed) * 30) % len(frames)]


def paint_look_effect(image, effect: str, t: float, parameters=None):
    """Lay a generated still, its move, or a finish clip on the frame. No shape is drawn."""
    from PIL import Image

    parameters = parameters or {}
    elapsed = float(t) - float(parameters.get("scene_start") or 0)
    move = str(parameters.get("move_path") or "")
    plate = _move_plate(move, elapsed) if move.lower().endswith((".mp4", ".webm", ".mov")) else None
    if plate is None:
        path = str(parameters.get("media_path") or parameters.get("clip") or finish_file(effect) or "")
        file = Path(path)
        if not file.is_file():
            return image
        try:
            plate = Image.open(file).convert("RGBA")
        except Exception:
            return image
    width, height = image.size
    progress = _ease(elapsed)
    if parameters.get("media_path"):
        box = paper_overlay_box()
        card_w = max(8, int(width * float(parameters.get("overlay_width") or box["width"])))
        card_h = max(8, int(height * float(parameters.get("overlay_height") or box["height"])))
        fitted = plate.copy()
        fitted.thumbnail((card_w, card_h), Image.Resampling.LANCZOS)
        left = (width - fitted.width) // 2
        top = int(height * float(parameters.get("overlay_top") or box["top"])) + max(0, (card_h - fitted.height) // 2)
        plate = fitted
    else:
        plate = plate.resize((width, height), Image.Resampling.LANCZOS)
        left = top = 0
    if progress < 1:
        alpha = plate.getchannel("A").point(lambda value: int(value * progress))
        plate.putalpha(alpha)
    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    layer.paste(plate, (left, top), plate)
    composed = Image.alpha_composite(image.convert("RGBA"), layer)
    image.paste(composed.convert(image.mode))
    return image
