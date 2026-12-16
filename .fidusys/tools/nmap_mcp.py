#!/usr/bin/env python3
"""Nmap MCP Server - Hardened Python wrapper"""

import json
import shlex
import subprocess
import sys

if sys.platform == "win32":
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8", write_through=True)
    sys.stderr.reconfigure(encoding="utf-8", write_through=True)


def log(msg):
    print(f"[Nmap MCP] {msg}", file=sys.stderr, flush=True)


def mcp_reply(req_id, result=None, error=None):
    if req_id is None:
        return
    resp = {"jsonrpc": "2.0", "id": req_id}
    if error:
        resp["error"] = error
    else:
        resp["result"] = result
    sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def make_content(data, is_error=False):
    text = (
        json.dumps(data, ensure_ascii=False, indent=2)
        if isinstance(data, (dict, list))
        else str(data)
    )
    return {"content": [{"type": "text", "text": text}], "isError": is_error}


def run_nmap(raw_args):
    if isinstance(raw_args, str):
        args_list = shlex.split(raw_args)
    elif isinstance(raw_args, list):
        args_list = [str(a) for a in raw_args]
    else:
        return make_content(
            {"error": "args must be a list of strings or a command string"},
            is_error=True,
        )

    try:
        cmd = ["nmap"] + args_list
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
        return {
            "command": " ".join(cmd),
            "returncode": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
        }
    except FileNotFoundError:
        return make_content(
            {
                "error": "nmap not found on system. Install via: winget install Insecure.Nmap"
            },
            is_error=True,
        )
    except subprocess.TimeoutExpired:
        return make_content({"error": "nmap scan timed out"}, is_error=True)
    except Exception as e:
        return make_content({"error": str(e)}, is_error=True)


HANDLERS = {
    "nmap_scan": lambda args: run_nmap(args.get("args", ["-sn", "127.0.0.1"])),
    "nmap_ping_sweep": lambda args: run_nmap(
        ["-sn", str(args.get("target", "127.0.0.1/24"))]
    ),
    # Default to -sT (TCP connect) so non-elevated Windows sessions succeed reliably
    "nmap_port_scan": lambda args: run_nmap(
        ["-sT", "-sV", str(args.get("target", "127.0.0.1"))]
    ),
}

TOOL_SCHEMAS = {
    "nmap_scan": {
        "description": "Run custom nmap arguments",
        "inputSchema": {
            "type": "object",
            "properties": {"args": {"type": "array", "items": {"type": "string"}}},
            "required": ["args"],
        },
    },
    "nmap_ping_sweep": {
        "description": "Run nmap host discovery (-sn) against target subnet/host",
        "inputSchema": {
            "type": "object",
            "properties": {"target": {"type": "string"}},
            "required": ["target"],
        },
    },
    "nmap_port_scan": {
        "description": "Run TCP connect & version scan (-sT -sV) against target host",
        "inputSchema": {
            "type": "object",
            "properties": {"target": {"type": "string"}},
            "required": ["target"],
        },
    },
}


def main():
    log("Nmap MCP v1.1 Online")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            method, rid, params = (
                req.get("method"),
                req.get("id"),
                req.get("params", {}),
            )
            if method == "initialize":
                mcp_reply(
                    rid,
                    {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {"tools": {}, "resources": {}},
                        "serverInfo": {"name": "nmap", "version": "1.1.0"},
                    },
                )
            elif method == "ping":
                mcp_reply(rid, {})
            elif method == "notifications/initialized":
                continue
            elif method == "tools/list":
                tools_list = [
                    {
                        "name": n,
                        "description": TOOL_SCHEMAS[n]["description"],
                        "inputSchema": TOOL_SCHEMAS[n]["inputSchema"],
                    }
                    for n in HANDLERS
                ]
                mcp_reply(rid, {"tools": tools_list})
            elif method == "tools/call":
                name = params.get("name")
                if name in HANDLERS:
                    try:
                        res = HANDLERS[name](params.get("arguments", {}))
                        mcp_reply(
                            rid,
                            res
                            if isinstance(res, dict) and "content" in res
                            else make_content(res),
                        )
                    except Exception as e:
                        mcp_reply(rid, make_content({"error": str(e)}, is_error=True))
                else:
                    mcp_reply(
                        rid,
                        error={
                            "code": -32601,
                            "message": "Method " + str(name) + " not found",
                        },
                    )
        except Exception as e:
            log(f"Fatal loop error: {e}")


if __name__ == "__main__":
    main()
