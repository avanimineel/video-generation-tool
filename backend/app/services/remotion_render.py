"""Draw the short-form composition with Remotion. The words stay the captions. Sound stays on the FFmpeg export."""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path


def render_remotion(state, kind: str = "still") -> dict:
    from app.core.config import settings
    from app.services.shortform_pipeline import build_story, remotion_composition, style_pack

    kind = "video" if str(kind or "").strip().lower() == "video" else "still"
    project_id = str(getattr(state, "id", "") or "preview")
    captions = list(getattr(state, "captions", None) or [])
    domain = getattr(getattr(state, "settings", None), "domain_profile", None)
    composition = remotion_composition(state, list(getattr(state, "graphics", None) or []), build_story(captions), style_pack(domain))
    root = Path(__file__).resolve().parents[3] / "remotion"
    cli = root / "node_modules" / ".bin" / "remotion"
    if not cli.is_file():
        raise ValueError("Remotion is not installed.")
    assets = settings.projects_dir / project_id / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    props = assets / "remotion_props.json"
    props.write_text(json.dumps(composition), encoding="utf-8")
    name = "remotion_composition.mp4" if kind == "video" else "remotion_frame.png"
    output = assets / name
    command = [str(cli), "render" if kind == "video" else "still", "ShortForm", str(output), f"--props={props}", "--is-production=false"]
    license_key = os.getenv("REMOTION_LICENSE_KEY", "").strip()
    if license_key:
        command.append(f"--license-key={license_key}")
    ingestion = dict(getattr(state, "ai_ingestion", None) or {})
    ingestion["remotion_export"] = {"status": "rendering", "kind": kind}
    state.ai_ingestion = ingestion
    completed = subprocess.run(command, cwd=root, capture_output=True, text=True, timeout=None if kind == "video" else 180)
    tail = "\n".join((completed.stderr or completed.stdout or "").strip().splitlines()[-8:])
    if completed.returncode != 0 or not output.is_file():
        ingestion["remotion_export"] = {"status": "failed", "kind": kind, "detail": tail or "Remotion did not write the file."}
        state.ai_ingestion = ingestion
        raise ValueError(ingestion["remotion_export"]["detail"])
    ready = {"status": "ready", "kind": kind, "url": f"/api/media/{project_id}/asset/{name}"}
    ingestion["remotion_export"] = ready
    state.ai_ingestion = ingestion
    return ready
