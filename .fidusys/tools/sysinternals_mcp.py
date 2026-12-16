#!/usr/bin/env python3
"""
Sysinternals MCP Server (aligned strictly to Microsoft Learn CLI reference)
- autorunsc: -a * [-c | -ct | -x] [-h] [-m] [-s] (NO -json, -t, -w; -z is offline systemroot)
- sigcheck: -s (recurse subdirectories), -i (catalog/signer info), -a (extended version) (NO -r/-v unless CRL/VirusTotal explicitly requested)
- tcpvcon: [-a] [-c] [-n] [process_or_pid] (NO -e flag)
- psservice: read-only query enforced on host (M11)
"""

import json
import os
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any

if sys.platform == "win32":
    try:
        sys.stdin.reconfigure(encoding="utf-8")
        sys.stdout.reconfigure(encoding="utf-8", write_through=True)
        sys.stderr.reconfigure(encoding="utf-8", write_through=True)
    except Exception:
        pass

SYSINTERNALS_PATH = os.environ.get("SYSINTERNALS_PATH", r"C:\Tools\Sysinternals")
TOOLS = {
    "autorunsc": "autorunsc.exe",
    "sigcheck": "sigcheck.exe",
    "handle": "handle.exe",
    "tcpvcon": "tcpvcon.exe",
    "psloggedon": "psloggedon.exe",
    "psservice": "psservice.exe",
}


def find_tool(name: str) -> Path | None:
    tool_file = TOOLS.get(name)
    if not tool_file:
        return None
    tool_path = Path(SYSINTERNALS_PATH) / tool_file
    if tool_path.exists():
        return tool_path
    common_paths = [
        Path(r"C:\Tools\Sysinternals"),
        Path(r"C:\Sysinternals"),
        Path(r"C:\Program Files\Sysinternals"),
        Path(r"C:\Program Files (x86)\Sysinternals"),
    ]
    for base in common_paths:
        p = base / tool_file
        if p.exists():
            return p
    for path_dir in os.environ.get("PATH", "").split(os.pathsep):
        p = Path(path_dir) / tool_file
        if p.exists():
            return p
    return None


def run_tool(name: str, args: list[str], timeout: int = 30) -> dict[str, Any]:
    tool_path = find_tool(name)
    if not tool_path:
        return {
            "success": False,
            "error": f"Tool not found: {name}. Install Sysinternals Suite and set SYSINTERNALS_PATH.",
            "tool": name,
            "args": args,
        }
    cmd = (
        [str(tool_path), "/accepteula"]
        if name in ("autorunsc", "sigcheck", "handle", "tcpvcon")
        else [str(tool_path)]
    )
    cmd.extend(args)

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            encoding="utf-8",
            errors="replace",
        )
        return {
            "success": result.returncode == 0,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "returncode": result.returncode,
            "tool": name,
            "args": args,
            "command": " ".join(shlex.quote(str(c)) for c in cmd),
        }
    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "error": f"Tool timeout after {timeout}s",
            "tool": name,
            "args": args,
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"Execution error: {e!s}",
            "tool": name,
            "args": args,
        }


def handle_initialize(req_id: Any) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "result": {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}, "resources": {}},
            "serverInfo": {"name": "sysinternals", "version": "1.1.0"},
        },
    }


def handle_tools_list(req_id: Any) -> dict[str, Any]:
    tools = [
        {
            "name": "sysinternals_autoruns",
            "description": "Run autorunsc.exe - autostart audit (csv/tsv/xml/text per Microsoft Learn)",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "format": {
                        "type": "string",
                        "enum": ["csv", "tsv", "xml", "text"],
                        "default": "csv",
                    },
                    "categories": {"type": "string", "default": "*"},
                    "include_hashes": {"type": "boolean", "default": True},
                    "verify_signatures": {"type": "boolean", "default": True},
                    "hide_microsoft": {"type": "boolean", "default": False},
                },
            },
        },
        {
            "name": "sysinternals_sigcheck",
            "description": "Run sigcheck.exe - verify digital signatures (-s recurse, -i catalog, -a extended)",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "File or directory to check",
                    },
                    "recursive": {"type": "boolean", "default": False},
                    "catalog": {"type": "boolean", "default": False},
                    "extended": {"type": "boolean", "default": False},
                    "disable_revocation": {"type": "boolean", "default": False},
                },
                "required": ["path"],
            },
        },
        {
            "name": "sysinternals_handle",
            "description": "Run handle.exe - find processes holding open files/handles",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string"},
                    "process": {"type": "string"},
                },
            },
        },
        {
            "name": "sysinternals_tcpvcon",
            "description": "Run tcpvcon.exe - list TCP/UDP connections ([-a] [-c] [-n] [process_or_pid])",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "all_endpoints": {"type": "boolean", "default": False},
                    "csv": {"type": "boolean", "default": True},
                    "no_resolve": {"type": "boolean", "default": True},
                    "process_or_pid": {"type": "string"},
                },
            },
        },
        {
            "name": "sysinternals_psloggedon",
            "description": "Run psloggedon.exe - show logged on users",
            "inputSchema": {
                "type": "object",
                "properties": {"computer": {"type": "string"}},
            },
        },
        {
            "name": "sysinternals_psservice",
            "description": "Run psservice.exe - read-only service query (host safety M11)",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "computer": {"type": "string"},
                    "service": {"type": "string"},
                },
            },
        },
    ]
    return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": tools}}


def handle_tools_call(
    req_id: Any, name: str, arguments: dict[str, Any]
) -> dict[str, Any]:
    if name == "sysinternals_autoruns":
        fmt = arguments.get("format", "csv")
        cats = str(arguments.get("categories", "*"))
        args = ["-a", cats]
        if arguments.get("include_hashes", True):
            args.append("-h")
        if arguments.get("verify_signatures", True):
            args.append("-s")
        if arguments.get("hide_microsoft", False):
            args.append("-m")
        if fmt == "csv":
            args.append("-c")
        elif fmt == "tsv":
            args.append("-ct")
        elif fmt == "xml":
            args.append("-x")
        result = run_tool("autorunsc", args, timeout=60)

    elif name == "sysinternals_sigcheck":
        args = []
        if arguments.get("recursive", False):
            args.append("-s")
        if arguments.get("catalog", False):
            args.append("-i")
        if arguments.get("extended", False):
            args.append("-a")
        if arguments.get("disable_revocation", False):
            args.append("-r")
        args.append(arguments["path"])
        result = run_tool("sigcheck", args, timeout=60)

    elif name == "sysinternals_handle":
        args = []
        if arguments.get("process"):
            args.extend(["-p", str(arguments["process"])])
        if arguments.get("pattern"):
            args.append(str(arguments["pattern"]))
        result = run_tool("handle", args, timeout=30)

    elif name == "sysinternals_tcpvcon":
        args = []
        if arguments.get("all_endpoints", False):
            args.append("-a")
        if arguments.get("csv", True):
            args.append("-c")
        if arguments.get("no_resolve", True):
            args.append("-n")
        if arguments.get("process_or_pid"):
            args.append(str(arguments["process_or_pid"]))
        result = run_tool("tcpvcon", args, timeout=30)

    elif name == "sysinternals_psloggedon":
        args = (
            ["\\\\" + str(arguments["computer"])] if arguments.get("computer") else []
        )
        result = run_tool("psloggedon", args, timeout=30)

    elif name == "sysinternals_psservice":
        action = str(arguments.get("action", "query")).lower()
        if action != "query":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": "POLICY_BLOCK (M11): Only read-only 'query' allowed on host",
                        }
                    ],
                    "isError": True,
                },
            }
        args = []
        if arguments.get("computer"):
            args.append("\\\\" + str(arguments["computer"]))
        args.append("query")
        if arguments.get("service"):
            args.append(str(arguments["service"]))
        result = run_tool("psservice", args, timeout=30)
    else:
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Unknown tool: {name}"},
        }

    if result["success"]:
        content = result["stdout"]
        if result["stderr"]:
            content += f"\n--- STDERR ---\n{result['stderr']}"
    else:
        content = f"Error: {result.get('error', 'Unknown error')}\n"
        if result.get("stderr"):
            content += f"STDERR: {result['stderr']}\n"
        if result.get("stdout"):
            content += f"STDOUT: {result['stdout']}\n"

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "result": {
            "content": [{"type": "text", "text": content}],
            "isError": not result["success"],
        },
    }


def handle_resources_list(req_id: Any) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "result": {
            "resources": [
                {
                    "uri": "sysinternals://tools/status",
                    "name": "Tools Availability",
                    "mimeType": "application/json",
                }
            ]
        },
    }


def handle_resources_read(req_id: Any, uri: str) -> dict[str, Any]:
    if uri == "sysinternals://tools/status":
        status = {name: (find_tool(name) is not None) for name in TOOLS}
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "contents": [
                    {
                        "uri": uri,
                        "mimeType": "application/json",
                        "text": json.dumps(
                            {"tools": status, "path": SYSINTERNALS_PATH}, indent=2
                        ),
                    }
                ]
            },
        }
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32602, "message": f"Unknown resource: {uri}"},
    }


def main():
    print(
        f"[Sysinternals MCP] Starting... Path: {SYSINTERNALS_PATH}",
        file=sys.stderr,
        flush=True,
    )
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            method, req_id, params = (
                req.get("method"),
                req.get("id"),
                req.get("params", {}),
            )
            if method == "initialize":
                resp = handle_initialize(req_id)
            elif method == "ping":
                resp = {"jsonrpc": "2.0", "id": req_id, "result": {}}
            elif method == "notifications/initialized":
                continue
            elif method == "tools/list":
                resp = handle_tools_list(req_id)
            elif method == "tools/call":
                resp = handle_tools_call(
                    req_id, params.get("name"), params.get("arguments", {})
                )
            elif method == "resources/list":
                resp = handle_resources_list(req_id)
            elif method == "resources/read":
                resp = handle_resources_read(req_id, params.get("uri"))
            else:
                resp = {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Method not found: {method}"},
                }
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
        except Exception as e:
            sys.stdout.write(
                json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": req.get("id") if "req" in locals() else None,
                        "error": {"code": -32603, "message": f"Internal error: {e!s}"},
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
            sys.stdout.flush()


if __name__ == "__main__":
    main()
