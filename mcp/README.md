# Video Generation Pipeline MCP Server (`video-generation-pipeline`)

Share the exact **13 Story Looks**, **Visual Lock & Positive Prompt Director**, **Universal 4-Gate Vision QA**, **Face-Safe 4-Mode Overlay Planner**, **Fallback & Last-Resort Override Matrix**, **Remotion Motion Cards**, and **Nano Banana Queue tools** with **any AI agent** (Antigravity, Cursor, Claude Code, Claude Desktop, Windsurf, Codex, or remote HTTP MCP clients) so every agent produces identical, studio-grade results.

---

## Transports

1. **Stdio (Local AI Agents):**
   ```bash
   /data/developer/oonex/video-generation-tool/.venv/bin/python3 /data/developer/oonex/video-generation-tool/mcp/video_pipeline_mcp.py
   ```
2. **Streamable HTTP (Remote / Web AI Agents — MCP 2025-03-26):**
   ```text
   http://<server-host>:8003/mcp
   ```
   - `GET /mcp` returns server capabilities and tool/resource discovery metadata.
   - `POST /mcp` accepts standard JSON-RPC 2.0 requests and batches.

---

## Quick Setup by AI Agent

### Antigravity CLI / App / IDE
```bash
agy mcp add --env PYTHONPATH=/data/developer/oonex/video-generation-tool/backend \
  video-generation-pipeline \
  /data/developer/oonex/video-generation-tool/.venv/bin/python3 \
  /data/developer/oonex/video-generation-tool/mcp/video_pipeline_mcp.py
```
Or connect over Streamable HTTP from another machine:
```bash
agy mcp add video-generation-pipeline http://<server-host>:8003/mcp
```

### Cursor / Claude Code / Codex / Windsurf
Pre-configured in this repository via:
- [`.mcp.json`](../.mcp.json) (Claude Code / Codex)
- [`.cursor/mcp.json`](../.cursor/mcp.json) (Cursor)
- [`.agents/mcp_config.json`](../.agents/mcp_config.json) (Antigravity)

For **Claude Desktop** or external machines using Streamable HTTP, add:
```json
{
  "mcpServers": {
    "video-generation-pipeline": {
      "url": "http://<server-host>:8003/mcp"
    }
  }
}
```

---

## Exposed Capabilities

### Resources (Read-Only Studio Ground Truth)
| URI | Contents |
| --- | --- |
| `pipeline://looks` | All 13 Story Looks (palettes, positive Style DNA, turnaround, reject rules, Remotion presets, overlay tokens) |
| `pipeline://fallbacks` | Full 6-stage Fallback & Universal Last-Resort Override Matrix (`look_card` / `stock_styled` / `speaker_punch`) |
| `pipeline://rules/overlay` | Face-Safe 4-Mode 9:16 Overlay Specification (`full_cutaway`, `split_50_50`, `floating_card`, speaker A-roll) |
| `pipeline://rules/qa` | Universal 4-Gate Vision QA (`letters`, `grid`, `wrong_look`, `wrong_subject`) & Prompt Hygiene Rules |
| `pipeline://skills/story-looks` | `.agents/skills/story-looks/SKILL.md` |
| `pipeline://skills/shot-direction` | `.agents/skills/shot-direction/SKILL.md` |
| `pipeline://skills/nano-banana-finish` | `.agents/skills/nano-banana-finish/SKILL.md` |
| `pipeline://roadmap/veed-parity` | Saved VEED.io Parity PRD, Skills & 9-Agent MCP Roadmap |
| `pipeline://looks/<look_id>/one-pager` *(×13)* | On-demand 1-Pager Look Bible for each of the 13 Story Looks (web references, 60/30/10 palette, Style DNA, Remotion/SFX recipe, 4-Gate QA rubric, fallback rule, decision scorecard) |

### Tools (Executable Studio Primitives)
- `list_story_looks()` — List all 13 looks with Remotion cadence, frameStyle, border token, and last-resort fallback.
- `get_look_spec(look_id, include_one_pager=False)` — Complete spec for one look (`y2k_scrapbook`, `paper_cut`, `flat_vector`, etc.), optionally including its full 1-Pager Look Bible Markdown.
- `get_fallback_policy(stage="all", look_id="")` — Ordered fallback chain + resolved last-resort override rule.
- `plan_overlay_layout(look_id, ...)` — Exact face-safe 9:16 layout box and `speaker_focus_y` reframe coordinate.
- `build_scene_prompt(look_id, subject, action, spoken, ...)` — Positive-only 60–90w image prompt + matching Remotion animation prompt.
- `get_motion_card(look_id, duration_frames, ...)` — Look-matched Remotion motion card (or Ultra Claude custom choreography when `use_llm=true`).
- `validate_still_qa(image_path, look_id, subject, action, spoken)` — Live 4-Gate Vision QA check.
- `get_nano_banana_queue(project_id="")` — Inspect pending/rejected scenes across projects.
- `apply_scene_stills(project_id, stills_by_index, render_remotion=True)` — Attach generated stills, render look-matched Remotion MP4s, and place face-safe overlays.
- `generate_nano_banana_still(prompt, output_path, look_id, reference_paths=[])` — Live Nano Banana still generator (Gemini API → headless Ultra `agy` `image-generator` with 503 circuit breaker).
- `render_fallback_look_card(look_id, output_path, subject, words, spoken)` — Deterministic 1080×1920 look-matched fallback card PNG (`STILL_EXHAUSTED_FALLBACK=look_card`) for any of the 13 looks.
- `stylize_stock_for_look(photo_path, output_path, look_id, subject, words)` — Composite any real stock photo into a 1080×1920 Y2K scrapbook magazine cutout, Collage parchment cutout, or Cinematic still (`STILL_EXHAUSTED_FALLBACK=stock_styled`).
- `update_look_one_pager(look_id, markdown, push_to_notion=False)` — Validate, back up, and update a Story Look's 1-Pager Look Bible, activating live runtime overrides (`Style DNA`, `QA Reject`, `cadenceFps`, `reveal`, `last_resort_fallback`) and optionally pushing the card to Notion.
- `sync_notion_look_bibles(direction="both", look_ids=[], force=False)` — Bi-directional Notion Look Card sync (`both` / `push` / `pull`), auto-creating the Notion database from `NOTION_PARENT_PAGE_ID` and propagating Notion card edits immediately into live pipeline rules.

### Prompts (Reusable Playbooks)
- `direct_story_scene(look_id, spoken, subject?, action?)`
- `finish_story_with_nano_banana(project_id)`
