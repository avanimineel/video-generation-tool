#!/usr/bin/env python3
"""Stdio entrypoint for the Video Generation Pipeline MCP server.

Share this command with ANY MCP-compatible AI agent (Antigravity, Cursor, Claude Code,
Claude Desktop, Windsurf, Codex) to expose all 13 Story Looks, Visual Lock & 4-Gate QA rules,
Face-Safe 4-Mode Overlay layout planner, Fallback & Last-Resort Override policy, Remotion
motion cards, and Nano Banana queue tools.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.services.mcp_server import serve_stdio  # noqa: E402


if __name__ == "__main__":
    serve_stdio()
