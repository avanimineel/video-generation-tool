"""Streamable HTTP MCP (2025-03-26) endpoint mounted at /mcp."""
from __future__ import annotations

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse

from app.services.mcp_server import PROTOCOL_VERSION, PROMPTS, SERVER_INFO, TOOLS, _all_resources, handle_jsonrpc

router = APIRouter(tags=["MCP"])


@router.get("/mcp")
async def mcp_info():
    """Human- and agent-readable discovery card for the Streamable HTTP MCP endpoint."""
    return {
        "protocolVersion": PROTOCOL_VERSION,
        "serverInfo": SERVER_INFO,
        "transport": "streamable-http",
        "endpoint": "/mcp",
        "tools": [t["name"] for t in TOOLS],
        "resources": [r["uri"] for r in _all_resources()],
        "prompts": [p["name"] for p in PROMPTS],
    }


@router.post("/mcp")
async def mcp_post(request: Request):
    """Handle MCP JSON-RPC 2.0 requests and batches over Streamable HTTP."""
    try:
        payload = await request.json()
    except Exception as exc:
        return JSONResponse(
            status_code=400,
            content={"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}},
        )
    if isinstance(payload, list):
        responses = [r for r in (handle_jsonrpc(item) for item in payload) if r is not None]
        if not responses:
            return Response(status_code=202)
        return JSONResponse(content=responses, headers={"MCP-Protocol-Version": PROTOCOL_VERSION})
    resp = handle_jsonrpc(payload)
    if resp is None:
        return Response(status_code=202)
    return JSONResponse(content=resp, headers={"MCP-Protocol-Version": PROTOCOL_VERSION})
