#!/usr/bin/env python3
"""Env Loader & JSONC Config Resolver for FiduSys v3.2."""

import json
import os
import re
from pathlib import Path

from tools.jsonc_utils import strip_jsonc_comments

ENV_FILE_PATTERNS = [".env", ".env.local", ".env.production"]
KNOWN_MCP_KEYS = {
    "exa-search": "EXA_API_KEY",
    "context7": "CONTEXT7_API_KEY",
    "tavily": "TAVILY_API_KEY",
}


def find_env_file(project_root=None):
    if project_root is None:
        project_root = str(Path.cwd())
    search_path = Path(project_root)
    for _ in range(5):
        for pattern in ENV_FILE_PATTERNS:
            candidate = search_path / pattern
            if candidate.exists() and candidate.is_file():
                return candidate
        if search_path.parent == search_path:
            break
        search_path = search_path.parent
    return None


def load_env_file(env_path):
    env_vars = {}
    if not env_path or not Path(env_path).exists():
        return env_vars
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key, value = key.strip(), value.strip()
            if len(value) >= 2 and (
                (value[0] == '"' and value[-1] == '"')
                or (value[0] == "'" and value[-1] == "'")
            ):
                value = value[1:-1]
            env_vars[key] = value
    return env_vars


def resolve_env_variables(text, env_vars):
    unresolved = {}

    def replacer(match):
        var_name = match.group(1) or match.group(2)
        if var_name in env_vars:
            return env_vars[var_name]
        if var_name in os.environ:
            return os.environ[var_name]
        unresolved[var_name] = ""
        return match.group(0)

    pattern = r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}|\{env:([A-Za-z_][A-Za-z0-9_]*)\}"
    return re.sub(pattern, replacer, text), unresolved


def load_and_resolve_config(config_path, env_path=None):
    env_file = find_env_file() if env_path is None else Path(env_path)
    env_vars = load_env_file(env_file) if env_file else {}
    raw_text = Path(config_path).read_text(encoding="utf-8-sig")
    resolved_text, unresolved = resolve_env_variables(raw_text, env_vars)
    return json.loads(strip_jsonc_comments(resolved_text)), unresolved


def get_api_key(env_vars, key_name):
    return env_vars.get(key_name)


def check_mcp_keys(env_vars):
    return {
        srv: {
            "key_name": key_name,
            "present": bool(env_vars.get(key_name) or os.environ.get(key_name)),
            "key_length": len(env_vars.get(key_name) or os.environ.get(key_name) or ""),
        }
        for srv, key_name in KNOWN_MCP_KEYS.items()
    }
