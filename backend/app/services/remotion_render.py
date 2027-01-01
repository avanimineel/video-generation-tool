"""Draw the short-form composition with Remotion. The words stay the captions. Sound stays on the FFmpeg export."""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path


def _run_remotion(root: Path, props: Path, output: Path, kind: str, timeout: float | None = 180) -> None:
    cli = root / "node_modules" / ".bin" / "remotion"
    if not cli.is_file():
        raise ValueError("Remotion is not installed.")
    command = [str(cli), "render" if kind == "video" else "still", "ShortForm", str(output), f"--props={props}", "--is-production=false"]
    license_key = os.getenv("REMOTION_LICENSE_KEY", "").strip()
    if license_key:
        command.append(f"--license-key={license_key}")
    completed = subprocess.run(command, cwd=root, capture_output=True, text=True, timeout=timeout)
    tail = "\n".join((completed.stderr or completed.stdout or "").strip().splitlines()[-8:])
    if completed.returncode != 0 or not output.is_file():
        raise ValueError(tail or "Remotion did not write the file.")


def render_line_move(state, beat: dict, online: dict, output: Path) -> dict:
    """Draw one line. The cloud story is already in the motion card. The caption stays the spoken line."""
    if os.getenv("PYTEST_CURRENT_TEST"):
        return {"error": "Remotion is not run during tests."}
    look = str(online.get("look") or "")
    still = Path(str(online.get("media_path") or ""))
    if look != "kinetic" and not still.is_file():
        return {"error": "The graphic is not on disk, so Remotion cannot draw the move."}
    root = Path(__file__).resolve().parents[3] / "remotion"
    project_id = str(getattr(state, "id", "") or "preview")
    index = int(beat.get("index") or 0)
    public = root / "public" / "line-stills"
    public.mkdir(parents=True, exist_ok=True)
    copied = public / f"{project_id}_{index}{still.suffix or '.png'}"
    start = float(beat.get("start") or 0)
    end = float(beat.get("end") or start)
    frames = max(36, min(240, int(round(max(end - start, 1.2) * 30))))
    spoken = " ".join(str(beat.get("text") or "").split())
    from app.services.motion_card import default_motion, look_motion_preset
    from app.services.overlay_styles import look_primary
    from app.services.shortform_pipeline import style_pack

    card = online.get("motion_card") if isinstance(online.get("motion_card"), dict) and online.get("motion_card") else default_motion(frames, look=look)
    preset = look_motion_preset(look)
    card = {**preset, **card, "look": look or card.get("look") or "flat_vector"}
    domain = getattr(getattr(state, "settings", None), "domain_profile", None)
    is_kinetic = look == "kinetic"

    composition = {
        "fps": 30,
        "width": 1080,
        "height": 1920,
        "durationInFrames": frames,
        "stylePack": style_pack(domain),
        "source": "",
        "story": {"hook": spoken, "claim": "", "proof": "", "story": "", "cta": ""},
        "captions": [{"text": spoken, "startMs": 0, "endMs": int(round(frames / 30 * 1000)), "timestampMs": 0, "confidence": None}] if is_kinetic else [],
        "tracks": [{
            "id": f"line_{index}",
            "template": "kinetic_typography" if is_kinetic else "scene_still",
            "from": 0,
            "durationInFrames": frames,
            "effect": look_primary(look) or look,
            "look": look or "flat_vector",
            "title": str(online.get("words") or spoken) if is_kinetic else "",
            "easing": "ease_out",
            "blend": "",
            "vfx": "",
            "endScale": (card.get("scale") or [1, 1.06])[1],
            "media": "" if is_kinetic else f"line-stills/{copied.name}",
            "move": "",
            "motion": card,
            "subject": str(online.get("subject") or ""),
            "rows": [
                {
                    "who": str(row.get("who") or ""),
                    "does": str(row.get("does") or ""),
                    "move": str(row.get("move") or "Hold"),
                    "when": str(row.get("when") or ""),
                    "ink": str(row.get("ink") or ""),
                }
                for row in (online.get("rows") or [])
                if isinstance(row, dict) and str(row.get("who") or "").strip()
            ],
        }],
    }
    props = output.parent / f"compare_{index}_remotion.json"
    try:
        if look != "kinetic":
            copied.write_bytes(still.read_bytes())
        output.parent.mkdir(parents=True, exist_ok=True)
        props.write_text(json.dumps(composition), encoding="utf-8")
        _run_remotion(root, props, output, "video", timeout=240)
    except Exception as exc:
        detail = " ".join(str(exc).split())
        return {"error": detail[:400] or "Remotion did not write the video."}
    finally:
        copied.unlink(missing_ok=True)
    if not output.is_file():
        return {"error": "Remotion did not write the video."}
    return {"path": str(output), "model": "remotion"}


def render_remotion(state, kind: str = "still") -> dict:
    from app.core.config import settings
    from app.services.shortform_pipeline import build_story, remotion_composition, style_pack

    kind = "video" if str(kind or "").strip().lower() == "video" else "still"
    project_id = str(getattr(state, "id", "") or "preview")
    captions = list(getattr(state, "captions", None) or [])
    domain = getattr(getattr(state, "settings", None), "domain_profile", None)
    composition = remotion_composition(state, list(getattr(state, "graphics", None) or []), build_story(captions), style_pack(domain))
    root = Path(__file__).resolve().parents[3] / "remotion"
    assets = settings.projects_dir / project_id / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    props = assets / "remotion_props.json"
    props.write_text(json.dumps(composition), encoding="utf-8")
    name = "remotion_composition.mp4" if kind == "video" else "remotion_frame.png"
    output = assets / name
    ingestion = dict(getattr(state, "ai_ingestion", None) or {})
    ingestion["remotion_export"] = {"status": "rendering", "kind": kind}
    state.ai_ingestion = ingestion
    try:
        _run_remotion(root, props, output, kind, timeout=None if kind == "video" else 180)
    except ValueError as exc:
        ingestion["remotion_export"] = {"status": "failed", "kind": kind, "detail": str(exc)}
        state.ai_ingestion = ingestion
        raise
    ready = {"status": "ready", "kind": kind, "url": f"/api/media/{project_id}/asset/{name}"}
    ingestion["remotion_export"] = ready
    state.ai_ingestion = ingestion
    return ready
