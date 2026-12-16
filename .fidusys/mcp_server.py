import contextlib
import json
import os
import sqlite3
import sys
import traceback
from pathlib import Path
from typing import Any

if sys.platform == "win32":
    try:
        sys.stdin.reconfigure(encoding="utf-8")
        sys.stdout.reconfigure(encoding="utf-8", write_through=True)
        sys.stderr.reconfigure(encoding="utf-8", write_through=True)
    except Exception:
        pass

FIDUSYS_ROOT = Path(__file__).parent.resolve()
sys.path.insert(0, str(FIDUSYS_ROOT))

from core.agent_delegation import ZpdColumn
from core.service import FiduSysService
from core.topology import CANONICAL_DOMAINS
from probes.host_probes import PROBE_CATALOG

SERVICE = FiduSysService()
ENGINE = SERVICE.engine
ARBITER = SERVICE.arbiter
RECONCILER = SERVICE.reconciler
SUPERVISOR = SERVICE.supervisor


def log(msg: str):
    print(f"[*] {msg}", file=sys.stderr, flush=True)


try:
    a, c, _ = RECONCILER.reconcile_incoming_manifest()
    log(f"Cold-start reconcile: applied={a}, conflicts={c}")
except Exception as e:
    log(f"Initial sync warning: {e}")


def mcp_reply(req_id: Any, result: Any = None, error: Any = None):
    if req_id is None:
        return
    resp = {"jsonrpc": "2.0", "id": req_id}
    if error:
        resp["error"] = error
    else:
        resp["result"] = result
    sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def make_mcp_content(data: Any, is_error: bool = False) -> dict[str, Any]:
    text = (
        json.dumps(data, ensure_ascii=False, indent=2)
        if isinstance(data, (dict, list))
        else str(data)
    )
    return {"content": [{"type": "text", "text": text}], "isError": is_error}


def h_status(args):
    st = SERVICE.get_status()
    return {
        "system": st["system_version"],
        "global_version": st["global_version"],
        "active_goal": st["active_goal"],
        "projection": {
            k: {"val": v["val"], "conf": v["conf"], "src": v["source"]}
            for k, v in st["projection"].items()
        },
    }


def h_next_step(args):
    return SERVICE.next_step()


def h_set_goal(args):
    try:
        ok, detail = SERVICE.set_goal(
            args.get("goal_id", ""),
            args.get("domain", ""),
            args.get("title", ""),
            args.get("utility_cause", ""),
        )
        if not ok:
            return make_mcp_content(detail, is_error=True)
        return f"Goal '{args['goal_id']}' activated."
    except sqlite3.Error as e:
        return make_mcp_content(f"Database error: {e}", is_error=True)


def h_probe(args):
    probe_id = args.get("probe_id")
    if probe_id not in PROBE_CATALOG:
        return make_mcp_content(f"Unknown probe_id: {probe_id}", is_error=True)
    res = SERVICE.run_probe(probe_id, auto=args.get("auto", True))
    if res["status"] == "SUCCESS":
        out = {
            "status": "SUCCESS",
            "entity": res["entity"],
            "attribute": res["attribute"],
            "confidence": res["confidence"],
        }
        if res.get("metadata"):
            out["metadata"] = res["metadata"]
        return out
    return res


def h_set_policy(args):
    key = args.get("policy_key")
    if not key:
        return make_mcp_content("policy_key is required", is_error=True)
    SERVICE.set_policy(key, args.get("is_enabled", True), args.get("rationale", ""))
    return f"Policy {key} updated."


def h_run_tests(args):
    with contextlib.redirect_stdout(sys.stderr), contextlib.redirect_stderr(sys.stderr):
        try:
            from tests.test_suite import run_full_certification_suite
            success = run_full_certification_suite()
        except Exception as e:
            success = False
            log(f"Test fail: {e}")
    return {"certification_passed": success}


def h_commit(args):
    return SERVICE.commit_observation(
        args["entity_id"],
        args["attribute"],
        args["value"],
        args.get("source", "user_declared"),
        float(args.get("confidence", 0.8)),
        int(args.get("expected_version", -1)),
    )


def h_reconcile(args):
    res = SERVICE.reconcile()
    return {
        "status": res["status"],
        "applied": res["applied_deltas"],
        "indexed_knowledge": res["indexed_knowledge"],
        "conflicts": res["conflicts"],
        "notes": res["notes"],
    }


def h_compact(args):
    return SERVICE.compact(threshold=args.get("threshold"), keep=args.get("keep"))


def h_zpd_list(args):
    return SERVICE.zpd_list(args.get("user_id", "user_primary"))


def h_zpd_add(args):
    try:
        return SERVICE.zpd_add(
            args["task_id"],
            args["goal_id"],
            args["domain"],
            args["title"],
            args["utility_cause"],
            zpd_level=int(args.get("zpd_level", 1)),
            assigned_agent=args.get("assigned_agent", "fidusys-scaffolder"),
        )
    except sqlite3.Error as e:
        return make_mcp_content(f"Database error: {e}", is_error=True)


def h_zpd_move(args):
    try:
        ZpdColumn(args["column"])
    except ValueError:
        return make_mcp_content(f"Invalid column: {args.get('column')}", is_error=True)
    return SERVICE.zpd_move(args["task_id"], args["column"])


def h_zpd_complete(args):
    res = SERVICE.zpd_complete(
        args["task_id"],
        args["skill_name"],
        args["reflection"],
        int(args.get("zpd_level", 1)),
        float(args.get("mastery_score", 0.8)),
        args.get("artifact_path"),
        args.get("user_id", "user_primary"),
    )
    return {"success": res["success"], "skill_name": res["skill_name"]}


HANDLERS = {
    "fidusys_status": h_status,
    "fidusys_next_step": h_next_step,
    "fidusys_set_goal": h_set_goal,
    "fidusys_probe": h_probe,
    "fidusys_set_policy": h_set_policy,
    "fidusys_run_tests": h_run_tests,
    "fidusys_commit_observation": h_commit,
    "fidusys_reconcile": h_reconcile,
    "fidusys_compact": h_compact,
    "fidusys_zpd_list": h_zpd_list,
    "fidusys_zpd_add": h_zpd_add,
    "fidusys_zpd_move": h_zpd_move,
    "fidusys_zpd_complete": h_zpd_complete,
}

TOOL_SCHEMAS = {
    "fidusys_status": {
        "description": "Get FiduSys system status, global version, and state projection",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    "fidusys_next_step": {
        "description": "Evaluate next teleological supervisor directive (FSM + Kahn DAG)",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    "fidusys_set_goal": {
        "description": "Activate a teleological goal with UtilityCause (>= 10 chars)",
        "inputSchema": {
            "type": "object",
            "properties": {
                "goal_id": {"type": "string"},
                "domain": {"type": "string", "enum": list(CANONICAL_DOMAINS)},
                "title": {"type": "string"},
                "utility_cause": {"type": "string", "minLength": 10},
            },
            "required": ["goal_id", "domain", "title", "utility_cause"],
        },
    },
    "fidusys_probe": {
        "description": "Execute a diagnostic epistemic probe through Outbound/Inbound pipelines",
        "inputSchema": {
            "type": "object",
            "properties": {
                "probe_id": {"type": "string", "enum": sorted(PROBE_CATALOG.keys())},
                "auto": {"type": "boolean", "default": True},
            },
            "required": ["probe_id"],
        },
    },
    "fidusys_set_policy": {
        "description": "Enable or disable a user safety/execution policy",
        "inputSchema": {
            "type": "object",
            "properties": {
                "policy_key": {"type": "string"},
                "is_enabled": {"type": "boolean", "default": True},
                "rationale": {"type": "string", "default": ""},
            },
            "required": ["policy_key"],
        },
    },
    "fidusys_run_tests": {
        "description": "Run FiduSys core certification test suite in isolated temp DBs",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    "fidusys_commit_observation": {
        "description": "Commit an ObservationSignal into ChronoEngine",
        "inputSchema": {
            "type": "object",
            "properties": {
                "entity_id": {"type": "string"},
                "attribute": {"type": "string"},
                "value": {},
                "source": {
                    "type": "string",
                    "enum": ["measured", "user_declared", "inferred", "external"],
                    "default": "user_declared",
                },
                "confidence": {"type": "number", "minimum": 0.1, "maximum": 1.0, "default": 0.8},
                "expected_version": {"type": "integer", "default": -1},
            },
            "required": ["entity_id", "attribute", "value"],
        },
    },
    "fidusys_reconcile": {
        "description": "Reconcile ChronoEngine with state_manifest.json and index cheatsheets/APPS_GUI_GUIDES SHA256",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    "fidusys_compact": {
        "description": "Compact event_journal with snapshot preservation if threshold reached",
        "inputSchema": {
            "type": "object",
            "properties": {
                "threshold": {"type": "integer", "minimum": 1},
                "keep": {"type": "integer", "minimum": 1},
            },
        },
    },
    "fidusys_zpd_list": {
        "description": "List ZPD Kanban task queue, WIP stats, and user mastery experience",
        "inputSchema": {
            "type": "object",
            "properties": {"user_id": {"type": "string", "default": "user_primary"}},
        },
    },
    "fidusys_zpd_add": {
        "description": "Add a ZPD scaffolding/quiz task into BACKLOG",
        "inputSchema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "goal_id": {"type": "string"},
                "domain": {"type": "string"},
                "title": {"type": "string"},
                "utility_cause": {"type": "string"},
                "zpd_level": {"type": "integer", "minimum": 1, "maximum": 5, "default": 1},
                "assigned_agent": {"type": "string", "default": "fidusys-scaffolder"},
            },
            "required": ["task_id", "goal_id", "domain", "title", "utility_cause"],
        },
    },
    "fidusys_zpd_move": {
        "description": "Move a ZPD task across Kanban columns enforcing WIP limits",
        "inputSchema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "column": {"type": "string", "enum": [c.value for c in ZpdColumn]},
            },
            "required": ["task_id", "column"],
        },
    },
    "fidusys_zpd_complete": {
        "description": "Mark ZPD task completed with reflection and update user mastery score",
        "inputSchema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "skill_name": {"type": "string"},
                "reflection": {"type": "string"},
                "zpd_level": {"type": "integer", "minimum": 1, "maximum": 5, "default": 1},
                "mastery_score": {"type": "number", "minimum": 0.0, "maximum": 1.0, "default": 0.8},
                "artifact_path": {"type": "string"},
                "user_id": {"type": "string", "default": "user_primary"},
            },
            "required": ["task_id", "skill_name", "reflection"],
        },
    },
}


def main():
    log("FiduSys MCP v3.2.5 Online")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            method, rid, params = req.get("method"), req.get("id"), req.get("params", {})
            if method == "initialize":
                mcp_reply(
                    rid,
                    {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {"tools": {}, "resources": {}},
                        "serverInfo": {"name": "fidusys", "version": "3.2.5"},
                    },
                )
            elif method == "ping":
                mcp_reply(rid, {})
            elif method == "notifications/initialized":
                continue
            elif method == "resources/list":
                mcp_reply(
                    rid,
                    {
                        "resources": [
                            {"uri": "fidusys://projection", "name": "State Projection", "mimeType": "application/json"},
                            {"uri": "fidusys://state_manifest", "name": "Canonical Manifest", "mimeType": "application/json"},
                        ]
                    },
                )
            elif method == "resources/read":
                uri = params.get("uri")
                if uri == "fidusys://projection":
                    p = ENGINE.get_projection()
                    mcp_reply(
                        rid,
                        {
                            "contents": [
                                {
                                    "uri": uri,
                                    "mimeType": "application/json",
                                    "text": json.dumps({k: v.value for k, v in p.items()}, ensure_ascii=False),
                                }
                            ]
                        },
                    )
                elif uri == "fidusys://state_manifest" and os.path.exists(RECONCILER.manifest_path):
                    with open(RECONCILER.manifest_path, "r", encoding="utf-8") as f:
                        mcp_reply(
                            rid,
                            {"contents": [{"uri": uri, "mimeType": "application/json", "text": f.read()}]},
                        )
                else:
                    mcp_reply(rid, error={"code": -32602, "message": f"Unknown resource: {uri}"})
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
                            res if isinstance(res, dict) and "content" in res else make_mcp_content(res),
                        )
                    except Exception as e:
                        mcp_reply(rid, make_mcp_content(str(e), is_error=True))
                else:
                    mcp_reply(rid, error={"code": -32601, "message": f"Method {name} not found"})
        except Exception:
            log(f"Fatal loop error: {traceback.format_exc()}")


if __name__ == "__main__":
    main()
