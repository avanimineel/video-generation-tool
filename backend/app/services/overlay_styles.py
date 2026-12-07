"""Overlay choices asked after captions, matched to the project domain."""
from __future__ import annotations

from typing import Dict, Iterable, List

from app.services.project_manager import project_domain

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


LOOKS: List[Dict[str, object]] = [
    {
        "id": "paper_cut",
        "label": "Paper cut",
        "detail": "Animated paper boards from the spoken line. A card, a cover, a typed line, a gauge, bars, or a pill. Each one eases in, then holds.",
        "primary": "paper_purple",
        "styles": ["paper_purple", "sfx"],
    },
    {
        "id": "kinetic",
        "label": "Kinetic captions",
        "detail": "The spoken word is the picture. It eases out over 8 frames. A punch eases to 1.12x in 12 frames and holds.",
        "primary": "kinetic_captions",
        "styles": ["kinetic_captions", "punch_in", "sfx"],
    },
    {
        "id": "flat_vector",
        "label": "Flat vector",
        "detail": "Solid shapes for one spoken idea. The shapes do not cover another picture.",
        "primary": "flat_vector",
        "styles": ["flat_vector"],
    },
    {
        "id": "collage",
        "label": "Collage",
        "detail": "Tape, a photo card, and one scrap. The label is the spoken line.",
        "primary": "scrapbook",
        "styles": ["scrapbook"],
    },
    {
        "id": "infographic",
        "label": "Editorial infographic",
        "detail": "A spoken number becomes a bar or a counter on a flat card.",
        "primary": "flat_infographic",
        "styles": ["flat_infographic", "data_callouts"],
    },
    {
        "id": "paper_craft",
        "label": "Paper craft",
        "detail": "Layered cut paper with a soft shadow.",
        "primary": "paper_craft",
        "styles": ["paper_craft"],
    },
    {
        "id": "documentary",
        "label": "Documentary",
        "detail": "The speaker stays in frame. A letterbox holds the film.",
        "primary": "film",
        "styles": ["film"],
    },
    {
        "id": "interface",
        "label": "Interface",
        "detail": "A live frame and a lower bar, like a stream, while the line is about a screen.",
        "primary": "streaming",
        "styles": ["streaming"],
    },
]

FINISHES: List[Dict[str, object]] = [
    {"id": "film", "label": "Film letterbox", "detail": "Bars and light grain across the whole video.", "style": "film", "kind": "frame"},
    {"id": "camera", "label": "Camera viewfinder", "detail": "Focus marks around the speaker.", "style": "camera", "kind": "frame"},
    {"id": "confetti", "label": "Confetti", "detail": "A short burst on a win.", "style": "confetti", "kind": "hit"},
    {"id": "storm", "label": "Rain and lightning", "detail": "A short burst on a weather line.", "style": "storm", "kind": "hit"},
    {"id": "fog", "label": "Fog", "detail": "A short bank on a hard-effort line.", "style": "fog", "kind": "hit"},
    {"id": "glitch", "label": "Glitch", "detail": "A short tear on a digital line.", "style": "glitch", "kind": "hit"},
    {"id": "light_leak", "label": "Light leak", "detail": "A warm flare on a story line.", "style": "light_leak", "kind": "hit"},
    {"id": "paper", "label": "Paper texture", "detail": "A crease on a document line.", "style": "paper", "kind": "hit"},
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
            "fits": str(item["style"]) in recommended,
        }
        for item in FINISHES
    ]


def default_look(domain: str | None) -> str:
    for row in looks_for_domain(domain):
        if row["fits"]:
            return str(row["id"])
    return "kinetic"


def look_from_styles(styles: Iterable[str] | None) -> str:
    chosen = set(normalize_styles(styles))
    for item in LOOKS:
        if str(item["primary"]) in chosen and item["id"] != "documentary":
            return str(item["id"])
    if "kinetic_captions" in chosen:
        return "kinetic"
    if "film" in chosen:
        return "documentary"
    if "streaming" in chosen:
        return "interface"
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
    if look["id"] == "infographic" and domain and "location_maps" in recommended_ids(domain):
        styles.append("location_maps")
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
    looks = [key for key in LOOK_ORDER if key in chosen and key != "paper_purple"]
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
        picture_looks = {"flat_vector", "scrapbook", "flat_infographic", "paper_craft", "streaming", "paper_purple"}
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


_PICTURE_LOOKS = {"flat_vector", "scrapbook", "flat_infographic", "paper_craft", "streaming"}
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
    selected = [key for key in LOOK_ORDER if key in chosen and key != "paper_purple"]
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
            parameters={"editorial_generated": True, "effect": effect, "look_overlay": True},
        ))
        spans.append((start, end))
    return graphics


def _paper_grain(size):
    """The pack's cream paper scan, resized once per frame size."""
    from pathlib import Path
    from PIL import Image
    path = Path(__file__).resolve().parent.parent / "assets" / "paper_purple" / "paper.jpg"
    if not path.is_file():
        return None
    cached = getattr(_paper_grain, "cache", {})
    if cached.get("size") == size:
        return cached.get("image")
    try:
        image = Image.open(path).convert("RGBA").resize(size, Image.Resampling.BILINEAR)
    except OSError:
        return None
    _paper_grain.cache = {"size": size, "image": image}
    return image


def _paper_person(draw, cx, foot, scale, style, action):
    """One borderless cut-paper figure. Style changes the height and the hair. Action moves an arm or a leg."""
    lavender = (144, 96, 222, 238)
    mint = (191, 227, 220, 235)
    cream = (255, 252, 248, 240)
    skin = (245, 220, 196, 240)
    ink = (79, 73, 71, 230)
    height = max(36, int(220 * scale))
    if style in ("girl", "boy"):
        height = int(height * 0.72)
    elif style == "elder":
        height = int(height * 0.86)
    head_r = max(6, int(height * 0.16))
    hip = foot - int(height * 0.34)
    shoulder = foot - int(height * 0.62)
    head_c = shoulder - head_r - 2
    body = mint if style in ("woman", "girl") else lavender
    hair = cream if style == "elder" else lavender
    draw.ellipse((cx - head_r + 5, head_c - head_r + 6, cx + head_r + 5, head_c + head_r + 6), fill=(79, 73, 71, 40))
    if action == "sit":
        draw.rounded_rectangle((cx - head_r * 2, hip, cx + head_r * 2, hip + head_r), radius=8, fill=body)
    elif action == "walk":
        draw.polygon([(cx - 4, hip), (cx - head_r - 6, foot), (cx - 2, foot), (cx + 4, hip)], fill=body)
        draw.polygon([(cx + 2, hip), (cx + head_r, foot - head_r), (cx + head_r + 8, foot - head_r), (cx + 8, hip)], fill=body)
    else:
        leg = max(3, head_r // 3)
        draw.rectangle((cx - leg * 2, hip, cx - 1, foot), fill=body)
        draw.rectangle((cx + 1, hip, cx + leg * 2, foot), fill=body)
    draw.rounded_rectangle((cx - int(head_r * 1.25), shoulder, cx + int(head_r * 1.25), hip + 4), radius=8, fill=body)
    arm = max(3, head_r // 3)
    if action == "wave":
        draw.line((cx + head_r, shoulder + 6, cx + head_r + head_r, shoulder - head_r), fill=body, width=arm)
    elif action == "offer":
        draw.line((cx - head_r, shoulder + 8, cx - head_r * 2, shoulder), fill=body, width=arm)
    elif action == "pray":
        draw.line((cx - 6, shoulder + head_r, cx, shoulder + head_r + 8), fill=body, width=arm)
        draw.line((cx + 6, shoulder + head_r, cx, shoulder + head_r + 8), fill=body, width=arm)
    else:
        draw.line((cx - head_r, shoulder + 6, cx - head_r - 4, hip), fill=body, width=arm)
        draw.line((cx + head_r, shoulder + 6, cx + head_r + 4, hip), fill=body, width=arm)
    draw.ellipse((cx - head_r, head_c - head_r, cx + head_r, head_c + head_r), fill=skin)
    draw.pieslice((cx - head_r, head_c - head_r - 2, cx + head_r, head_c + 2), 200, 340, fill=hair)
    eye = max(2, head_r // 5)
    draw.ellipse((cx - eye * 2, head_c - 1, cx - eye, head_c + eye), fill=ink)
    draw.ellipse((cx + eye, head_c - 1, cx + eye * 2, head_c + eye), fill=ink)


def _paper_brief(draw, width, height, parameters, shift):
    """Cream card in the paper-cut style. The words are the brief, not a fixed prop."""
    subject = str(parameters.get("subject") or "").strip()
    action = str(parameters.get("action") or "").strip()
    setting = str(parameters.get("setting") or parameters.get("place") or "").strip()
    entities = [str(item) for item in (parameters.get("entities") or parameters.get("props") or []) if str(item).strip()]
    left = int(width * 0.18) + shift
    top = int(height * 0.22)
    right = int(width * 0.82) + shift
    bottom = int(height * 0.58)
    lavender = (144, 96, 222, 235)
    cream = (255, 252, 248, 240)
    ink = (79, 73, 71, 255)
    draw.rounded_rectangle((left + 8, top + 8, right + 8, bottom + 8), radius=18, fill=(79, 73, 71, 40))
    draw.rounded_rectangle((left, top, right, bottom), radius=18, fill=lavender)
    draw.rounded_rectangle((left + 8, top + 8, right - 8, bottom - 8), radius=14, fill=cream)
    lines = [part for part in (subject, action, setting, ", ".join(entities[:3])) if part]
    if lines:
        try:
            from PIL import ImageFont
            font = ImageFont.load_default()
        except Exception:
            font = None
        if font is not None:
            draw.multiline_text((left + 14, top + 14), "\n".join(lines)[:160], fill=ink, font=font, spacing=3)
    if action or parameters.get("cast"):
        _paper_person(draw, int(width * 0.62) + shift, int(height * 0.9), max(0.35, height / 900), "person", "stand")


def _paper_font(size: int, bold: bool = False):
    from pathlib import Path
    from PIL import ImageFont
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    paths = []
    try:
        import matplotlib
        paths.append(Path(matplotlib.get_data_path()) / "fonts" / "ttf" / name)
    except Exception:
        paths = []
    paths.append(Path("/usr/share/fonts/truetype/dejavu") / name)
    for path in paths:
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def _paper_words(draw, x, y, text, fill, width=420, size=28, bold=False):
    shown = " ".join(str(text or "").split())
    if not shown:
        return
    font = _paper_font(size, bold)
    words = shown.split()
    lines = []
    current = ""
    for word in words:
        trial = (current + " " + word).strip()
        try:
            wide = draw.textlength(trial, font=font)
        except Exception:
            wide = len(trial) * size * 0.55
        if current and wide > width:
            lines.append(current)
            current = word
        else:
            current = trial
    if current:
        lines.append(current)
    for index, line in enumerate(lines[:4]):
        draw.text((x, y + index * int(size * 1.28)), line, fill=fill, font=font)


def _paper_mark(draw, width, height, cut, progress, colour):
    """One paper shape, eased in. The word stays off the shape."""
    if not cut or progress <= 0.02:
        return
    span = min(width, height) * 0.34 * (0.2 + 0.8 * progress)
    centre_x = width * 0.5
    centre_y = height * (0.58 - 0.06 * progress)
    edge = [
        (centre_x + span * (point[0] - 0.5), centre_y + span * (point[1] - 0.5))
        for point in (cut.get("points") or [])
    ]
    if len(edge) < 3:
        return
    shadow = [(x + width * 0.012, y + height * 0.012) for x, y in edge]
    draw.polygon(shadow, fill=(30, 30, 30, 50))
    draw.polygon(edge, fill=colour)


def _paper_scene(draw, width, height, board, progress, ink):
    """One picture from the story fields. A figure eases on when the line names someone."""
    from app.services.tactile_explainer import shown_line

    characters = str(board.get("characters") or "").strip()
    action = str(board.get("action") or "").strip()
    if characters or action:
        _paper_person(
            draw,
            int(width * (0.16 + 0.42 * progress)),
            int(height * 0.9),
            max(0.45, height / 900),
            "person",
            "stand",
        )
        _paper_words(draw, int(width * 0.08), int(height * 0.62), characters or action, ink, int(width * 0.4), max(14, int(min(width, height) * 0.03)), True)
    line = shown_line(board.get("line") or board.get("label") or "", progress)
    if line:
        _paper_words(draw, int(width * 0.08), int(height * 0.12), line, ink, int(width * 0.84), max(16, int(min(width, height) * 0.04)))
    if progress > 0.25 and (board.get("left") or board.get("right")):
        _paper_words(draw, int(width * 0.08), int(height * 0.74), str(board.get("left") or ""), ink, int(width * 0.36), max(14, int(min(width, height) * 0.03)), True)
        _paper_words(draw, int(width * 0.52), int(height * 0.74), str(board.get("right") or ""), ink, int(width * 0.36), max(14, int(min(width, height) * 0.03)), True)


def _paper_board(draw, width, height, board, cuts, elapsed):
    """Draw one animated paper board. A card, cover, or pill leaves the speaker visible."""
    import math
    from app.services.tactile_explainer import TOKENS, board_motion, rgb, shown_line

    board = board or {}
    kind = str(board.get("kind") or "mark")
    progress = board_motion(elapsed)
    canvas = rgb(TOKENS["canvas"]) + (255,)
    card = rgb(TOKENS["card"]) + (255,)
    slate = rgb(TOKENS["slate"]) + (255,)
    mustard = rgb(TOKENS["mustard"]) + (255,)
    orange = rgb(TOKENS["orange"]) + (255,)
    ink = rgb(TOKENS["ink"]) + (255,)
    muted = rgb(TOKENS["muted"]) + (255,)
    ink_name = str(board.get("ink") or TOKENS["slate"])
    accent = rgb(ink_name) + (255,)
    line = shown_line(board.get("line") or board.get("label") or "", progress)
    sentence_size = max(18, int(min(width, height) * 0.042))
    label_size = max(14, int(min(width, height) * 0.032))
    if kind in ("gauge", "bars", "line", "mark", "choice"):
        draw.rectangle((0, 0, width, height), fill=canvas)
        for speck, place in enumerate(((0.04, 0.04), (0.9, 0.04), (0.9, 0.9), (0.04, 0.9))):
            if progress < 0.15:
                continue
            side = max(6, int(min(width, height) * 0.035 * progress))
            colour = (slate, mustard, orange, muted)[speck]
            draw.rectangle((
                int(width * place[0]),
                int(height * place[1]),
                int(width * place[0]) + side,
                int(height * place[1]) + side,
            ), fill=colour)
        _paper_words(draw, int(width * 0.1), int(height * 0.12), line, ink, int(width * 0.8), sentence_size)
    if kind == "picture":
        _paper_scene(draw, width, height, board, progress, ink)
        return
    if kind == "gauge":
        box = (int(width * 0.16), int(height * 0.32), int(width * 0.84), int(height * 0.78))
        draw.pieslice(box, 180, 240, fill=slate)
        draw.pieslice(box, 240, 300, fill=mustard)
        draw.pieslice(box, 300, 360, fill=orange)
        centre_x = width * 0.5
        centre_y = height * 0.55
        angle = math.radians(180 + 90 * progress)
        tip_x = centre_x + math.cos(angle) * width * 0.24
        tip_y = centre_y + math.sin(angle) * height * 0.2
        draw.line((centre_x, centre_y, tip_x, tip_y), fill=ink, width=max(3, width // 80))
        draw.ellipse((centre_x - 10, centre_y - 10, centre_x + 10, centre_y + 10), fill=mustard)
        _paper_words(draw, int(width * 0.38), int(height * 0.3), str(board.get("label") or ""), mustard, int(width * 0.24), label_size, True)
        if progress > 0.35:
            _paper_words(draw, int(width * 0.08), int(height * 0.78), str(board.get("left") or ""), slate, int(width * 0.34), label_size, True)
            _paper_words(draw, int(width * 0.58), int(height * 0.78), str(board.get("right") or ""), orange, int(width * 0.34), label_size, True)
        return
    if kind == "bars":
        floor = int(height * 0.72)
        left_h = int(height * 0.22 * progress)
        right_h = int(height * 0.38 * progress)
        draw.rounded_rectangle((int(width * 0.22), floor - left_h, int(width * 0.42), floor), radius=14, fill=orange)
        draw.rounded_rectangle((int(width * 0.54), floor - right_h, int(width * 0.76), floor), radius=14, fill=slate)
        if progress > 0.4:
            _paper_words(draw, int(width * 0.22), floor + 8, str(board.get("left") or ""), orange, int(width * 0.28), label_size, True)
            _paper_words(draw, int(width * 0.54), floor + 8, str(board.get("right") or ""), slate, int(width * 0.28), label_size, True)
        return
    if kind == "choice":
        if progress > 0.2:
            top = int(height * 0.46)
            card_w = int(width * 0.36)
            gap = int(width * 0.06)
            left_box = (int(width * 0.1), top, int(width * 0.1) + card_w, top + int(height * 0.18))
            right_x = left_box[2] + gap
            right_box = (right_x, top, right_x + card_w, top + int(height * 0.18))
            draw.rounded_rectangle(left_box, radius=16, fill=card)
            draw.rounded_rectangle(right_box, radius=16, fill=card)
            _paper_words(draw, left_box[0] + 12, top + int(height * 0.06), str(board.get("left") or ""), slate, card_w - 24, label_size, True)
            _paper_words(draw, right_box[0] + 12, top + int(height * 0.06), str(board.get("right") or ""), orange, card_w - 24, label_size, True)
        return
    if kind == "line":
        if progress > 0.35:
            pill_w = int(width * 0.72)
            left = (width - pill_w) // 2
            top = int(height * 0.62)
            draw.rounded_rectangle((left, top, left + pill_w, top + int(height * 0.1)), radius=28, fill=orange)
            _paper_words(draw, left + 16, top + int(height * 0.025), str(board.get("label") or ""), card, pill_w - 32, label_size, True)
        return
    if kind == "mark":
        _paper_mark(draw, width, height, (cuts or [None])[0], progress, accent)
        return
    if progress <= 0.02:
        return
    if kind == "card":
        top = int(height * (-0.2 + 0.32 * progress))
        rect = (int(width * 0.08), top, int(width * 0.92), top + int(height * 0.2))
        draw.rounded_rectangle(rect, radius=22, fill=card)
        badge = int(min(width, height) * 0.07)
        draw.ellipse((rect[0] + 14, top + 16, rect[0] + 14 + badge, top + 16 + badge), fill=mustard if int(board.get("index") or 0) % 2 == 0 else slate)
        _paper_words(draw, rect[0] + 14 + badge + 12, top + int(height * 0.04), line, ink, int(width * 0.62), label_size)
        return
    if kind == "cover":
        span = int(min(width, height) * 0.46 * (0.25 + 0.75 * progress))
        left = (width - span) // 2
        top = int(height * 0.34)
        draw.rounded_rectangle((left, top, left + span, top + span), radius=24, fill=accent)
        _paper_words(draw, left + 16, top + span // 3, str(board.get("label") or "")[:22], card)
        return
    span = int(width * 0.7 * (0.3 + 0.7 * progress))
    left = (width - span) // 2
    top = int(height * 0.62)
    draw.rounded_rectangle((left, top, left + span, top + int(height * 0.09)), radius=28, fill=mustard)
    _paper_words(draw, left + 14, top + 8, str(board.get("label") or "")[:28], ink)


def paint_paper_purple(image, t: float, parameters=None):
    """Lay one tactile board on the frame. The colours come from the design tokens."""
    from PIL import Image, ImageDraw
    from app.services.paper_cut_motion import cut_layers
    parameters = parameters or {}
    width, height = image.size
    cuts = parameters.get("cuts") or cut_layers(
        str(parameters.get("subject") or ""),
        bool(parameters.get("arc")),
        bool(parameters.get("anticipation")),
    )
    board = dict(parameters.get("board") or {
        "kind": "mark",
        "line": str(parameters.get("subject") or ""),
        "label": str(parameters.get("subject") or ""),
        "ink": "#3B6E9C",
        "full": True,
    })
    if board.get("kind") == "cut":
        board["kind"] = "mark"
    if board.get("kind") in ("line", "mark") and not cuts:
        return image
    start = float(parameters.get("scene_start") or 0)
    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    _paper_board(draw, width, height, board, cuts, float(t) - start)
    composed = Image.alpha_composite(image.convert("RGBA"), layer)
    image.paste(composed.convert(image.mode))
    return image


def paint_look_effect(image, effect: str, t: float, parameters=None):
    """Draw one picture look onto an RGB frame. The speaker stays visible underneath."""
    import random
    from PIL import Image, ImageDraw
    if effect == "paper_purple":
        return paint_paper_purple(image, t, parameters)
    effect = effect if effect in LOOK_ORDER else "film"
    width, height = image.size
    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    if effect == "camera":
        margin = max(8, int(min(width, height) * 0.045))
        arm = max(16, int(min(width, height) * 0.07))
        ink = (255, 255, 255, 210)
        for x, y, sx, sy in (
            (margin, margin, 1, 1),
            (width - margin, margin, -1, 1),
            (margin, height - margin, 1, -1),
            (width - margin, height - margin, -1, -1),
        ):
            draw.line((x, y, x + sx * arm, y), fill=ink, width=3)
            draw.line((x, y, x, y + sy * arm), fill=ink, width=3)
        cx, cy = width // 2, height // 2
        draw.ellipse((cx - 16, cy - 16, cx + 16, cy + 16), outline=(255, 255, 255, 160))
        draw.ellipse((margin, margin + 8, margin + 14, margin + 22), fill=(230, 40, 40, 230))
    elif effect == "confetti":
        rng = random.Random(int(t * 4))
        colors = ((255, 214, 10, 210), (255, 64, 129, 200), (64, 196, 255, 200), (140, 255, 160, 200), (255, 255, 255, 230))
        for _ in range(34):
            x = rng.randrange(width)
            y = (rng.randrange(height) + int(t * 36)) % height
            draw.rectangle((x, y, x + rng.choice((4, 7, 10)), y + rng.choice((8, 12, 6))), fill=rng.choice(colors))
        for _ in range(16):
            x, y = rng.randrange(width), rng.randrange(height)
            draw.ellipse((x, y, x + 3, y + 3), fill=(255, 255, 255, 230))
    elif effect == "paper":
        draw.rectangle((0, 0, width, height), fill=(214, 196, 160, 56))
        for step in range(1, 8):
            y = int(height * step / 8)
            draw.line((0, y, width, y + (8 if step % 2 else -8)), fill=(120, 90, 50, 80), width=2)
        draw.line((0, int(height * 0.22), width, int(height * 0.48)), fill=(255, 255, 255, 50), width=3)
    elif effect == "fog":
        for band in range(8):
            top = int(height * (0.42 + band * 0.07))
            draw.rectangle((0, top, width, top + int(height * 0.1)), fill=(226, 232, 236, 16 + band * 12))
    elif effect == "film":
        bar = max(10, int(height * 0.07))
        draw.rectangle((0, 0, width, bar), fill=(0, 0, 0, 220))
        draw.rectangle((0, height - bar, width, height), fill=(0, 0, 0, 220))
        rng = random.Random(int(t * 12))
        for _ in range(70):
            draw.point((rng.randrange(width), rng.randrange(height)), fill=(255, 255, 255, rng.randint(50, 140)))
    elif effect == "streaming":
        draw.rectangle((6, 6, width - 6, height - 6), outline=(255, 255, 255, 180), width=max(3, width // 100))
        draw.rectangle((0, int(height * 0.84), int(width * 0.58), int(height * 0.92)), fill=(0, 0, 0, 150))
    elif effect == "glitch":
        rng = random.Random(int(t * 8))
        for _ in range(6):
            y = rng.randrange(max(1, height - 8))
            band = rng.randint(3, 14)
            color = rng.choice(((255, 0, 90, 100), (0, 230, 255, 90), (255, 255, 255, 60)))
            draw.rectangle((0, y, width, min(height, y + band)), fill=color)
    elif effect == "storm":
        draw.rectangle((0, 0, width, int(height * 0.32)), fill=(8, 14, 32, 100))
        rng = random.Random(int(t * 10))
        for _ in range(36):
            x, y = rng.randrange(width), rng.randrange(height)
            draw.line((x, y, x - 10, y + 26), fill=(190, 210, 255, 120), width=1)
        if int(t * 3) % 5 == 0:
            x = int(width * 0.64)
            draw.line(
                (x, 0, x - int(width * 0.04), int(height * 0.22), x + int(width * 0.03), int(height * 0.4), x - int(width * 0.06), int(height * 0.62)),
                fill=(255, 255, 255, 220),
                width=3,
            )
    elif effect == "light_leak":
        draw.ellipse((-int(width * 0.15), -int(height * 0.1), int(width * 0.55), int(height * 0.42)), fill=(255, 140, 40, 78))
        draw.ellipse((int(width * 0.45), int(height * 0.58), int(width * 1.15), int(height * 1.1)), fill=(255, 50, 90, 48))
    elif effect == "flat_vector":
        shift = int((t * 12) % 10)
        draw.ellipse((int(width * 0.08), int(height * 0.18) + shift, int(width * 0.28), int(height * 0.34) + shift), fill=(20, 140, 150, 210))
        draw.rectangle((int(width * 0.34), int(height * 0.22), int(width * 0.62), int(height * 0.34)), fill=(230, 90, 70, 210))
        for index, level in enumerate((0.28, 0.46, 0.18)):
            left = int(width * (0.68 + index * 0.08))
            top = int(height * (0.42 - level))
            draw.rectangle((left, top, left + int(width * 0.06), int(height * 0.42)), fill=(30, 50, 90, 220))
    elif effect == "scrapbook":
        draw.rectangle((int(width * 0.1), int(height * 0.16), int(width * 0.58), int(height * 0.62)), fill=(40, 30, 20, 50))
        draw.rectangle((int(width * 0.08), int(height * 0.14), int(width * 0.56), int(height * 0.6)), fill=(255, 252, 245, 230))
        draw.rectangle((int(width * 0.14), int(height * 0.22), int(width * 0.5), int(height * 0.5)), fill=(180, 200, 190, 180))
        draw.rectangle((int(width * 0.16), int(height * 0.1), int(width * 0.34), int(height * 0.16)), fill=(190, 220, 170, 180))
        scrap = Image.new("RGBA", (max(8, int(width * 0.22)), max(8, int(height * 0.1))), (255, 214, 120, 230))
        scrap = scrap.rotate(8, expand=True)
        layer.alpha_composite(scrap, (int(width * 0.58), int(height * 0.62)))
    elif effect == "flat_infographic":
        card_left = int(width * 0.42)
        draw.rectangle((card_left, int(height * 0.16), int(width * 0.94), int(height * 0.78)), fill=(255, 255, 255, 225))
        draw.ellipse((card_left + int(width * 0.04), int(height * 0.22), card_left + int(width * 0.14), int(height * 0.3)), fill=(20, 140, 150, 230))
        for index, span in enumerate((0.34, 0.22, 0.28)):
            top = int(height * (0.38 + index * 0.1))
            draw.rectangle((card_left + int(width * 0.04), top, card_left + int(width * span), top + int(height * 0.05)), fill=((230, 90, 70, 230), (30, 50, 90, 230), (240, 180, 40, 230))[index])
    elif effect == "paper_craft":
        body = (int(width * 0.22), int(height * 0.28), int(width * 0.7), int(height * 0.72))
        draw.ellipse((body[0] + 8, body[1] + 10, body[2] + 8, body[3] + 10), fill=(40, 30, 20, 70))
        draw.ellipse(body, fill=(232, 214, 184, 235))
        draw.polygon(
            (
                (int(width * 0.34), int(height * 0.48)),
                (int(width * 0.46), int(height * 0.32)),
                (int(width * 0.58), int(height * 0.48)),
            ),
            fill=(196, 92, 74, 235),
        )
        draw.rectangle((int(width * 0.4), int(height * 0.48), int(width * 0.52), int(height * 0.66)), fill=(70, 130, 140, 235))
    else:
        draw.rectangle((0, 0, width, height), fill=(6, 8, 28, 70))
        rng = random.Random(11)
        for _ in range(60):
            x, y = rng.randrange(width), rng.randrange(height)
            twinkle = 200 if (int(t * 2) + x) % 5 else 70
            draw.ellipse((x, y, x + 2, y + 2), fill=(255, 255, 255, twinkle))
    composed = Image.alpha_composite(image.convert("RGBA"), layer)
    image.paste(composed.convert(image.mode))
    return image
