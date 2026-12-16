#!/usr/bin/env python3
"""Unified Kilo Code JSONC & MCP Validator / Auditor (SSoT)."""

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools.jsonc_utils import load_jsonc

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
LOCAL_KILO = PROJECT_ROOT / ".kilo" / "kilo.jsonc"
GLOBAL_KILO = Path.home() / ".config" / "kilo" / "kilo.jsonc"


def audit_kilo_config(path: Path, label: str) -> list[str]:
    issues = []
    if not path.exists():
        return [f"{label} config file not found at {path}"]
    try:
        raw = path.read_text(encoding="utf-8-sig")
        cfg = load_jsonc(path)
    except Exception as e:
        return [f"{label} JSONC syntax error: {e}"]

    if label == "LOCAL":
        if "${workspaceFolder}" in raw:
            issues.append("local kilo.jsonc contains ${workspaceFolder}")
        if re.search(r"(?:ctx7sk-|tvly-|tavilyApiKey=[^\s\"&}]+)", raw):
            issues.append("hardcoded API key detected")
        if "compaction" in cfg.get("tool_output", {}) or "compaction" not in cfg:
            issues.append("compaction must be top-level")
        if "mcp" in cfg.get("permission", {}):
            issues.append("legacy permission.mcp block detected")
        if "puppeteer" in cfg.get("mcp", {}) or "playwright" not in cfg.get("mcp", {}):
            issues.append("MCP must use playwright instead of puppeteer")
        tavily = cfg.get("mcp", {}).get("tavily", {})
        if tavily.get("enabled", True) or "url" in tavily:
            issues.append("local tavily must be disabled without overriding global url")

        perm = cfg.get("permission", {})
        for bucket in ("read", "edit", "bash"):
            keys = list(perm.get(bucket, {}).keys())
            if "*" in keys and keys[0] != "*":
                issues.append(f"permission.{bucket}: wildcard '*' must be FIRST")
        for bucket in ("read", "edit"):
            if "**/*.sqlite*" not in perm.get(bucket, {}):
                issues.append(f"permission.{bucket}: missing **/*.sqlite* deny rule")
        for agent_name, agent_cfg in cfg.get("agent", {}).items():
            aperm = agent_cfg.get("permission", {})
            for bucket in ("read", "edit", "bash"):
                bval = aperm.get(bucket)
                if isinstance(bval, dict):
                    akeys = list(bval.keys())
                    if "*" in akeys and akeys[0] != "*":
                        issues.append(f"agent.{agent_name}.permission.{bucket}: wildcard '*' must be FIRST")
    return issues


def main():
    parser = argparse.ArgumentParser(description="Validate and audit Kilo Code configuration")
    parser.add_argument("--mcp", action="store_true", help="Print MCP server details")
    args = parser.parse_args()

    files = [(LOCAL_KILO, "LOCAL"), (GLOBAL_KILO, "GLOBAL")]
    total_issues = 0

    for path, label in files:
        issues = audit_kilo_config(path, label)
        if issues:
            print(f"[{label}] FAIL:")
            for issue in issues:
                print(f"  - {issue}")
            total_issues += len(issues)
        else:
            cfg = load_jsonc(path)
            print(f"{label} kilo.jsonc: VALID")
            print(f"  MCP servers: {list(cfg.get('mcp', {}).keys())}")
            print(f"  Agents: {list(cfg.get('agent', {}).keys())}")
            if args.mcp:
                for name, srv in cfg.get("mcp", {}).items():
                    print(f"    - {name}: type={srv.get('type')}, enabled={srv.get('enabled', True)}")

    if total_issues > 0:
        sys.exit(1)
    print("OK: Kilo Code configuration complies with schema and security rules.")
    sys.exit(0)


if __name__ == "__main__":
    main()
