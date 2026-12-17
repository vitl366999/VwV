#!/usr/bin/env python3
"""Portable auditor/fixer for absolute Windows MCP paths in .kilo/kilo.jsonc.

Universality model: the whole repository is project-root relative EXCEPT the
local Kilo MCP commands, where Kilo needs absolute paths and the project
forbids ${workspaceFolder}. This tool keeps those absolute paths consistent
(single root, repo-relative suffixes must exist) from any OS, and can rewrite
the root prefix when the Windows clone is moved/renamed. Arena runs --check
(read-only); --set-root is a Local Windows Host operation.
"""

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools.jsonc_utils import load_jsonc

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_KILO = PROJECT_ROOT / ".kilo" / "kilo.jsonc"
CANONICAL_ROOT = r"D:\Projects\FiduSys_v261216_arena_ai"

ROOT_RE = re.compile(r"^(?P<root>.+?FiduSys_[^\\]+)\\(?P<suffix>.+)$")
NEW_ROOT_RE = re.compile(r"^[A-Za-z]:\\(?:[^\\]+\\)*FiduSys_[^\\]+$")


def find_fidusys_paths(cfg: dict) -> list[tuple[str, str, str]]:
    """Return (server, root, suffix) for every MCP command arg under a FiduSys root."""
    found = []
    for server, server_cfg in cfg.get("mcp", {}).items():
        command = server_cfg.get("command") if isinstance(server_cfg, dict) else None
        if not isinstance(command, list):
            continue
        for arg in command:
            match = ROOT_RE.match(str(arg))
            if match and match.group("suffix").startswith(".fidusys"):
                found.append((server, match.group("root"), match.group("suffix")))
    return found


def _norm_root(root: str) -> str:
    return root.replace("/", "\\").rstrip("\\").lower()


def audit_kilo_paths(path: Path, canonical_root: str = CANONICAL_ROOT) -> list[str]:
    """Errors if kilo.jsonc MCP paths drift: multiple roots, wrong canonical
    root, or a repo-relative suffix that does not exist in this checkout.
    Works identically on Windows and in the Linux sandbox (never executes
    the Windows paths, only parses and resolves their relative suffixes)."""
    errors: list[str] = []
    found = find_fidusys_paths(load_jsonc(path))
    if not found:
        return ["no MCP command paths under a FiduSys_* root found"]
    roots = {root for _, root, _ in found}
    if len(roots) > 1:
        errors.append(f"multiple distinct local roots: {sorted(roots)}")
    elif _norm_root(next(iter(roots))) != _norm_root(canonical_root):
        errors.append(
            f"local root {next(iter(roots))} != canonical {canonical_root} "
            "(run --set-root on the Local Windows Host)"
        )
    for server, _root, suffix in found:
        if not (PROJECT_ROOT / suffix.replace("\\", "/")).is_file():
            errors.append(f"{server}: suffix missing in repo: {suffix}")
    return errors


def set_kilo_root(path: Path, new_root: str) -> int:
    """Rewrite the single local root prefix in kilo.jsonc (JSON-escaped form).
    Returns the number of rewritten paths. Preserves LF / UTF-8 without BOM."""
    if not NEW_ROOT_RE.match(new_root):
        raise ValueError(
            "new root must look like <Drive>:\\\\...\\\\FiduSys_<suffix>, "
            f"got: {new_root!r}"
        )
    roots = {root for _, root, _ in find_fidusys_paths(load_jsonc(path))}
    if len(roots) != 1:
        raise ValueError(f"expected exactly one distinct local root, got: {sorted(roots)}")
    old_root = next(iter(roots))
    raw = path.read_text(encoding="utf-8")
    old_esc = old_root.replace("\\", "\\\\")
    count = raw.count(old_esc)
    if count == 0:
        raise ValueError(f"root {old_root!r} not found in raw {path}")
    path.write_bytes(raw.replace(old_esc, new_root.replace("\\", "\\\\")).encode("utf-8"))
    return count


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit/fix absolute MCP paths in .kilo/kilo.jsonc")
    parser.add_argument("--check", action="store_true", help="verify single canonical root + existing suffixes")
    parser.add_argument("--any-root", action="store_true", help="with --check: accept any single root")
    parser.add_argument("--set-root", metavar="ROOT", help="rewrite root prefix to ROOT (Local Windows Host)")
    parser.add_argument("--kilo", type=Path, default=DEFAULT_KILO, help="path to kilo.jsonc")
    args = parser.parse_args()

    if args.set_root:
        rewritten = set_kilo_root(args.kilo, args.set_root)
        print(f"rewrote {rewritten} MCP path(s) to {args.set_root} in {args.kilo}")
        print("next: --check, then `kilo config check` and reload Kilo/VS Code")
        return 0

    errors = [] if args.any_root else audit_kilo_paths(args.kilo)
    if args.any_root and not errors:
        found = find_fidusys_paths(load_jsonc(args.kilo))
        roots = {root for _, root, _ in found}
        errors = [] if len(roots) == 1 and all(
            (PROJECT_ROOT / suffix.replace("\\", "/")).is_file() for _, _, suffix in found
        ) else [f"inconsistent roots or missing suffixes: {sorted(roots)}"]
    if errors:
        print("FAIL:")
        for error in errors:
            print(f"  - {error}")
        return 1
    found = find_fidusys_paths(load_jsonc(args.kilo))
    roots = sorted({root for _, root, _ in found})
    print(f"OK: {len(found)} MCP path(s), single root: {roots}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
