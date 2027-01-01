"""Models for a story picture. A finish is a clip. Kinetic captions keep the spoken line.

Story asks Gemini for the whole talk. Caption asks Qwen about one line. A generated look
is a still from Google Gemini (primary + backup image models across saved keys), then
Cloudflare Flux, then the free Flux backup. Animations run on Remotion by default, with
Google Gemini Veo and local FFmpeg as fallbacks. A stock documentary look searches Pexels,
Pixabay, and Wikimedia, with Google Gemini as backup when no stock still comes back.
"""
from __future__ import annotations

import base64
import contextvars
import json
import os
import time
from pathlib import Path

_RUN_STATE: contextvars.ContextVar[dict | None] = contextvars.ContextVar("look_models_run_state", default=None)
_CURSOR_MISSED = False
_PICTURE_RUN = False


def _run_state() -> dict | None:
    return _RUN_STATE.get()


def begin_picture_run() -> None:
    """Start an isolated per-run provider circuit breaker for this worker context."""
    global _CURSOR_MISSED, _PICTURE_RUN
    _CURSOR_MISSED = False
    _PICTURE_RUN = True
    _RUN_STATE.set({
        "cursor_missed": False,
        "gemini_image_error": "",
        "cloudflare_error": "",
        "veo_error": "",
    })


def end_picture_run() -> None:
    """Clear the per-run provider circuit breaker after the run finishes."""
    global _PICTURE_RUN
    _PICTURE_RUN = False
    _RUN_STATE.set(None)

STORY_MODELS = (
    "gemini-3-flash-preview",
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
    "gemini-flash-latest",
)
CAPTION_MODEL = "Qwen/Qwen2.5-3B-Instruct"
STILL_MODELS = (
    "gemini-3.1-flash-image",
    "gemini-2.5-flash-image",
    "gemini-3.1-flash-lite-image",
    "gemini-3.1-flash-image-preview",
    "gemini-3-pro-image",
    "nano-banana-pro-preview",
)
FLUX_MODEL = "flux"
CLOUDFLARE_STILL_MODEL = "@cf/black-forest-labs/flux-2-dev"
MOVE_MODELS = ("veo-3.1-generate-preview", "veo-2.0-generate-001")

PAPER_STYLE = (
    "Cream paper cutout on a cream ground, slate blue, mustard, and burnt orange. "
    "Cut paper figures and objects with a soft shadow. No letters, no numbers, no captions, no watermark."
)

LOOK_STYLES = {
    "paper_cut": PAPER_STYLE,
    "flat_vector": (
        "Flat vector illustration with clean shapes, even colour, and simple faces. "
        "No paper texture, no photoreal skin, no letters, no numbers, no captions, no watermark."
    ),
    "whiteboard": (
        "Whiteboard marker drawing on a clean white board, black line with a few colour accents. "
        "No letters, no numbers, no captions, no watermark."
    ),
    "stock": (
        "A real photograph or documentary still of the named characters and the action. "
        "No letters, no numbers, no captions, no watermark."
    ),
    "clay": (
        "Soft 3D clay characters with rounded forms and gentle studio light. "
        "No letters, no numbers, no captions, no watermark."
    ),
    "anime": (
        "Cel-shaded anime characters with clean line and flat colour. "
        "No letters, no numbers, no captions, no watermark."
    ),
    "comic": (
        "Inked comic panel with bold outlines and flat colour. "
        "No speech bubbles, no letters, no numbers, no captions, no watermark."
    ),
    "collage": (
        "Cut-paper collage of photos and paper scraps arranged as the story scene. "
        "No letters, no numbers, no captions, no watermark."
    ),
    "infographic": (
        "Clean infographic scene with icons and labeled diagrams of the story action. "
        "No extra words beyond the named objects. No captions, no watermark."
    ),
    "cinematic": (
        "Photoreal cinematic scene with film light and a shallow depth of field. "
        "No letters, no numbers, no captions, no watermark."
    ),
    "watercolor": (
        "Soft watercolor painting with visible wash and paper grain. "
        "No letters, no numbers, no captions, no watermark."
    ),
    "y2k_scrapbook": (
        "Y2K mixed-media scrapbook collage with cut-out subjects on crisp white sticker borders, "
        "ripped glossy magazine paper edges, masking tape strips, chrome 4-point star stickers, and bold marker doodles "
        "on textured off-white zine paper. No letters, no numbers, no captions, no watermark."
    ),
    "kinetic": (
        "The spoken word moves, then holds. A number eases to 1.12x, then holds. "
        "No generated story still."
    ),
}

# Shared look card. The still, the animation, the cast picture, and a stock review all read this.
# Palettes are locked studio values. Reference sites are named in story-looks.
LOOK_DETAILS = {
    "paper_cut": {
        "label": "Paper cut",
        "source": "generate",
        "palette": "Cream paper #F5F0E6, card #FFFFFF, slate blue #3B6E9C, mustard #E5B83B, burnt orange #D97A36, ink #1E1E1E.",
        "draw": "One cream paper scene of the named characters. Cut paper figures and objects with a soft shadow.",
        "turnaround": "A person is a cut-paper head and body. A book is cut paper with a visible spine. Keep the same cut edges and clothes in every scene.",
        "light": "Soft even light. One soft shadow under each cut piece. No hard film contrast.",
        "camera": "9:16. The scene sits in the top section and stays readable at overlay size. Leave the speaker clear.",
        "avoid": "No photoreal photo, no flat vector poster, no 3D clay, no sprite sheet, no contact sheet, no grid of variations.",
        "reject": "Reject a photo, a flat vector poster, a grid, a sprite sheet, a contact sheet, or a picture with letters.",
        "motion": "Paper figures step through the On this line rows. Ease out, then hold. The still itself is moved only when the video model misses.",
        "references": "Studio paper tokens and the bundled paper-cut pictures. Wikimedia paper-cutting and cutout animation may be studied. Keep a file only when its license allows it.",
    },
    "flat_vector": {
        "label": "Flat vector",
        "source": "generate",
        "palette": "Ground #F4F1EA, ink #1F2933, blue #2F6FED, gold #E0A100, skin #F0C7A4, leaf #3E8E5A. Even flat colour. No paper grain.",
        "draw": "One flat vector scene. Clean shapes, clean outlines, simple faces. A person has a head and a body. A book looks like a book.",
        "turnaround": "Build a person from a head, body, arms, and legs, the way Open Peeps and Humaaans keep one figure. Keep the same face, clothes, and colours in every scene.",
        "light": "Even flat light. No rim light, no photoreal skin, no 3D shading.",
        "camera": "9:16. One readable scene in the top section. No close crop that hides the named character.",
        "avoid": "No paper texture, no paper-craft photo, no photoreal skin, no 3D shading, no sprite sheet, no contact sheet, no grid of the same object.",
        "reject": "Reject a paper-craft photo, a contact sheet, a grid, a 3D render, or a picture with letters.",
        "motion": "Keep the same flat shapes. Ease out, then hold. The named characters perform the On this line rows. No generic pan.",
        "references": "Open Peeps, Humaaans, and Open Doodles are CC0 construction references. unDraw and Storyset are study only. unDraw bans AI training.",
    },
    "kinetic": {
        "label": "Kinetic captions",
        "source": "type",
        "palette": "The caption colour already on the video. Highlight #F5E642.",
        "draw": "The spoken word. This look does not draw a story still.",
        "turnaround": "No story character. The spoken word is the figure.",
        "light": "Keep the caption readable on the speaker.",
        "camera": "The word stays on its spoken position. It does not jump onto a picture.",
        "avoid": "No generated picture, no stock photo, no paper board.",
        "reject": "Reject a generated still or a stock photo on this look.",
        "motion": "A word eases out over 8 frames, then holds. A number eases to 1.12x in 12 frames, then holds. Ease out, never linear.",
        "references": "LottieFiles motion timing and Disney ease-out. Train from a captioned talking-head video the studio owns.",
    },
    "whiteboard": {
        "label": "Whiteboard",
        "source": "generate",
        "palette": "Board #FFFFFF, marker #1A1A1A, accent blue #2B6CB0, accent red #C53030.",
        "draw": "One marker drawing of the named characters and the action on a clean white board.",
        "turnaround": "A person is a marker head and body. Keep the same line weight and the same face in every scene.",
        "light": "Flat white board. No studio shadow and no paper texture.",
        "camera": "9:16. The drawing fills the top section and stays readable.",
        "avoid": "No photoreal photo, no paper cut, no filled vector poster, no sprite sheet, no contact sheet, no grid.",
        "reject": "Reject a photo, a filled poster, a grid, or a picture with letters.",
        "motion": "The marker drawing stays. The named characters perform the On this line rows. Ease out, then hold.",
        "references": "Wikimedia whiteboard-animation examples, after the file license is checked. Train from a whiteboard video the studio owns.",
    },
    "stock": {
        "label": "Stock documentary",
        "source": "stock",
        "palette": "The real photograph or clip. No illustrated restyle.",
        "draw": "A real photo or clip of the named characters and the action. Search Pexels, then Pixabay, then Wikimedia.",
        "turnaround": "Use the real person or object in the found picture. Do not redraw it as a cartoon.",
        "light": "Keep the light of the found photograph.",
        "camera": "9:16 crop of the found picture. The action stays visible.",
        "avoid": "No generated illustration, no cartoon, no paper cut, no sprite sheet.",
        "reject": "Reject a generated illustration, a cartoon, or a picture that does not show the action.",
        "motion": "Move the found picture from the On this line rows. Ease out, then hold.",
        "references": "Pexels, then Pixabay, then Wikimedia. Use those files as pictures on the video. Do not scrape them into a training set.",
    },
    "clay": {
        "label": "3D clay",
        "source": "generate",
        "palette": "Ground #E8D7C3, clay peach #E2A07A, clay blue #7BA3B5, shadow #8C6A55, ink #3D2F28.",
        "draw": "One clay scene of the named characters. Soft 3D forms, rounded edges, not a photograph.",
        "turnaround": "A person is a rounded clay head and body. Keep the same clay colour and face in every scene.",
        "light": "Gentle studio light from the upper left. Soft shadow. No hard cinematic contrast.",
        "camera": "9:16. The clay figures stay fully readable in the top section.",
        "avoid": "No flat vector, no paper cut, no photoreal human, no sprite sheet, no contact sheet, no grid.",
        "reject": "Reject a photograph, a flat cartoon, a grid, or a picture with letters.",
        "motion": "Keep the same clay characters. Ease out, then hold. Follow-through stays small.",
        "references": "Internet Archive and Wikimedia public-domain clay films, after the item license is checked.",
    },
    "anime": {
        "label": "Anime",
        "source": "generate",
        "palette": "Ground #F4EFE6, line #1B1B1F, skin #F6D2B8, hair #3D5A80, cloth #C45C4A, sky #8FB4D6.",
        "draw": "One cel-shaded anime scene of the named characters and the action. Clean line, flat colour.",
        "turnaround": "A person has an anime head, hair shape, and body. Keep the same hair, face, and clothes in every scene.",
        "light": "Cel shade with one hard shadow shape. No photoreal skin.",
        "camera": "9:16. The face and the action stay readable.",
        "avoid": "No photoreal photo, no paper cut, no 3D clay, no current anime frame, no sprite sheet, no contact sheet, no grid.",
        "reject": "Reject a photo, a paper cut, a copied anime frame, a grid, or a picture with letters.",
        "motion": "Keep the same anime characters. Ease out, then hold. One primary action.",
        "references": "Public-domain or CC0 cel-style art only. Do not take current anime frames. Train from an anime-look video the studio owns.",
    },
    "comic": {
        "label": "Comic",
        "source": "generate",
        "palette": "Paper #F4F0E6, ink #111111, spot red #D7263D, spot blue #1D4E89, skin #F0C7A4.",
        "draw": "One inked comic panel of the named characters and the action. Bold outlines, flat colour. No speech bubbles.",
        "turnaround": "A person has a comic head and body with a bold outline. Keep the same outline weight and clothes in every scene.",
        "light": "Flat comic colour. Optional one ink shadow. No photoreal light.",
        "camera": "9:16. One panel, not a page of panels.",
        "avoid": "No photoreal photo, no paper cut, no sprite sheet, no contact sheet, no grid, no letters, no speech bubbles.",
        "reject": "Reject a photo, a page of panels, a speech bubble, a grid, or a picture with letters.",
        "motion": "Keep the same comic drawing. Ease out, then hold.",
        "references": "Digital Comic Museum, Comic Book Plus, and Wikimedia public-domain comics. Check each title before keeping a file.",
    },
    "collage": {
        "label": "Collage",
        "source": "generate",
        "palette": "Paper #EFE6D6, tape #E8D7A8, photo edge #FFFFFF, ink #2A2622, accent #C45C4A.",
        "draw": "One collage scene of the named characters. Cut photos and paper scraps belong to that scene.",
        "turnaround": "A person is a cut photo or a paper figure in that same collage. Keep the same cut edge and clothes.",
        "light": "Flat paper light. A small shadow under a scrap is enough.",
        "camera": "9:16. One arranged scene, not a pile of unrelated scraps.",
        "avoid": "No single cartoon, no sprite sheet of unrelated scraps, no contact sheet, no grid of variations.",
        "reject": "Reject a single cartoon, a grid, a contact sheet, or a picture with letters.",
        "motion": "Keep the same collage. Ease out, then hold.",
        "references": "Wikimedia and Openverse photos and paper scraps with a keepable license.",
    },
    "infographic": {
        "label": "Infographic",
        "source": "generate",
        "palette": "Ground #F4F7FB, ink #1B2838, bar #2F6FED, mark #E07A3D, good #2F8F6B.",
        "draw": "One infographic scene of the named objects and the action. Icons stay recognizable.",
        "turnaround": "A named object is a simple icon of that object. Keep the same icon in every scene.",
        "light": "Flat even light. No photo background.",
        "camera": "9:16. The icons and the action stay readable. No extra caption text.",
        "avoid": "No photoreal photo, no paper-craft photo, no sprite sheet, no contact sheet, no extra captions.",
        "reject": "Reject a photo, extra captions, a grid, or a picture with letters beyond the named objects.",
        "motion": "Keep the same icons. Ease out, then hold.",
        "references": "Wikimedia diagrams and icons with a keepable license.",
    },
    "cinematic": {
        "label": "Cinematic",
        "source": "generate",
        "palette": "Warm key #C4A574, shadow #1C2430, highlight #E8E2D6, skin kept photoreal.",
        "draw": "One photoreal cinematic scene of the named characters and the action.",
        "turnaround": "A person is a photoreal person. Keep the same face, age, and clothes in every scene.",
        "light": "Film light. One key, a softer fill, shallow depth of field.",
        "camera": "9:16. Eye-level or a slight low angle. The face stays readable.",
        "avoid": "No cartoon, no paper cut, no flat vector, no sprite sheet, no contact sheet, no grid.",
        "reject": "Reject a cartoon, a paper cut, a grid, or a picture with letters.",
        "motion": "Keep the same cinematic scene. Ease out, then hold. Camera move stays small.",
        "references": "Pexels and Wikimedia for keepable stills. ShotDeck and FilmGrab are study only. Do not upload those stills to a generative model.",
    },
    "watercolor": {
        "label": "Watercolor",
        "source": "generate",
        "palette": "Paper #F6F1E7, wash blue #7FA3B5, wash rose #C9847A, wash ochre #C4A15A, ink #4A4038.",
        "draw": "One watercolor scene of the named characters and the action. Soft wash, visible paper grain.",
        "turnaround": "A person is a painted head and body. Keep the same wash colours and face in every scene.",
        "light": "Soft painted light. No hard vector edge.",
        "camera": "9:16. The painted scene stays readable in the top section.",
        "avoid": "No hard vector, no photoreal photo, no paper cutout, no sprite sheet, no contact sheet, no grid.",
        "reject": "Reject a hard vector, a photo, a paper cutout, a grid, or a picture with letters.",
        "motion": "Keep the same watercolor painting. Ease out, then hold.",
        "references": "Wikimedia and Openverse watercolor scans with a keepable license.",
    },
    "y2k_scrapbook": {
        "label": "Y2K scrapbook",
        "source": "generate",
        "palette": "Zine paper #F3EFE6, sticker edge #FFFFFF, cyber pink #FF3EA5, acid lime #C8FF00, electric cyan #00D4FF, metallic silver #D9DEE8, marker ink #141418.",
        "draw": "One Y2K mixed-media scrapbook collage scene of the named characters and objects: cut-out figures with crisp white sticker borders, ripped magazine paper scraps, translucent tape strips, chrome 4-point star stickers, and bold marker doodles.",
        "turnaround": "A person or object is a glossy photo-cutout or zine cutout with a crisp white sticker outline and subtle paper drop shadow. Keep the same cutout face, outfit, sticker border, and tape accents in every scene.",
        "light": "Bright flat flatbed-scanner zine light with crisp layered paper drop shadows and glossy metallic sticker highlights.",
        "camera": "9:16. One cohesive mixed-media scrapbook composition centered cleanly for short-form framing, never a cluttered pile of unrelated scraps.",
        "avoid": "No generic anime or doll portrait headshot, no plain single cartoon, no corporate flat vector, no soft watercolor wash, no sprite sheet, no contact sheet, no grid of variations.",
        "reject": "Reject a generic anime or doll headshot portrait, a plain cartoon, a corporate flat vector poster, an un-cut plain photo, a grid, a contact sheet, or a picture with readable text captions.",
        "motion": "Keep the same mixed-media cutouts in choppy 8-10 fps stop-motion cadence: sticker-slap entrance, subtle handmade paper boil, tape strips landing on corners, and chrome/lime Y2K sparkles popping at the beat cue.",
        "references": "Wikimedia Commons and Openverse vintage Y2K paper textures, halftone scans, and cut-paper ephemera with keepable licenses. Behance, Dribbble, and Pinterest are mood only.",
    },
}


def look_details(look_id: str) -> dict:
    """The shared card for this look: palette, turnaround, light, camera, reject, and the move."""
    from app.services.knowledge_sync import load_director_notes, load_look_overrides

    look = str(look_id or "").strip() or "paper_cut"
    card = dict(LOOK_DETAILS.get(look) or LOOK_DETAILS["flat_vector"])
    card["id"] = look if look in LOOK_DETAILS else "flat_vector"
    card["drawing"] = look_style(card["id"])
    overrides = load_look_overrides(card["id"])
    if overrides.get("palette"):
        card["palette"] = str(overrides["palette"])
    if overrides.get("reject"):
        card["reject"] = str(overrides["reject"])
    director_notes = load_director_notes(card["id"])
    if director_notes:
        card["director_notes"] = director_notes
    return card


# Concise 100%-positive Style DNA shared verbatim by every scene in a story.
# Intentionally avoids negative trigger words (like "no photoreal" or "no 3D") that confuse Flux/diffusion models.
LOOK_STYLE_DNA = {
    "paper_cut": (
        "Tactile layered paper-craft diorama illustration on warm cream textured cardstock (#F5F0E6), "
        "slate blue (#3B6E9C), mustard (#E5B83B), and burnt orange (#D97A36), crisp cut paper edges, "
        "soft layered paper shadows, clean minimalist 9:16 vertical."
    ),
    "flat_vector": (
        "Clean 2D flat-vector editorial illustration on warm cream background (#F4F1EA), crisp solid geometric shapes, "
        "uniform matte flat shading in slate ink (#1F2933), cobalt blue (#2F6FED), warm gold (#E0A100), "
        "and leaf green (#3E8E5A), minimal stylized characters, 9:16 vertical."
    ),
    "whiteboard": (
        "Clean whiteboard marker sketch illustration on pure white board (#FFFFFF), crisp black dry-erase marker outlines "
        "(#1A1A1A) with minimal cobalt blue (#2B6CB0) and crimson (#C53030) spot accents, simple hand-drawn figures, 9:16 vertical."
    ),
    "stock": (
        "Candid natural documentary photograph of real people and everyday objects, authentic natural daylight, "
        "clear focus on the action, clean 9:16 vertical composition."
    ),
    "clay": (
        "Soft handcrafted 3D clay diorama miniature on warm sand ground (#E8D7C3), rounded matte clay figures in "
        "peach (#E2A07A) and slate blue (#7BA3B5), gentle studio light from upper left, soft shadows, 9:16 vertical."
    ),
    "anime": (
        "Clean cel-shaded 2D anime illustration on warm ivory ground (#F4EFE6), crisp dark ink outlines (#1B1B1F), "
        "flat anime colors in navy (#3D5A80), terracotta (#C45C4A), and sky blue (#8FB4D6), expressive stylized character, 9:16 vertical."
    ),
    "comic": (
        "Bold inked 2D comic book illustration on off-white comic paper (#F4F0E6), heavy crisp black ink outlines (#111111), "
        "flat spot colors in crimson (#D7263D) and cobalt (#1D4E89), single full-bleed comic panel, 9:16 vertical."
    ),
    "collage": (
        "Editorial cut-paper mixed-media collage on warm parchment paper (#EFE6D6), neatly arranged cut paper figures, "
        "masking tape accents (#E8D7A8), crisp cut edges, subtle flat drop shadows, cohesive 9:16 vertical scene."
    ),
    "infographic": (
        "Clean modern 2D vector infographic illustration on soft ice-white ground (#F4F7FB), crisp geometric icons and "
        "visual metaphors in navy (#1B2838), royal blue (#2F6FED), amber (#E07A3D), and emerald (#2F8F6B), minimalist 9:16 vertical."
    ),
    "cinematic": (
        "Cinematic film still with rich warm key lighting (#C4A574), deep navy shadows (#1C2430), shallow depth of field, "
        "eye-level 35mm lens composition, expressive natural atmosphere, 9:16 vertical."
    ),
    "watercolor": (
        "Soft hand-painted watercolor illustration on warm textured cotton paper (#F6F1E7), translucent washes of "
        "muted blue (#7FA3B5), dusty rose (#C9847A), warm ochre (#C4A15A), and gentle sepia ink (#4A4038), 9:16 vertical."
    ),
    "y2k_scrapbook": (
        "Y2K mixed-media scrapbook zine collage on textured off-white graph-paper ground (#F3EFE6), "
        "bold cut-out characters and props with crisp white sticker borders (#FFFFFF), ripped glossy magazine edges, "
        "translucent masking tape strips, holographic chrome 4-point star stickers (#D9DEE8), cyber pink (#FF3EA5), "
        "acid lime (#C8FF00), and electric cyan (#00D4FF) marker doodle accents, tactile layered paper drop shadows, "
        "energetic handmade 2000s zine aesthetic, 9:16 vertical."
    ),
    "kinetic": (
        "Bold minimalist kinetic typography motion frame with crisp high-contrast highlight (#F5E642), "
        "clean centered 9:16 vertical composition."
    ),
}


def style_dna(look_id: str) -> str:
    """Concise 100%-positive look DNA prepended to every scene in a story for visual consistency."""
    from app.services.knowledge_sync import load_look_overrides

    look = str(look_id or "").strip() or "flat_vector"
    overrides = load_look_overrides(look)
    if overrides.get("style_dna"):
        return str(overrides["style_dna"])
    return LOOK_STYLE_DNA.get(look) or LOOK_STYLE_DNA["flat_vector"]


def compact_still_prompt(prompt: str, look_id: str = "", limit: int = 680) -> str:
    """Convert verbose rulebook prompts into concise, positive-only art prompts for Flux/Cloudflare."""
    import re

    text = " ".join(str(prompt or "").split())
    if not text:
        return ""
    is_rulebook = any(marker in text for marker in ("Turnaround:", "Reject:", "Look: ", "These characters are in this story:", "Another talk."))
    if not is_rulebook and len(text) <= limit:
        return text
    dna = style_dna(look_id) if look_id else ""
    if not is_rulebook:
        trimmed = text[:limit].rsplit(" ", 1)[0].strip() if len(text) > limit else text
        return trimmed
    # Extract the positive scene content before metadata / rulebook blocks.
    cut_markers = ("This scene.", "These characters are in this story:", "Look: ", "Another talk.", "No letters,")
    core = text
    for marker in cut_markers:
        if marker in core:
            core = core.split(marker, 1)[0]
    core = re.sub(r"\(a person has a head and a body; no abstract scraps\)\.?", "", core, flags=re.I)
    core = re.sub(r"\bMove only these characters through these actions\.?", "", core, flags=re.I)
    core = re.sub(r"\b(no\s+(?:photoreal|3d|paper[\s-]*craft|paper texture|flat vector|cartoon|sprite sheet|contact sheet|grid|letters|numbers|captions|watermark|speech bubbles)[^.,;]*[.,;]?)", "", core, flags=re.I)
    core = " ".join(core.split()).strip(" .")
    bible = ""
    bible_match = re.search(r"Draw each character the same way in every scene\.\s*(.*?)(?:Look:|$)", text)
    if bible_match:
        candidate = " ".join(bible_match.group(1).split()).strip(" .")
        if candidate and "drawn so it can be recognized again" not in candidate:
            bible = candidate[:180].strip(" .")
    parts = [part for part in (dna, core + "." if core else "", bible + "." if bible else "", "Single clean centered 9:16 vertical scene, text-free.") if part]
    combined = " ".join(parts)
    if len(combined) > limit:
        combined = combined[:limit].rsplit(" ", 1)[0].rstrip(" ,;:") + "."
    return combined


def build_visual_lock(story: str, beats: list | None = None, cast: list | None = None, look: str = "") -> dict:
    """Create a story-wide Visual Lock (Style DNA + concrete character/prop design descriptors) once per story."""
    from app.services.knowledge_sync import load_director_notes, maybe_auto_pull_look

    look_id = str(look or "flat_vector").strip() or "flat_vector"
    maybe_auto_pull_look(look_id)
    card = look_details(look_id)
    director_notes = load_director_notes(look_id)
    lock = {
        "look": look_id,
        "style_dna": style_dna(look_id),
        "palette": card.get("palette") or "",
        "director_notes": director_notes,
        "world": "",
        "characters": {},
    }
    names = [str(item).strip() for item in (cast or []) if str(item).strip()]
    if _under_test() or not names:
        return lock
    lines = [
        " ".join(str((beat or {}).get("text") or "").split())
        for beat in (beats or [])[:12]
        if isinstance(beat, dict) and str((beat or {}).get("text") or "").strip()
    ]
    prompt = (
        "You are an art director locking a consistent visual bible for a short vertical explainer video.\n"
        f"Selected Look Style DNA: {lock['style_dna']}\n"
        + (f"Live Director Notes (from Notion / Studio Skills): {director_notes}\n" if director_notes else "")
        + f"Story summary: {' '.join(str(story or '').split())[:500]}\n"
        + f"Spoken lines: {' | '.join(lines)[:900]}\n"
        + f"Recurring characters/objects to design: {', '.join(names[:8])}\n\n"
        "Return strict JSON with keys:\n"
        '- "world": one short positive sentence (max 18 words) describing the shared background/lighting mood across all scenes.\n'
        '- "characters": an object mapping each exact character/object name above to a concrete, positive visual design '
        '(10 to 18 words each: specific outfit colors from the palette, silhouette, hair/shape, recognizable prop details). '
        'Describe purely visual, iconic shapes and colors — NEVER specify written words, letters, labels, or numbers on signs, mats, books, shirts, or scrolls. '
        'NEVER use negative words (avoid "no", "not", "without", "photoreal", "3D" unless the look is cinematic or clay).'
    )
    schema = {
        "type": "object",
        "properties": {
            "world": {"type": "string"},
            "characters": {"type": "object", "additionalProperties": {"type": "string"}},
        },
        "required": ["world", "characters"],
    }
    try:
        from app.services.editorial_planner import ultra_json

        raw = ultra_json(prompt, stage="director", schema=schema, timeout=60)
    except Exception:
        return lock
    if not isinstance(raw, dict):
        return lock
    world = " ".join(str(raw.get("world") or "").split())[:200]
    chars = raw.get("characters") if isinstance(raw.get("characters"), dict) else {}
    cleaned_chars = {}
    for key, val in chars.items():
        k = " ".join(str(key or "").split())
        v = " ".join(str(val or "").split())[:220]
        if k and v:
            cleaned_chars[k] = v
    lock["world"] = world
    lock["characters"] = cleaned_chars
    return lock


def direct_scene_prompt(subject: str, action: str, context: dict | None = None) -> str:
    """Use Gemini 2.5 Flash as a Visual Prompt Director to write a concise 60-90 word positive keyframe prompt."""
    if _under_test():
        return ""
    context = context or {}
    look = str(context.get("look") or "flat_vector").strip() or "flat_vector"
    if look == "kinetic":
        return ""
    dna = str(context.get("style_dna") or style_dna(look)).strip()
    from app.services.knowledge_sync import load_director_notes

    director_notes = " ".join(str(context.get("director_notes") or load_director_notes(look)).split())
    world = " ".join(str(context.get("world") or "").split())
    spoken = " ".join(str(context.get("spoken") or "").split())
    before = " ".join(str(context.get("before") or "").split())
    after = " ".join(str(context.get("after") or "").split())
    story = " ".join(str(context.get("story") or "").split())
    on_line = " ".join(str(context.get("on_line") or "").split())
    bible = " ".join(str(context.get("bible") or "").split())
    thing = " ".join(str(subject or "").split())
    move = " ".join(str(action or "").split())

    prompt = (
        "You are an expert visual director writing ONE concise, vivid keyframe prompt for an AI image generator (Flux / Imagen).\n"
        f"Locked Style DNA (keep this exact medium and palette across all scenes): {dna}\n"
        + (f"Live Director Notes (from Notion / Studio Skills — follow closely): {director_notes}\n" if director_notes else "")
        + (f"Shared World Mood: {world}\n" if world else "")
        + (f"Locked Character/Prop Designs (keep these exact traits): {bible}\n" if bible else "")
        + f"Spoken line: {spoken}\n"
        + (f"Previous line: {before}\n" if before else "")
        + (f"Next line: {after}\n" if after else "")
        + (f"Story context: {story[:400]}\n" if story else "")
        + f"Scene subject: {thing}\n"
        + (f"Scene action: {move}\n" if move else "")
        + (f"On this line (Who / Does / Move / When): {on_line}\n" if on_line else "")
        + "\nRules:\n"
        "1. Write ONE strong, scroll-stopping visual metaphor that directly depicts the concrete action, props, and interaction of the spoken line AND the On this line rows in a clear medium or full-body environmental shot (show hands, objects, and setting — NEVER a generic static headshot staring at the camera).\n"
        "2. Length: 55 to 85 words total (under 580 characters). Begin directly with the Locked Style DNA medium and palette. Keep every prop purely visual and iconic without written words, signage text, or numbers.\n"
        "3. Use 100% POSITIVE visual language only. NEVER write negative phrases or forbidden words like 'no text', 'no letters', 'no photoreal', 'no 3D', 'no grid', 'no watermark', 'no speech bubble', 'Before:', 'After:', or 'Reject:'. End with 'Single clean minimalist 9:16 vertical composition, text-free.'\n"
        "4. Return strict JSON: {\"image_prompt\": \"...\"}"
    )
    schema = {
        "type": "object",
        "properties": {"image_prompt": {"type": "string"}},
        "required": ["image_prompt"],
    }
    try:
        from app.services.editorial_planner import ultra_json

        raw = ultra_json(prompt, stage="director", schema=schema, timeout=60)
    except Exception:
        return ""
    if not isinstance(raw, dict):
        return ""
    directed = " ".join(str(raw.get("image_prompt") or raw.get("prompt") or "").split()).strip()
    if directed.startswith("{") and directed.endswith("}"):
        try:
            nested = json.loads(directed)
            if isinstance(nested, dict):
                directed = " ".join(str(nested.get("image_prompt") or nested.get("prompt") or "").split()).strip()
        except Exception:
            pass
    if len(directed) < 35:
        return ""
    return directed[:800]


def look_brief(look_id: str) -> str:
    """Concise non-repetitive look card shared by stills, animations, cast anchors, and stock review."""
    card = look_details(look_id)
    return " ".join(
        part
        for part in (
            f"Look: {card['label']}.",
            card.get("drawing") or "",
            f"Palette: {card.get('palette') or ''}",
            f"Turnaround: {card.get('turnaround') or ''}",
            f"Light: {card.get('light') or ''}",
            f"Camera: {card.get('camera') or ''}",
            f"Reject: {card.get('reject') or ''}",
            f"Motion: {card.get('motion') or ''}",
            f"Director Notes: {card.get('director_notes')}" if card.get("director_notes") else "",
            "One scene only; no grid, sprite sheet, or contact sheet.",
        )
        if part
    )


def look_style(look_id: str) -> str:
    """The drawing sentence for this look. A trained file can replace the built-in sentence."""
    look = str(look_id or "").strip() or "paper_cut"
    if look == "paper_cut":
        return paper_style()
    saved = _saved_look(look)
    text = saved.get("style") if isinstance(saved, dict) else ""
    return " ".join(str(text or "").split()) or LOOK_STYLES.get(look) or LOOK_STYLES["flat_vector"]


def plan_model(plan: str) -> str:
    """The model that writes the shot list."""
    if str(plan or "").strip().lower() == "caption":
        return CAPTION_MODEL
    return STORY_MODELS[0]


def reference_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "assets" / "paper_cut"


def style_reference_paths() -> list:
    """The paper-cut pictures the image model is shown. Objects in them are not copied."""
    bundled = sorted(reference_dir().glob("*.png"))
    saved = _saved_look().get("references") if isinstance(_saved_look(), dict) else None
    chosen = []
    for item in saved or []:
        path = Path(str(item))
        if path.is_file():
            chosen.append(path)
    return chosen or bundled


def paper_style() -> str:
    """The look sentence. A trained file can replace the built-in sentence."""
    saved = _saved_look()
    text = saved.get("style") if isinstance(saved, dict) else ""
    return " ".join(str(text or "").split()) or PAPER_STYLE


def _saved_look(look_id: str = "paper_cut") -> dict:
    try:
        from app.core.config import settings
        look = str(look_id or "paper_cut").strip() or "paper_cut"
        path = settings.projects_dir / "look_models" / f"{look}.json"
        if path.is_file():
            import json
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}
    return {}


def context_examples(limit: int = 3) -> list:
    """Saved choices from other talks. The spoken line alone is not the key."""
    rows = _saved_look().get("examples") if isinstance(_saved_look(), dict) else None
    if not isinstance(rows, list):
        return []
    return [row for row in rows if isinstance(row, dict)][-limit:]


def paper_prompt(subject: str, action: str, context: dict | None = None) -> str:
    """The paper-cut still. Other looks use look_prompt with the same story fields."""
    context = dict(context or {})
    context.setdefault("look", "paper_cut")
    return look_prompt(subject, action, context)


def look_prompt(subject: str, action: str, context: dict | None = None) -> str:
    """Front-load this exact scene, its cast, and On this line rows, then the concise shared look card."""
    context = context or {}
    look = str(context.get("look") or "paper_cut").strip() or "paper_cut"
    thing = " ".join(str(subject or "").split())
    move = " ".join(str(action or "").split())
    cast = " ".join(str(context.get("cast") or "").split())
    bible = " ".join(str(context.get("bible") or "").split())
    on_line = " ".join(str(context.get("on_line") or "").split())
    spoken = " ".join(str(context.get("spoken") or "").split())
    before = " ".join(str(context.get("before") or "").split())
    after = " ".join(str(context.get("after") or "").split())
    story = " ".join(str(context.get("story") or "").split())
    parts = []
    scene = "paper-cut" if look == "paper_cut" else look.replace("_", " ")
    if thing:
        parts.append(
            f"A {scene} scene of {thing}. "
            "Draw recognizable figures and objects (a person has a head and a body; no abstract scraps)."
        )
    if thing:
        parts.append(f"Subject: {thing}.")
    if move:
        parts.append(f"Action: {move}.")
    if on_line:
        parts.append(f"On this line. {on_line} Move only these characters through these actions.")
    scene_bits = []
    if spoken:
        scene_bits.append(f"Spoken: {spoken}.")
    if before:
        scene_bits.append(f"Before: {before}.")
    if after:
        scene_bits.append(f"After: {after}.")
    if story:
        scene_bits.append(f"Story: {story}.")
    if scene_bits:
        parts.append("This scene. " + " ".join(scene_bits))
    if cast:
        parts.append(f"These characters are in this story: {cast}. This line uses the characters named on the line.")
    if bible:
        parts.append(f"Draw each character the same way in every scene. {bible}")
    parts.append(look_brief(look))
    if look == "paper_cut" and style_reference_paths():
        parts.append(
            "Use the cream paper, cut edges, and slate, mustard, and burnt orange of the reference images. "
            "Do not copy their abstract shapes."
        )
    others = context_examples(3) if look == "paper_cut" else []
    if others:
        parts.append("These examples are other talks. Do not reuse their subject when this story is different.")
        for example in others:
            parts.append(
                "Another talk. "
                f"Story: {example.get('story') or ''}. "
                f"Before: {example.get('before') or ''}. "
                f"Spoken: {example.get('spoken') or ''}. "
                f"After: {example.get('after') or ''}. "
                f"Subject: {example.get('subject') or ''}. "
                f"Action: {example.get('action') or ''}."
            )
    else:
        try:
            from app.services.look_training import examples_for
            for example in examples_for(look, 2):
                card = example.get("card") or {}
                ex_spoken = " ".join(example.get("lines") or [])
                if ex_spoken and card.get("subject"):
                    parts.append(
                        f"Another talk. Spoken: {ex_spoken}. Subject: {card.get('subject')}. Action: {card.get('action') or ''}. "
                        "Do not reuse this subject when this story is different."
                    )
        except Exception:
            pass
    parts.append("No letters, no numbers, no captions. Do not write the spoken line on the picture.")
    return " ".join(parts)


def move_prompt(subject: str, action: str, context: dict | None = None) -> str:
    """The animation prompt carries the still plus concise motion instructions without repeating blocks."""
    context = context or {}
    still = " ".join(str(context.get("prompt") or "").split()) or look_prompt(subject, action, context)
    on_line = " ".join(str(context.get("on_line") or "").split())
    look = str(context.get("look") or "paper_cut").strip() or "paper_cut"
    card = context.get("motion_card") if isinstance(context.get("motion_card"), dict) else None
    is_concise_still = bool(context.get("prompt")) and not any(m in still for m in ("Turnaround:", "Reject:", "Look: "))
    if card and is_concise_still:
        label = look_details(look).get("label") or look.replace("_", " ").title()
        cadence = int(card.get("cadenceFps") or 30)
        reveal = str(card.get("reveal") or "pop")
        frame_style = str(card.get("frameStyle") or "clean").replace("_", " ")
        enter = str(card.get("enter") or "rise")
        in_frames = int(card.get("inFrames") or 8)
        during = str(card.get("during") or "push")
        scale = card.get("scale") if isinstance(card.get("scale"), (list, tuple)) and len(card.get("scale")) >= 2 else [1.0, 1.06]
        fx = int(round(float(card.get("focusX") if card.get("focusX") is not None else 0.5) * 100))
        fy = int(round(float(card.get("focusY") if card.get("focusY") is not None else 0.5) * 100))
        pan_x = int(card.get("panX") or 0)
        pan_y = int(card.get("panY") or 0)
        cue = int(round(float(card.get("cueAtPct") if card.get("cueAtPct") is not None else 0.35) * 100))
        parts = [
            still,
            (
                f"Remotion animation ({label}, {cadence} fps, {reveal} reveal, {frame_style} frame). "
                f"Enter: {enter} ({in_frames}f), during: {during} (scale {scale[0]}→{scale[1]}, "
                f"focus {fx}%×{fy}%, pan {pan_x}px / {pan_y}px, cue at {cue}%). "
                "Animate this still. Keep the selected look for the whole move."
            ),
        ]
        if on_line:
            if f"On this line. {on_line}" not in still:
                parts.append(f"On this line. {on_line}")
            parts.append("Each named character performs that Who, Does, Move, and When.")
        return " ".join(parts)
    brief = look_brief(look)
    parts = [still]
    if brief not in still:
        parts.append(brief)
    parts.append(
        "Animate this still. Keep every character the same age, look, and clothes as the still and the character bible. "
        "Keep the selected look for the whole move."
    )
    if on_line:
        if f"On this line. {on_line}" not in still:
            parts.append(f"On this line. {on_line}")
        parts.append("Each named character performs that Who, Does, Move, and When. Do not replace those actions with a generic zoom.")
    return " ".join(parts)


def compact_move_prompt(prompt: str, limit: int = 1500) -> str:
    """Keep scene lead, On this line motion rows, and animate directive inside provider prompt limits."""
    text = " ".join(str(prompt or "").split())
    if len(text) <= limit:
        return text
    marker = "Animate this still."
    if marker in text:
        head, tail = text.split(marker, 1)
        tail = marker + tail
        if len(tail) >= limit - 120:
            return (head[:120].rstrip() + " " + tail)[:limit]
        keep_head = max(0, limit - len(tail) - 1)
        return (head[:keep_head].rstrip() + " " + tail).strip()[:limit]
    return text[:limit]


def assignment(look: str, finish: str, plan: str) -> dict:
    """The models and the clip for one look and one finish."""
    from app.services.overlay_styles import finish_file

    from app.services.overlay_styles import look_source, picture_look

    source = look_source(look)
    picture = picture_look(look)
    drawn = source == "generate"
    return {
        "plan": plan_model(plan),
        "still": STILL_MODELS[0] if drawn else "",
        "still_fallback": list(STILL_MODELS[1:]) + [CLOUDFLARE_STILL_MODEL, FLUX_MODEL] if drawn else [],
        "move": MOVE_MODELS[0] if picture else "",
        "move_fallback": list(MOVE_MODELS[1:]) if picture else [],
        "finish": finish_file(finish),
    }


def _under_test() -> bool:
    return bool(os.environ.get("PYTEST_CURRENT_TEST")) and os.environ.get("LOOK_MODELS_LIVE") != "1"


def generate_paper_cut(subject: str, action: str, dest: Path, context: dict | None = None, include_move: bool = True, seed: int = 0) -> dict | None:
    """Write a still, then a move. No still means the speaker stays."""
    if _under_test():
        return None
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    look = str((context or {}).get("look") or "paper_cut")
    prompt = " ".join(str((context or {}).get("prompt") or "").split()) or look_prompt(subject, action, {**(context or {}), "look": look})
    references = []
    extras = style_reference_paths() if look == "paper_cut" else []
    for path in list((context or {}).get("anchors") or []) + extras:
        if path and path not in references:
            references.append(path)
    still, still_note = _still(prompt, dest, references, seed=seed, look=look)
    if not still:
        return {"still": "", "error": still_note or "The graphic did not come back.", "prompt": prompt}
    move = animate(prompt, still["path"], dest / "move.mp4") if include_move else {"path": "", "model": "", "error": ""}
    return {
        "still": still["path"],
        "model": still["model"],
        "move": move.get("path") or "",
        "move_model": move.get("model") or "",
        "move_error": move.get("error") or "",
        "note": still_note if still.get("model") == FLUX_MODEL else "",
        "prompt": prompt,
    }


def _limit(exc: Exception) -> bool:
    text = str(exc)
    return "429" in text or "RESOURCE_EXHAUSTED" in text


def _invalid_key(exc: Exception) -> bool:
    text = str(exc)
    return "API_KEY_INVALID" in text or "API key not valid" in text or "401" in text or "403" in text


def _missing(exc: Exception) -> bool:
    text = str(exc)
    return "404" in text or "NOT_FOUND" in text or "not found" in text.lower()


def _google_keys() -> list:
    from app.core.config import provider_keys

    return provider_keys("GEMINI_API_KEY")


def _write_still(output_path: Path, raw) -> dict:
    if isinstance(raw, str):
        raw = base64.b64decode(raw)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(raw)
    return {"path": str(output_path)}


def _gemini_still(prompt: str, output_path: Path, references=None) -> tuple:
    run = _run_state()
    if run and run.get("gemini_image_error"):
        return None, str(run["gemini_image_error"])
    keys = _google_keys()
    if not keys:
        return None, "No picture key is set."
    try:
        from google import genai
        from google.genai import types
    except Exception:
        return None, "The online picture service is not available."
    contents = []
    for ref in list(references or [])[:4]:
        file = Path(ref)
        if not file.is_file():
            continue
        mime = "image/jpeg" if file.suffix.lower() in {".jpg", ".jpeg"} else "image/png"
        try:
            contents.append(types.Part.from_bytes(data=file.read_bytes(), mime_type=mime))
        except Exception:
            continue
    contents.append(prompt)
    limited = False
    invalid = False
    for api_key in keys:
        client = genai.Client(api_key=api_key)
        for model in STILL_MODELS:
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        response_modalities=["image"],
                        image_config=types.ImageConfig(aspect_ratio="9:16"),
                    ),
                )
            except Exception as exc:
                if _limit(exc):
                    limited = True
                    continue
                if _invalid_key(exc):
                    invalid = True
                    break
                continue
            for part in getattr(response, "parts", None) or []:
                inline = getattr(part, "inline_data", None)
                if not inline or not inline.data:
                    continue
                made = _write_still(output_path, inline.data)
                made["model"] = model
                return made, ""
    global _CURSOR_MISSED
    if run is not None:
        if run.get("cursor_missed"):
            cursor, cursor_note = None, "Cursor did not return a picture earlier in this run."
        else:
            cursor, cursor_note = _cursor_still(prompt, output_path)
            if not cursor:
                run["cursor_missed"] = True
                _CURSOR_MISSED = True
    elif _PICTURE_RUN and _CURSOR_MISSED:
        cursor, cursor_note = None, "Cursor did not return a picture earlier in this run."
    else:
        cursor, cursor_note = _cursor_still(prompt, output_path)
        if _PICTURE_RUN and not cursor:
            _CURSOR_MISSED = True
    if cursor:
        return cursor, ""
    if limited and len(keys) > 1:
        lead = "The online picture service is over its limit. The next saved key was tried."
    elif limited:
        lead = "The online picture service is over its limit."
    elif invalid:
        lead = "The saved Gemini picture key was rejected."
    else:
        lead = "The online picture service did not return a graphic."
    note = " ".join(part for part in (lead, cursor_note or "Cursor was tried after the saved keys.") if part)
    if run is not None and (limited or invalid):
        run["gemini_image_error"] = lead
    return None, note


def _provider_key(name: str) -> str:
    from app.core.config import get_provider_key

    return get_provider_key(name)


def _http():
    import requests

    return requests


def _still(prompt: str, dest: Path, references, seed: int = 0, look: str = "") -> tuple:
    """Google Gemini Image API -> Cloudflare Flux-2-dev -> Ultra Nano Banana (agy) -> Free Pollinations Flux."""
    notes = []
    still, note = _gemini_still(prompt, dest / "still.png", references)
    if still:
        return still, ""
    notes.append(note)
    cf_prompt = compact_still_prompt(prompt, look, limit=1200) if look else prompt
    still, note = _cloudflare_still(cf_prompt, dest / "still.png", references)
    if still:
        return still, ""
    notes.append(note)
    # Try Google AI Ultra Nano Banana (headless agy image-generator) BEFORE degraded free Pollinations flux.
    from app.services.nano_banana_pipeline import _agy_nano_banana_still

    still, note = _agy_nano_banana_still(cf_prompt, dest / "still_ultra.png", references, look=look)
    if still:
        return still, ""
    if note:
        notes.append(note)
    flux_prompt = compact_still_prompt(prompt, look, limit=650) if look else compact_still_prompt(prompt, "", limit=650)
    still, note = _flux_still(flux_prompt, dest / "still.jpg", seed=seed)
    if still:
        return still, " ".join(part for part in notes + [note] if part)
    notes.append(note)
    return None, " ".join(part for part in notes if part)


def _reference_png(path, size: int = 512) -> bytes | None:
    try:
        import io
        from PIL import Image
    except Exception:
        return None
    file = Path(path)
    if not file.is_file():
        return None
    try:
        image = Image.open(file).convert("RGB")
        image.thumbnail((size, size))
        canvas = Image.new("RGB", (size, size), (245, 240, 230))
        canvas.paste(image, ((size - image.width) // 2, (size - image.height) // 2))
        buffer = io.BytesIO()
        canvas.save(buffer, format="PNG")
        return buffer.getvalue()
    except Exception:
        return None


def _cloudflare_still(prompt: str, output_path: Path, references=None) -> tuple:
    run = _run_state()
    if run and run.get("cloudflare_error"):
        return None, str(run["cloudflare_error"])
    account = _provider_key("CLOUDFLARE_ACCOUNT_ID")
    token = _provider_key("CLOUDFLARE_API_TOKEN")
    if not account or not token or "/" in account:
        return None, "No Cloudflare account is saved."
    fields = {
        "prompt": (None, prompt[:4000]),
        "width": (None, "1080"),
        "height": (None, "1920"),
        "steps": (None, "8"),
    }
    for index, ref in enumerate(list(references or [])[:4]):
        raw = _reference_png(ref)
        if raw:
            fields[f"input_image_{index}"] = ("ref.png", raw, "image/png")
    url = f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/{CLOUDFLARE_STILL_MODEL}"
    try:
        response = _http().post(url, headers={"Authorization": f"Bearer {token}"}, files=fields, timeout=90)
    except Exception:
        return None, "Cloudflare took too long."
    if response.status_code in {401, 403}:
        msg = "The Cloudflare token was not accepted."
        if run is not None:
            run["cloudflare_error"] = msg
        return None, msg
    if response.status_code == 429:
        msg = "Cloudflare is over its limit."
        if run is not None:
            run["cloudflare_error"] = msg
        return None, msg
    raw = _cloudflare_bytes(response)
    if not raw or len(raw) < 32:
        return None, "Cloudflare did not return a picture."
    made = _write_still(output_path, raw)
    made["model"] = CLOUDFLARE_STILL_MODEL
    return made, ""


def _cloudflare_bytes(response) -> bytes | None:
    kind = response.headers.get("content-type", "")
    if "image" in kind and response.content:
        return response.content
    try:
        body = response.json()
    except Exception:
        return None
    if not isinstance(body, dict):
        return None
    result = body.get("result")
    image = result.get("image") if isinstance(result, dict) else result
    if not isinstance(image, str) or len(image) < 32:
        return None
    try:
        return base64.b64decode(image)
    except Exception:
        return None


def animate(prompt: str, still_path, output_path: Path) -> dict:
    """Google Gemini Veo on the saved Gemini keys. Cloudflare makes pictures only."""
    if _under_test():
        return {"error": "The move is not asked during a test."}
    made = _veo_move(prompt, output_path, still_path)
    if made.get("path"):
        return made
    return {"error": made.get("error") or "The move did not come back, so this line keeps the graphic."}


def paper_move_filter(rows, frames: int) -> str:
    """The paper still follows the Move on this line: walk, wave, rise, leave, or hold."""
    text = " ".join(
        f"{(row or {}).get('move') or ''} {(row or {}).get('does') or ''}"
        for row in (rows or [])
        if isinstance(row, dict)
    ).lower()
    frames = max(36, int(frames or 36))
    if any(word in text for word in ("walk", "across", "enter", "slide")):
        zoom = f"zoompan=z='1.06':x='(iw-iw/zoom)*on/{frames}':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920:fps=30"
    elif "wave" in text or "greet" in text:
        zoom = f"zoompan=z='1.04':x='iw/2-(iw/zoom/2)+12*sin(on/3)':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920:fps=30"
    elif any(word in text for word in ("rise", "stand", "get up")):
        zoom = f"zoompan=z='1.06':x='iw/2-(iw/zoom/2)':y='(ih-ih/zoom)*(1-on/{frames})':d={frames}:s=1080x1920:fps=30"
    elif any(word in text for word in ("drift", "leave", "goodbye")):
        zoom = f"zoompan=z='1.05':x='(iw-iw/zoom)*(1-on/{frames})':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920:fps=30"
    else:
        zoom = f"zoompan=z='min(zoom+0.0012,1.08)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920:fps=30"
    return f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,{zoom},format=yuv420p"


def animate_paper_still(still_path, output_path: Path, seconds: float = 3.2, rows=None) -> dict:
    """Move the still itself from the On this line rows. The overlay keeps the selected look."""
    if _under_test():
        return {"error": "The paper move is not drawn during a test."}
    import subprocess

    still = Path(still_path) if still_path else None
    output_path = Path(output_path)
    if not still or not still.is_file():
        return {"error": "The paper still is not on disk, so this line keeps the graphic."}
    span = max(1.2, min(float(seconds or 3.2), 4.0))
    frames = max(36, int(round(span * 30)))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    command = [
        "ffmpeg", "-y", "-loop", "1", "-i", str(still),
        "-vf",
        paper_move_filter(rows, frames),
        "-frames:v", str(frames), "-an", str(output_path),
    ]
    try:
        completed = subprocess.run(command, capture_output=True, text=True, timeout=60)
    except Exception:
        return {"error": "The paper move took too long, so this line keeps the graphic."}
    if completed.returncode != 0 or not output_path.is_file() or output_path.stat().st_size < 1000:
        return {"error": "The paper move did not write, so this line keeps the graphic."}
    return {"path": str(output_path), "model": "paper"}


def _flux_wait(response) -> float:
    """The free backup allows one picture, then asks for a short wait."""
    header = str((getattr(response, "headers", None) or {}).get("Retry-After") or "").strip()
    if header.isdigit():
        return min(60, max(1, int(header)))
    text = ""
    try:
        payload = response.json()
        text = str(((payload or {}).get("error") or {}).get("message") or "")
    except Exception:
        text = str(getattr(response, "text", "") or "")
    digits = "".join(ch if ch.isdigit() else " " for ch in text).split()
    if "Retry after" in text and digits:
        return min(60, max(1, int(digits[0])))
    return 45


def _flux_still(prompt: str, output_path: Path, seed: int = 0) -> tuple:
    try:
        import requests
    except Exception:
        return None, "The backup picture service is not available."
    encoded = requests.utils.quote(prompt)
    if not seed:
        seed = sum(output_path.as_posix().encode()) % 100000 or 1
    url = f"https://image.pollinations.ai/prompt/{encoded}?width=720&height=1280&model=flux&nologo=true&seed={int(seed)}"
    run = _run_state()
    in_batch = bool(run is not None or _PICTURE_RUN)
    max_attempts = 2 if in_batch else 4
    timeout_sec = 30 if in_batch else 45
    response = None
    for attempt in range(max_attempts):
        try:
            response = requests.get(url, timeout=timeout_sec)
        except Exception:
            if attempt < max_attempts - 1:
                time.sleep(4 if in_batch else 8)
                continue
            return None, "The backup picture service took too long."
        if response.status_code in {402, 403, 429, 503} and attempt < max_attempts - 1:
            wait = _flux_wait(response) if response.status_code in {402, 403, 429} else 6
            time.sleep(min(wait, 15) if in_batch else wait)
            continue
        break
    if response is None:
        return None, "The backup picture did not come back."
    if response.status_code in {402, 403}:
        return None, "The backup picture service is not accepting pictures."
    if response.status_code == 503:
        return None, "The backup picture service is not available."
    if response.status_code != 200 or "image" not in response.headers.get("content-type", ""):
        return None, "The backup picture did not come back."
    if len(response.content) < 5000:
        return None, "The backup picture did not come back."
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(response.content)
    _strip_backup_mark(output_path)
    return {"path": str(output_path), "model": FLUX_MODEL}, ""


def _strip_backup_mark(path: Path) -> None:
    """The free backup prints a corner mark. Cut that strip so the still can stay on the line."""
    try:
        from PIL import Image
    except Exception:
        return
    try:
        image = Image.open(path)
        width, height = image.size
        cut = max(28, int(height * 0.05))
        if width < 32 or height - cut < 32:
            return
        cropped = image.crop((0, 0, width, height - cut))
        suffix = path.suffix.lower()
        if suffix in {".jpg", ".jpeg"}:
            cropped.convert("RGB").save(path, quality=92)
        else:
            cropped.save(path)
    except Exception:
        return


def _cursor_key() -> str:
    from app.core.config import reload_env

    reload_env()
    return os.getenv("CURSOR_API_KEY", "").strip()


def _cursor_still(prompt: str, output_path: Path) -> tuple:
    """Ask the configured Cursor model after the Gemini keys. A text reply is not a graphic."""
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return None, ""
    key = _cursor_key()
    model = os.getenv("CURSOR_MODEL", "composer-2.5").strip() or "composer-2.5"
    if len(key) < 8:
        return None, "No Cursor key is saved."
    try:
        import tempfile
        import threading
        from cursor_sdk import Agent, AgentOptions, LocalAgentOptions
    except Exception:
        return None, "Cursor could not be started."
    with tempfile.TemporaryDirectory(prefix="cursor-still-") as folder:
        options = AgentOptions(api_key=key, model=model, tools=[], local=LocalAgentOptions(cwd=folder))
        holder = {}

        def run():
            try:
                holder["result"] = Agent.prompt(
                    "Reply with one PNG as base64 only, no words. Draw the selected look from this prompt. " + prompt[:800],
                    options,
                )
            except Exception as exc:
                holder["error"] = exc

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        thread.join(25)
        if thread.is_alive():
            return None, f"Cursor ({model}) took too long and did not return a picture."
        if holder.get("error") or getattr(holder.get("result"), "status", None) != "finished":
            return None, f"Cursor ({model}) did not return a picture."
        text = str(getattr(holder.get("result"), "result", "") or "")
    raw = _png_from_text(text)
    if not raw:
        return None, f"Cursor ({model}) was asked and returned words, not a picture."
    made = _write_still(output_path, raw)
    made["model"] = model
    return made, ""


def _png_from_text(text: str) -> bytes | None:
    import re
    match = re.search(r"(iVBORw0KGgo[A-Za-z0-9+/=\s]{80,})", text or "")
    if not match:
        return None
    try:
        raw = base64.b64decode("".join(match.group(1).split()))
    except Exception:
        return None
    if raw.startswith(b"\x89PNG") and len(raw) > 32:
        return raw
    return None


def _veo_move(prompt: str, output_path: Path, still_path=None) -> dict:
    run = _run_state()
    if run and run.get("veo_error"):
        return {"error": str(run["veo_error"])}
    keys = _google_keys()
    if not keys:
        return {"error": "No picture key is set, so this line keeps the graphic."}
    try:
        import time
        from google import genai
        from google.genai import types
    except Exception:
        return {"error": "The move service is not available, so this line keeps the graphic."}
    image = None
    still = Path(still_path) if still_path else None
    if still and still.is_file():
        try:
            image = types.Image.from_file(location=str(still))
        except Exception:
            image = None
    limited = False
    missing = False
    for api_key in keys:
        client = genai.Client(api_key=api_key)
        for model in MOVE_MODELS:
            try:
                source = types.GenerateVideosSource(prompt=prompt, image=image) if image else types.GenerateVideosSource(prompt=prompt)
                operation = client.models.generate_videos(
                    model=model,
                    source=source,
                    config=types.GenerateVideosConfig(number_of_videos=1, duration_seconds=4),
                )
                polls = 0
                while not operation.done and polls < 20:
                    time.sleep(4)
                    operation = client.operations.get(operation)
                    polls += 1
                videos = getattr(getattr(operation, "response", None), "generated_videos", None) or []
                if not operation.done or not videos:
                    continue
                video_obj = videos[0].video
                raw = getattr(video_obj, "video_bytes", None) or client.files.download(file=video_obj.uri)
                if not raw:
                    continue
                output_path.parent.mkdir(parents=True, exist_ok=True)
                output_path.write_bytes(raw)
                return {"path": str(output_path), "model": model}
            except Exception as exc:
                if _limit(exc) or _invalid_key(exc):
                    limited = True
                    break
                if _missing(exc):
                    missing = True
                    continue
                continue
    if limited and missing:
        msg = "Every saved picture key is over its limit or does not have the move model, so this line keeps the graphic."
        if run is not None:
            run["veo_error"] = msg
        return {"error": msg}
    if limited:
        msg = "The move service is over its limit on every saved key, so this line keeps the graphic."
        if run is not None:
            run["veo_error"] = msg
        return {"error": msg}
    if missing:
        msg = "The move model is not available on the saved keys, so this line keeps the graphic."
        if run is not None:
            run["veo_error"] = msg
        return {"error": msg}
    return {"error": "The move did not come back, so this line keeps the graphic."}
