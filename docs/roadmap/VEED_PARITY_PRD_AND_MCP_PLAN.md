# VEED.io Competitive Analysis, Product Requirements Document (PRD), Required Skills & Multi-Agent MCP Implementation Plan

**Project:** DaVinci Resolve AI Editing Companion (`/data/developer/oonex/video-generation-tool`)  
**Benchmark:** [VEED.io](https://www.veed.io/) (All-in-One AI Video Studio)  
**Date:** December 30, 2026  

---

## 1. Current Project Audit (Baseline Capabilities)

Based on a full audit of the repository (12 FastAPI routers, 65+ backend services, React + Vite frontend, Remotion `1080×1920` renderer, FFmpeg export pipeline, and dual-transport MCP `2025-03-26` server):

### What Is Already Strong (Including Unfair Advantages Over VEED.io)
| Domain | Current Implementation | Competitive Edge vs. VEED.io |
| --- | --- | --- |
| **13 Story Looks + Look Trainer** | `overlay_styles.py`, `look_models.py`, `LookTrainer.tsx` (`paper_cut`, `flat_vector`, `kinetic`, `whiteboard`, `stock`, `clay`, `anime`, `comic`, `collage`, `infographic`, `cinematic`, `watercolor`, `y2k_scrapbook`) | **Stronger than VEED:** Story-wide 3-Layer Visual Lock (Style DNA + Character Bible + Mapped Cast) keeps characters consistent across every beat — VEED generates isolated clips. |
| **Ultra Multi-Model Creative Routing** | `editorial_planner.py` (`agy_json` / `ultra_json`: Claude Opus 5.5 for story, Claude Sonnet 5.5 for visual direction & motion cards, Gemini Neon & direct Gemini Flash fallbacks) | **Lower cost & higher craft:** Runs on Google AI Ultra quota at \$0 marginal API cost with automatic per-family circuit breakers. |
| **Universal 4-Gate Vision QA + Self-Healing Fallbacks** | `compare_tracks.py`, `nano_banana_pipeline.py`, `fallback_policy.py` (`letters`, `grid`, `wrong_look`, `wrong_subject` + Gemini → Cloudflare → Headless Ultra Nano Banana → Free Flux → Last-Resort `stock_styled` / `look_card`) | **Stronger QA:** Automatically rejects off-topic anime/portrait slop and guarantees zero blank dead stretches. |
| **Face-Safe 4-Mode Overlay System** | `overlay_styles.py` (`full_cutaway`, true face-centered `split_50_50`, `floating_card`, speaker A-roll), `VideoViewer.tsx`, `LookEffect.tsx` | **Stronger safety:** Automatically detects `speaker_head_band` and reframes the bottom 50% split so graphics never cover the speaker's face. |
| **Local Remotion Motion Engine + DaVinci Bridge** | `remotion/src/ShortForm.tsx` (`y2k_zine` 4-layer 10 fps, `paper_card` 12 fps, `comic_ink`, `whiteboard` wipe), `davinci_bridge.py`, `fusion_code_synthesizer.py` | **Unique pro workflow:** Local \$0 `1080×1920` MP4 animation rendering + DaVinci Resolve round-trip export (VEED is browser-locked). |
| **Acoustic Subtitles & Hinglish/Hindi Translation** | `transcription_service.py` (Whisper), `translation_service.py` (Gemini + offline NLLB + learned mapping memory), `CaptionReview.tsx` | **Stronger multilingual control:** Acoustic syllable sync + learned custom translation mappings. |
| **Licensed Music, Local SFX & Brand Film Studio** | `music_service.py` (Openverse CC0/CC-BY), `automatic_sfx.py`, `brand_video/`, `studio/` (Claude/Gemini film designer & remixer) | Solid foundation for full end-to-end automated video creation. |
| **Open Dual-Transport MCP Server** | `mcp_server.py`, `mcp/video_pipeline_mcp.py` (Stdio), `backend/app/api/mcp.py` (Streamable HTTP `POST /mcp`) — 11 tools, 7 resources, 2 prompts | **Unique platform moat:** Any external AI agent (Antigravity, Cursor, Claude Code, Codex, Windsurf) can operate the exact same pipeline reproducibly. |

---

## 2. VEED.io Feature Benchmark & Gap Analysis

| # | VEED.io Capability | Current Project Status | Gap & What Should Be Implemented | Priority |
| --- | --- | --- | --- | --- |
| 1 | **Magic Cut** (auto-remove silences, pauses, "ums/ahs", bad takes) | **Missing** (manual merge/divide only) | Build acoustic VAD + Whisper word-gap + filler-word detector with non-destructive cut list, jump-cut crossfade, and 1-click preview/undo. | **P0** |
| 2 | **Clean Audio & Mastering** (denoise, hum removal, `-14 LUFS`, music auto-ducking) | **Partial** (Openverse music + local SFX exist; no speech denoise/ducking) | Add 1-click speech voice isolation (`rnnoise`/Demucs/FFmpeg `afftdn` + `loudnorm` `-14 LUFS` + sidechain music ducking under speech). | **P0** |
| 3 | **AI Clips (Long-to-Short Viral Clipper)** | **Missing** (assumes short input) | Build long-video analyzer (10–90 min → top 5–10 scored 30–75s viral segments with hook score, virality rationale, auto-reframe, and 1-click spawn into Story projects). | **P0** |
| 4 | **One-Click Multi-Aspect Resize & Smart Auto-Reframe** (`9:16`, `16:9`, `1:1`, `4:5`) | **Partial** (hardcoded `9:16` `1080×1920` in Remotion & overlay boxes) | Generalize `overlay_styles.py`, `ShortForm.tsx`, `VideoViewer.tsx`, and FFmpeg export to support `9:16`, `16:9`, `1:1`, and `4:5` with active-speaker face tracking. | **P0** |
| 5 | **Brand Kits & Reusable Templates** | **Partial** (`BrandVideoModal` scrapes URLs; no persistent Brand Kit store) | Build multi-Brand Kit CRUD (logos, color palettes, custom fonts, default Story Look, caption preset, intro/outro bumpers, saved project templates). | **P1** |
| 6 | **Conversational AI Editing Agent (Chat-to-Edit Timeline)** | **Partial** (exists only inside `studio/` film remix, not main talking-head editor) | Add a prompt bar in the main editor backed by MCP tools: *"Remove silences, switch to Y2K scrapbook, add upbeat lofi at -20dB, make captions yellow Hormozi."* | **P1** |
| 7 | **AI Voiceover (TTS), Voice Dubbing & Lip-Sync** | **Partial** (text translation exists; audio stays original language) | Add multi-language TTS narration (Edge-TTS / Gemini TTS / ElevenLabs BYOK), speech-timing-matched audio dubbing (retaining ambient bed), and optional lip-sync plugin. | **P1** |
| 8 | **Video Background Remover & True Subject Matting** | **Partial** (`BehindSpeakerTitle.tsx` & `subject_layers.py` exist, need robust matte) | Add fast foreground alpha matting (Robust Video Matting / MediaPipe Selfie Segmentation) for crisp background swap, behind-speaker titles, and cutout overlays. | **P1** |
| 9 | **Retention Micro-Widgets & Caption Export** (progress bars, waveforms, timers, auto-emojis, `.srt`/`.vtt`) | **Partial** (karaoke captions exist; no progress bar, waveform, emoji injection, or `.srt`/`.vtt` download) | Add Remotion + FFmpeg progress bar, audio waveform visualizer, beat countdown timer, contextual caption emojis, and `.srt`/`.vtt`/`.ass` export. | **P1** |
| 10 | **Browser Screen + Webcam Recorder & Teleprompter** | **Missing** (upload-only) | Add in-browser `MediaRecorder` (`getDisplayMedia` + `getUserMedia`) with auto-scrolling teleprompter overlay feeding straight into a new project. | **P2** |
| 11 | **Shareable Review Links & Timestamped Team Comments** | **Partial** (`EditorialFeedbackModal` is local-only) | Add shareable read/review links with frame-accurate timestamp comments, approval states, and version comparison across Story 1..N. | **P2** |
| 12 | **Eye Contact AI & AI Avatars** | **Missing** | Add optional pluggable GPU/API provider module (e.g., LivePortrait / HeyGen / Hedra BYOK) behind a clean MCP provider adapter — never hard-coupled to core pipeline. | **P3** |

---

## 3. Detailed Product & Technical Requirements Document (PRD / SRS)

### 3.1 Product Vision & Positioning
Transform the **DaVinci Resolve AI Editing Companion** into an **Open, Agent-Native VEED.io Alternative** that combines:
- VEED.io's effortless browser-first workflow (**Magic Cut, Clean Audio, AI Clips, Multi-Aspect Resize, Brand Kits, Voice Dubbing, Chat-to-Edit**), with
- Our unique studio advantages (**13 Consistent Story Looks, Ultra Claude + Nano Banana orchestration, 4-Gate Vision QA, Face-Safe 4-Mode Overlays, local \$0 Remotion engine, DaVinci Resolve bridge, and open MCP control plane**).

### 3.2 Target Personas
1. **Solo Short-Form Creator / Educator:** Uploads raw talking-head video (or records with teleprompter), wants dead air stripped, crisp voice audio, Hormozi captions, and look-consistent illustrated overlays in < 3 minutes.
2. **Agency / Social Media Team:** Manages 5–20 clients using locked **Brand Kits**, repurposes 1-hour podcasts into 10 branded shorts across `9:16` / `16:9` / `1:1`, and shares review links with clients.
3. **Pro Editor / AI Automation Engineer:** Runs headless batch pipelines via **MCP** (`POST /mcp` or Stdio) and exports either finished MP4s or DaVinci Resolve timelines for final grading.

### 3.3 Functional Requirements

#### FR-01: Magic Cut (Automated Silence, Filler-Word & Bad-Take Cleanup)
- **FR-01.1:** Detect silent spans (`> 0.45s` configurable, default `-36 dB` noise floor) using FFmpeg `silencedetect` + WebRTC/Silero VAD, cross-checked against Whisper word timestamps.
- **FR-01.2:** Detect spoken filler words (`um`, `uh`, `like`, `you know`, Hindi fillers `matlab`, `uhh`) and repeated false-start takes via Ultra Claude (`claude-sonnet-5-5-low`) over word-level transcript.
- **FR-01.3:** Store cuts **non-destructively** as `project.edit_cuts: [{start, end, kind: "silence"|"filler"|"retake", enabled: bool}]` so captions, graphics, and timeline stay synced and any cut can be toggled/undone in UI.
- **FR-01.4:** Render smooth `25ms` audio crossfades at every cut boundary during preview & FFmpeg export to eliminate clicks/pops.
- **API:** `POST /api/media/{id}/magic-cut/analyze`, `POST /api/media/{id}/magic-cut/apply`.

#### FR-02: Clean Audio & Broadcast Audio Mastering
- **FR-02.1:** One-click voice cleanup pipeline (`POST /api/media/{id}/clean-audio`): spectral noise suppression (`rnnoise` / FFmpeg `arnndn` or `afftdn`), high-pass rumble filter (`80 Hz`), de-esser, gentle vocal compressor, and EBU R128 loudness normalization (`-14 LUFS`, true peak `-1.0 dBTP`).
- **FR-02.2:** Automatic music sidechain ducking: when background music (`music_service.py`) is active, duck music `-14 dB` during speech segments (`attack 80ms`, `release 350ms`) and swell smoothly during pauses.
- **FR-02.3:** Store processed voice stem at `assets/clean_voice.wav` with instant A/B toggle (`Original Audio` vs. `Clean Audio`) in `VideoViewer.tsx`.

#### FR-03: AI Clips (Long-to-Short Viral Repurposing Engine)
- **FR-03.1:** Accept long-form video (`5–120 min`) via upload or local path; transcribe with Whisper (`faster-whisper` batched) and segment by topic boundaries.
- **FR-03.2:** Score candidate 25–75s clips using Ultra Claude Opus 5.5 on **Hook Strength (0–100)**, **Narrative Completeness**, **Emotional/Insight Peak**, and **Visual Potential**.
- **FR-03.3:** Return ranked clip cards with suggested title, hook quote, start/end timestamps, and 1-click **"Open as Short Project"** that trims media, preserves captions, runs Magic Cut + Clean Audio, and opens Choose Look.
- **API:** `POST /api/projects/{id}/ai-clips/extract`, `POST /api/projects/{id}/ai-clips/{clip_id}/promote`.

#### FR-04: Multi-Aspect Resize & Active-Speaker Auto-Reframe
- **FR-04.1:** Support aspect ratios `9:16` (`1080×1920`), `16:9` (`1920×1080`), `1:1` (`1080×1080`), and `4:5` (`1080×1350`) in `ProjectSettings.aspect_ratio`.
- **FR-04.2:** Track active speaker face bounding box (`head_band` + horizontal `face_center_x`) smoothly per shot using smoothed pan keyframes (no jitter) so landscape interviews reframe cleanly into `9:16` vertical.
- **FR-04.3:** Parameterize `overlay_styles.py` (`overlay_layout_box`), `ShortForm.tsx` (`calculateShortForm`), `VideoViewer.tsx`, `LookEffect.tsx`, and `burnin_renderer.py` to compute aspect-aware safe zones and face-safe `split_50_50` / `floating_card` geometry for all 4 aspect ratios.

#### FR-05: Brand Kits & Reusable Project Templates
- **FR-05.1:** Persistent Brand Kit entity (`backend/brand_kits/<kit_id>.json`): `name`, `logos` (light/dark PNG/SVG + placement corner/opacity), `colors` (`primary`, `secondary`, `accent`, `bg`, `text`), `fonts` (Google Fonts + custom uploaded `.ttf`/`.otf`), `default_look`, `default_caption_style`, `intro_clip`, `outro_clip`.
- **FR-05.2:** Applying a Brand Kit to a project overrides caption styling, watermark/logo layer, fallback card palette accents, and optional intro/outro bumpers in 1 click.
- **FR-05.3:** Save any configured project layout (look + finish + caption preset + music mood + overlay layout rules) as a reusable **Template** (`backend/templates/<tpl_id>.json`).
- **API:** `GET/POST/PUT/DELETE /api/brand-kits`, `POST /api/projects/{id}/apply-brand-kit/{kit_id}`, `GET/POST /api/templates`.

#### FR-06: Conversational AI Editing Copilot (Chat-to-Edit)
- **FR-06.1:** Collapsible Copilot drawer in the main editor accepting natural-language instructions (e.g., *"Cut dead air, use Y2K scrapbook on hooks, switch captions to bold white with lime highlight, add upbeat music"*).
- **FR-06.2:** Powered by Ultra Claude Sonnet 5.5 calling our own **MCP Server tools** (`video-generation-pipeline`) in a bounded tool-call loop with dry-run plan preview and full Undo/Redo (`pushHistory`) support.
- **API:** `POST /api/projects/{id}/copilot/command`.

#### FR-07: AI Voiceover (TTS) & Multi-Language Audio Dubbing
- **FR-07.1:** Text-to-Speech narration (`POST /api/media/{id}/tts`) supporting free local/Edge TTS + Gemini TTS + optional ElevenLabs BYOK (`ELEVENLABS_API_KEY`) for faceless/brand videos and beat voiceovers.
- **FR-07.2:** Audio Dubbing (`POST /api/media/{id}/dub`): separates vocals from background music/ambience (Demucs/FFmpeg), translates transcript while matching syllable duration (`±10%`), synthesizes target-language voice aligned to original beat timestamps, and remixes over the preserved ambient track.

#### FR-08: Video Background Removal & Subject Matting
- **FR-08.1:** Generate per-frame foreground alpha matte (`assets/subject_matte.mp4`) via Robust Video Matting / MediaPipe Selfie Segmentation on speaker clips.
- **FR-08.2:** Power three creator features: (a) solid/gradient/custom background replacement, (b) crisp **Behind-Speaker Kinetic Titles** (`BehindSpeakerTitle.tsx` + FFmpeg export parity), and (c) Y2K Scrapbook cutout stickers of the actual speaker!

#### FR-09: Retention Micro-Widgets & Universal Subtitle Export
- **FR-09.1:** Add toggleable retention overlays rendered identically in preview, Remotion, and FFmpeg export: animated **Progress Bar** (top/bottom edge, brand-colored), **Audio Waveform Visualizer** (reacting to RMS amplitude), and **Beat Countdown / Chapter Pill**.
- **FR-09.2:** Add optional contextual **Auto-Emoji** injection on highlighted karaoke words.
- **FR-09.3:** Add 1-click subtitle downloads: `GET /api/subtitles/{id}/export?format=srt|vtt|ass|json`.

#### FR-10: Browser Recorder & Teleprompter
- **FR-10.1:** In-browser recording modal supporting Webcam, Screen, or Picture-in-Picture (Screen + Webcam bubble) via WebRTC `MediaRecorder` (`webm` → server FFmpeg transmux to MP4).
- **FR-10.2:** Built-in **Teleprompter** overlay with adjustable font size, scroll speed (WPM), mirror toggle, and automatic script-to-caption alignment upon recording stop.

#### FR-11: Shareable Review Links & Version Collaboration
- **FR-11.1:** Generate tokenized shareable review URLs (`/review/{token}`) allowing stakeholders to watch rendered Story versions, drop frame-accurate timestamp comments, and click **Approve / Request Changes**.
- **FR-11.2:** Sync review comments directly into `EditorialFeedbackModal` and optional Copilot auto-fix actions.

#### FR-12: Optional Pluggable Eye Contact & AI Avatar Providers (P3)
- **FR-12.1:** Define a clean provider adapter interface (`avatar_provider.py`, `gaze_provider.py`) with circuit breakers and zero core dependency, allowing opt-in connection to GPU local models or BYOK APIs (HeyGen / LivePortrait / Hedra) when keys are configured.

---

### 3.4 Non-Functional Requirements (NFRs)
| ID | Category | Requirement |
| --- | --- | --- |
| **NFR-01** | **Performance** | Magic Cut analysis < 8s for a 2-min video; Clean Audio < 10s; Preview scrubs at 30 fps; Remotion per-beat render < 12s; full 60s burn-in export < 45s. |
| **NFR-02** | **Cost & Quota Resilience** | All core P0/P1 workflows run locally (FFmpeg, Whisper, Remotion, Pillow) or on Google AI Ultra (`agy` Claude/Gemini/Nano Banana) at \$0 marginal API fee; every external provider has a per-run circuit breaker and deterministic last-resort fallback (`fallback_policy.py`). |
| **NFR-03** | **Visual & Face Safety** | Zero overlap on `speaker_head_band` across all 4 aspect ratios and all 13 looks; 100% of generated stills pass 4-Gate Vision QA (`letters`, `grid`, `wrong_look`, `wrong_subject`). |
| **NFR-04** | **Preview-to-Export Parity** | Every visual feature (Magic Cut, Brand Kit, Progress Bar, Waveform, Face-Safe 50/50 split, Behind-Speaker matte, 13 looks) MUST render identically in React preview, Remotion, and FFmpeg export. |
| **NFR-05** | **Agent & MCP Interoperability** | Every new capability MUST be registered in `fallback_policy.py` and exposed as a typed tool/resource on the `video-generation-pipeline` MCP server (both Stdio and Streamable HTTP `POST /mcp`). |
| **NFR-06** | **UI Design Consistency** | Maintain clean light-theme tokens (`bg-white`, `border-neutral-200`, `text-neutral-900`), non-destructive edit history (`pushHistory`), and explicit diagnostic failure reasons (no silent failures or 500 banners). |
| **NFR-07** | **Security & Privacy** | API keys stay strictly in `backend/.private/credentials.json` (never logged or returned in API/MCP payloads); shareable review links use signed opaque tokens with expiry; `GEMINI_API_KEY` is stripped from `agy` subprocesses. |

---

### 3.5 Phased Delivery Roadmap
- **Phase 1 (P0 — Core VEED Creator Parity, 2–3 weeks):** FR-01 Magic Cut, FR-02 Clean Audio & Auto-Ducking, FR-03 AI Clips (Long-to-Short), FR-04 Multi-Aspect Resize (`9:16` / `16:9` / `1:1` / `4:5`).
- **Phase 2 (P1 — Pro Studio & Growth, 2–3 weeks):** FR-05 Brand Kits & Templates, FR-06 Conversational AI Editing Copilot (MCP-backed), FR-07 TTS & Multi-Language Dubbing, FR-08 Subject Matting / Background Remover, FR-09 Retention Widgets & `.srt`/`.vtt` export.
- **Phase 3 (P2 — Capture & Team Review, 2 weeks):** FR-10 Browser Screen/Webcam Recorder + Teleprompter, FR-11 Shareable Review Links & Timestamped Comments.
- **Phase 4 (P3 — Optional Frontier Modules, 1–2 weeks):** FR-12 Pluggable Eye Contact AI & AI Avatar / Lip-Sync adapters.

---

## 4. Complete Catalog of Required Skills

### A. Existing Skills to Keep & Upgrade (6 Skills)
| Skill | Path | Required Upgrade |
| --- | --- | --- |
| `story-looks` | `.agents/skills/story-looks/SKILL.md` | Add multi-aspect framing tokens (`9:16`, `16:9`, `1:1`, `4:5`) and Brand Kit palette override hooks. |
| `shot-direction` | `.agents/skills/shot-direction/SKILL.md` | Support non-destructive Magic Cut timeline remapping and multi-aspect Face-Safe 4-Mode geometry. |
| `caption-transcription` | `.agents/skills/caption-transcription/SKILL.md` | Add filler-word tagging, `.srt`/`.vtt`/`.ass` export rules, and contextual auto-emoji hygiene. |
| `nano-banana-finish` | `.agents/skills/nano-banana-finish/SKILL.md` | Integrate seamlessly with MCP `generate_nano_banana_still` / `render_fallback_look_card` and Brand Kit accent tokens. |
| `remotion-agent` / `remotion-best-practices` | `.agents/skills/remotion-agent/SKILL.md` | Add multi-aspect compositions, Progress Bar, Audio Waveform, and Behind-Speaker matte layer patterns. |
| `ui-ux-review` | `.agents/skills/ui-ux-review/SKILL.md` | Enforce light-theme consistency across Copilot drawer, Brand Kit manager, AI Clips gallery, and Recorder/Teleprompter UI. |

### B. New Skills to Create (10 Domain Skills + Companion Always-On Rules)
| # | New Skill Name | Purpose & Trigger | Always-On Rule Companion |
| --- | --- | --- | --- |
| 1 | **`magic-cut-pacing`** | Silence/VAD thresholds, filler-word detection (English + Hindi/Hinglish), non-destructive cut remapping for captions/graphics, and `25ms` click-free audio crossfades. | `.cursor/rules/magic-cut-pacing.mdc` |
| 2 | **`audio-mastering`** | Voice isolation/denoising, `-14 LUFS` EBU R128 loudness normalization, de-essing, and sidechain music auto-ducking under speech. | `.cursor/rules/audio-mastering.mdc` |
| 3 | **`viral-clipper`** | Long-form transcript segmentation, hook/retention scoring rubrics, narrative completeness checks, and long-to-short project spawning. | — *(on-demand skill)* |
| 4 | **`multi-aspect-reframe`** | Active-speaker face tracking, smoothed horizontal/vertical pan keyframes, and aspect-aware safe zones across `9:16`, `16:9`, `1:1`, `4:5`. | `.cursor/rules/multi-aspect-reframe.mdc` |
| 5 | **`brand-kit-system`** | Brand Kit schema, custom font loading (React + Remotion + FFmpeg/Pillow), logo safe placement, and template serialization. | — *(on-demand skill)* |
| 6 | **`voice-dubbing-tts`** | Vocal/ambient stem separation, duration-matched translation, TTS provider routing (Edge/Gemini/ElevenLabs BYOK), and remix sync. | — *(on-demand skill)* |
| 7 | **`subject-matting-vfx`** | Foreground video alpha matting, edge feathering, behind-speaker title compositing, and speaker cutout sticker generation for Y2K/Collage looks. | — *(on-demand skill)* |
| 8 | **`copilot-mcp-orchestrator`** | Conversational Chat-to-Edit intent parsing, safe MCP tool planning, dry-run diff previews, and transactional Undo/Redo state updates. | `.cursor/rules/copilot-mcp-orchestrator.mdc` |
| 9 | **`capture-teleprompter`** | Browser `MediaRecorder` stream capture (webcam/screen/PiP), chunked upload, WebM→MP4 transmuxing, and teleprompter script-to-caption alignment. | — *(on-demand skill)* |
| 10 | **`parity-qa-verifier`** | Cross-surface verification checklist: pytest + Remotion `tsc` + Vite build + live frame extraction checking preview vs. Remotion vs. FFmpeg export parity. | `.cursor/rules/parity-qa-verifier.mdc` |

---

## 5. Multi-Agent MCP Architecture & Execution Plan

### 5.1 How Many Agents Are Needed?
**Total: 9 Specialized Agents** organized into **1 Coordinator + 7 Domain Specialist Agents + 1 Independent QA & Parity Gate Agent**, all communicating through the **Shared MCP Control Plane (`video-generation-pipeline`)**.

> [!TIP]
> Why **9 agents** (and not 2 or 20)? Each specialist owns a **strictly disjoint set of backend modules, frontend panels, and MCP tools**, allowing up to **4–5 agents to execute in parallel** with zero merge conflicts while keeping context windows tight and predictable.

```mermaid
flowchart TD
    User["Product Owner / Creator Prompt"] --> Coord["1. Chief Orchestrator Agent\n(Claude Opus 5.5 / Gemini Neon)"]
    Coord --> MCP["Shared MCP Control Plane\nvideo-generation-pipeline\n(Stdio + Streamable HTTP /mcp)"]

    MCP --> A2["2. Audio & Pacing Agent\n(Magic Cut + Clean Audio + Ducking)"]
    MCP --> A3["3. Viral Clipper & Reframe Agent\n(AI Clips + 9:16/16:9/1:1/4:5 Tracking)"]
    MCP --> A4["4. Story, Look & Visuals Agent\n(13 Looks + 4-Gate QA + Nano Banana)"]
    MCP --> A5["5. Motion, Matting & Export Agent\n(Remotion + Matting + Progress/Waveforms + FFmpeg)"]
    MCP --> A6["6. Voice, TTS & Dubbing Agent\n(TTS + Stem Split + Multi-Lang Dubbing)"]
    MCP --> A7["7. Brand Kit, Templates & Collab Agent\n(Brand Kits + Templates + Review Links)"]
    MCP --> A8["8. Frontend Studio & Copilot UI Agent\n(React UI + Chat-to-Edit + Recorder/Teleprompter)"]

    A2 --> QA["9. QA & Export Parity Verifier Agent\n(pytest + tsc + vite build + live frame checks)"]
    A3 --> QA
    A4 --> QA
    A5 --> QA
    A6 --> QA
    A7 --> QA
    A8 --> QA
    QA -->|"Pass / Gate Report"| Coord
```

### 5.2 Complete 9-Agent Roster, Model Routing & Ownership Boundaries

| # | Agent Name | Recommended Ultra Model | Primary Skills Loaded | Owned Modules / Files | MCP Tools Owned / Added |
| --- | --- | --- | --- | --- | --- |
| **1** | **Chief Orchestrator Agent** | `Claude Opus 5.5 (High)` or `Orchestrator (Neon)` | `copilot-mcp-orchestrator`, `shot-direction` | `backend/app/services/fallback_policy.py`, `backend/app/services/mcp_server.py`, `backend/app/api/mcp.py` | Coordinates phase execution, resolves cross-agent contracts, owns MCP tool registry & schema stability. |
| **2** | **Audio & Pacing Agent** | `Claude Sonnet 5.5 (Medium)` | `magic-cut-pacing`, `audio-mastering` | `backend/app/services/magic_cut.py`, `audio_mastering.py`, `music_service.py`, `automatic_sfx.py` | `analyze_magic_cut`, `apply_magic_cut`, `clean_project_audio`, `mix_music_with_ducking` |
| **3** | **Viral Clipper & Reframe Agent** | `Claude Opus 5.5 (Medium)` (scoring) + `Gemini Helium` (exec) | `viral-clipper`, `multi-aspect-reframe` | `backend/app/services/viral_clipper.py`, `spatial_framing_service.py`, `overlay_styles.py` | `extract_viral_clips`, `promote_clip_to_project`, `reframe_project_aspect`, `plan_overlay_layout` |
| **4** | **Story, Look & Visuals Agent** | `Claude Opus 5.5 (Medium)` + `Claude Sonnet 5.5` + `Nano Banana` | `story-looks`, `shot-direction`, `nano-banana-finish` | `tactile_explainer.py`, `look_models.py`, `compare_tracks.py`, `nano_banana_pipeline.py` | `list_story_looks`, `get_look_spec`, `build_scene_prompt`, `validate_still_qa`, `generate_nano_banana_still`, `render_fallback_look_card`, `get_nano_banana_queue`, `apply_scene_stills` |
| **5** | **Motion, Matting & Export Agent** | `Claude Sonnet 5.5 (High)` | `remotion-agent`, `subject-matting-vfx` | `remotion/src/ShortForm.tsx`, `remotion_render.py`, `motion_card.py`, `subject_layers.py`, `burnin_renderer.py`, `ffmpeg_encoder.py` | `get_motion_card`, `generate_subject_matte`, `configure_retention_widgets`, `render_export` |
| **6** | **Voice, TTS & Dubbing Agent** | `Claude Sonnet 5.5 (Medium)` | `voice-dubbing-tts`, `caption-transcription` | `backend/app/services/tts_dubbing.py`, `translation_service.py`, `transcription_service.py`, `backend/app/api/subtitles.py` | `generate_voiceover_tts`, `dub_project_audio`, `export_subtitles` |
| **7** | **Brand Kit, Templates & Collab Agent** | `Gemini Helium (High)` | `brand-kit-system` | `backend/app/services/brand_kits.py`, `templates_service.py`, `review_links.py`, `backend/app/api/brand_kits.py` | `list_brand_kits`, `apply_brand_kit`, `save_project_template`, `create_review_link` |
| **8** | **Frontend Studio & Copilot UI Agent** | `Claude Sonnet 5.5 (High)` | `ui-ux-review`, `capture-teleprompter`, `copilot-mcp-orchestrator` | `frontend/src/components/**` (Copilot drawer, Magic Cut controls, Brand Kit modal, AI Clips gallery, Aspect selector, Recorder + Teleprompter, Review page) | Consumes all backend REST + MCP Copilot endpoint (`POST /api/projects/{id}/copilot/command`). |
| **9** | **QA & Export Parity Verifier Agent** | `Gemini Neon (High)` | `parity-qa-verifier`, `story-looks`, `shot-direction` | `backend/tests/**` (read-only on app code; writes tests & verification reports) | Runs full `pytest`, Remotion `tsc`, Vite `npm run build`, live `/mcp` contract checks, and visual frame checks (face-safe + preview/export parity). |

### 5.3 MCP Control Plane Expansion (11 Existing Tools → 28 Unified Tools)
- **Existing 11 Tools (Already Live):** `list_story_looks`, `get_look_spec`, `get_fallback_policy`, `plan_overlay_layout`, `build_scene_prompt`, `get_motion_card`, `validate_still_qa`, `get_nano_banana_queue`, `apply_scene_stills`, `generate_nano_banana_still`, `render_fallback_look_card`.
- **Phase 1 MCP Additions (+7 Tools):** `analyze_magic_cut`, `apply_magic_cut`, `clean_project_audio`, `mix_music_with_ducking`, `extract_viral_clips`, `promote_clip_to_project`, `reframe_project_aspect`.
- **Phase 2 MCP Additions (+8 Tools):** `list_brand_kits`, `apply_brand_kit`, `save_project_template`, `generate_voiceover_tts`, `dub_project_audio`, `export_subtitles`, `generate_subject_matte`, `configure_retention_widgets`.
- **Phase 3 MCP Additions (+2 Tools):** `create_review_link`, `run_copilot_edit`.
- **New MCP Resources:** `pipeline://brand-kits`, `pipeline://templates`, `pipeline://aspect-safe-zones`, `pipeline://audio-standards`.

### 5.4 Phased Parallel Execution Strategy (Using Antigravity Subagents / `/teamwork` / `run_workflow`)

| Phase | Parallel Wave | Active Agents | Hard Exit Gate (Enforced by Agent 9) |
| --- | --- | --- | --- |
| **Phase 1 (P0)** | Wave 1A (Backend + MCP) | Agent 1 (MCP contracts) + Agent 2 (Magic Cut + Clean Audio) + Agent 3 (AI Clips + Multi-Aspect) + Agent 5 (Multi-Aspect Remotion/FFmpeg) | `pytest` 100% green; 4 aspect ratios render with 0% face overlap; audio hits `-14 LUFS` ± 1 dB; MCP tools live on `POST /mcp`. |
| **Phase 1 (P0)** | Wave 1B (Frontend UI) | Agent 8 (Magic Cut toggles, Clean Audio A/B, AI Clips modal, Aspect switcher) | `npm run build` 0 errors; live browser verification on `:5174`. |
| **Phase 2 (P1)** | Wave 2A (Backend + MCP) | Agent 5 (Subject Matting + Progress Bar/Waveform) + Agent 6 (TTS + Audio Dubbing + SRT/VTT) + Agent 7 (Brand Kits + Templates) | Unit + live render parity verified across React preview, Remotion, and FFmpeg export. |
| **Phase 2 (P1)** | Wave 2B (Copilot & UI) | Agent 1 + Agent 8 (Chat-to-Edit Copilot powered by all 26 MCP tools + Brand Kit & Dubbing UI) | End-to-end natural-language prompt edits a video cleanly with full Undo/Redo. |
| **Phase 3 (P2)** | Wave 3 (Capture & Review) | Agent 7 (Review Links API) + Agent 8 (WebRTC Recorder + Teleprompter + Review UI) | Recorded webcam+teleprompter video creates project, aligns captions, and exports cleanly. |
| **Phase 4 (P3)** | Wave 4 (Optional Plugins) | Agent 4 + Agent 5 (Pluggable Eye Contact & AI Avatar adapters behind `fallback_policy.py`) | Clean no-op/fallback when BYOK GPU/API keys are absent. |
