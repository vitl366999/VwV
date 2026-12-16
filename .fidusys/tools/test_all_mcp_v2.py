import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT / ".fidusys"))
from tools.jsonc_utils import load_jsonc

results = {}
passed = 0
failed = 0


def rpc_session(name, command_args, calls, timeout=15, extra_env=None):
    global passed, failed
    env = {**os.environ, "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1"}
    if extra_env:
        env.update(extra_env)
    proc = subprocess.Popen(
        command_args,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(PROJECT_ROOT),
        env=env,
    )
    try:
        init_req = json.dumps(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "test", "version": "1.1"},
                },
            }
        )
        notif = json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"})
        payload = "\n".join([init_req, notif] + [json.dumps(c) for c in calls]) + "\n"
        stdout, stderr = proc.communicate(input=payload, timeout=timeout)
        lines = [json.loads(l) for l in stdout.splitlines() if l.strip()]
        if len(lines) < 1 + len(calls):
            raise RuntimeError(
                f"Expected {1 + len(calls)} JSON-RPC replies, got {len(lines)}. stderr={stderr[:300]}"
            )
        results[name] = {
            "status": "OK",
            "serverInfo": lines[0]["result"].get("serverInfo", {}),
            "replies": len(lines),
        }
        passed += 1
        print(
            f"  [PASS] {name}: {results[name]['serverInfo'].get('name')} ({len(lines)} JSON-RPC checks)"
        )
        return lines
    except Exception as e:
        proc.kill()
        results[name] = {"status": "FAIL", "error": str(e)}
        failed += 1
        print(f"  [FAIL] {name}: {e}")
        return []


def main():
    global failed
    print(
        "MCP SERVER COMPREHENSIVE VERIFICATION (initialize + tools/list + tools/call)"
    )
    local_kilo = PROJECT_ROOT / ".kilo" / "kilo.jsonc"
    try:
        load_jsonc(local_kilo)
        print("  [PASS] .kilo/kilo.jsonc valid JSONC")
    except Exception as e:
        print(f"  [FAIL] .kilo/kilo.jsonc: {e}")
        failed += 1

    td = tempfile.mkdtemp()
    try:
        fidusys_env = {
            "FIDUSYS_DB_PATH": str(Path(td) / "test_mcp.db"),
            "FIDUSYS_MANIFEST_PATH": str(Path(td) / "test_manifest.json"),
        }
        lines = rpc_session(
            "fidusys",
            [sys.executable, "-u", ".fidusys/mcp_server.py"],
            [
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {"name": "fidusys_status", "arguments": {}},
                },
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "resources/read",
                    "params": {"uri": "fidusys://projection"},
                },
            ],
            extra_env=fidusys_env,
        )
        if lines:
            tools = lines[1]["result"]["tools"]
            assert all("properties" in t["inputSchema"] for t in tools), (
                "Missing inputSchema.properties"
            )
            assert isinstance(lines[2]["result"]["content"][0]["text"], str)

        wf_lines = rpc_session(
            "web-fetch",
            [sys.executable, "-u", ".fidusys/tools/web_fetch_mcp.py"],
            [
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {
                        "name": "web_fetch",
                        "arguments": {"url": "http://127.0.0.1/secret"},
                    },
                },
            ],
        )
        if wf_lines:
            assert wf_lines[2]["result"]["isError"] is True
            assert "SSRF_BLOCKED" in wf_lines[2]["result"]["content"][0]["text"]

        nm_lines = rpc_session(
            "nmap",
            [sys.executable, "-u", ".fidusys/tools/nmap_mcp.py"],
            [{"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}],
        )
        if nm_lines:
            scan_tool = [
                t for t in nm_lines[1]["result"]["tools"] if t["name"] == "nmap_scan"
            ][0]
            assert scan_tool["inputSchema"]["properties"]["args"]["type"] == "array"

        si_lines = rpc_session(
            "sysinternals",
            [sys.executable, "-u", ".fidusys/tools/sysinternals_mcp.py"],
            [
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "resources/read",
                    "params": {"uri": "sysinternals://tools/status"},
                },
            ],
        )
        if si_lines:
            ar = [
                t
                for t in si_lines[1]["result"]["tools"]
                if t["name"] == "sysinternals_autoruns"
            ][0]
            assert "json" not in ar["inputSchema"]["properties"]["format"]["enum"]
    finally:
        shutil.rmtree(td, ignore_errors=True)

    print(f"Summary: {passed} passed, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
