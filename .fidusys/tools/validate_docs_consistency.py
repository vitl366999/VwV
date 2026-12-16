#!/usr/bin/env python3
"""Full consistency & security validator for FiduSys v3.2 + Kilo Code + APPS_GUI_GUIDES."""

import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
FIDUSYS_ROOT = PROJECT_ROOT / ".fidusys"
KILO_ROOT = PROJECT_ROOT / ".kilo"

sys.path.insert(0, str(FIDUSYS_ROOT))
from core.topology import (
    CANONICAL_AGENTS as _TOPOLOGY_AGENTS,
    CANONICAL_DOMAINS,
    NODE_TO_PROBE_HINT,
    STANDARD_CAPABILITIES,
    STANDARD_STRATEGIES,
)
from probes.host_probes import PROBE_CATALOG
from tools.jsonc_utils import load_jsonc
from tools.validate_kilo import LOCAL_KILO, audit_kilo_config

CANONICAL_AGENTS = set(_TOPOLOGY_AGENTS)


def check_kilo_schema_and_security() -> tuple[bool, list[str]]:
    errors = audit_kilo_config(LOCAL_KILO, "LOCAL")
    return len(errors) == 0, errors


def check_plugins_format() -> tuple[bool, list[str]]:
    errors = []
    pdir = KILO_ROOT / "plugin"
    for ts in pdir.glob("*.ts"):
        txt = ts.read_text(encoding="utf-8")
        if "export default {" not in txt or "server:" not in txt:
            errors.append(f"{ts.name}: missing @kilocode/plugin descriptor")
        if "safety_auditor.py" in txt:
            errors.append(f"{ts.name}: must not spawn safety_auditor.py")
    return len(errors) == 0, errors


def check_agent_sync_and_permissions() -> tuple[bool, list[str]]:
    errors = []
    cfg = load_jsonc(KILO_ROOT / "kilo.jsonc")
    kilo_agents = {k for k in cfg.get("agent", {}).keys() if k.startswith("fidusys-")}
    agent_dir = KILO_ROOT / "agents"
    agent_files = (
        {f.stem for f in agent_dir.glob("fidusys-*.md")}
        if agent_dir.exists()
        else set()
    )

    agents_md = PROJECT_ROOT / "AGENTS.md"
    md_text = agents_md.read_text(encoding="utf-8") if agents_md.exists() else ""
    md_agents = {
        m.group(1)
        for m in re.finditer(r"`(fidusys-[a-z-]+)`", md_text)
        if m.group(1) in CANONICAL_AGENTS
    }

    for agent in CANONICAL_AGENTS:
        miss = []
        if agent not in kilo_agents:
            miss.append("kilo.jsonc")
        if agent not in agent_files:
            miss.append(".kilo/agents/*.md")
        if agent not in md_agents:
            miss.append("AGENTS.md")
        if miss:
            errors.append(f"{agent} missing in: {', '.join(miss)}")

    for f in agent_dir.glob("fidusys-*.md") if agent_dir.exists() else []:
        txt = f.read_text(encoding="utf-8")
        if not txt.startswith("---"):
            errors.append(f"{f.name}: missing YAML frontmatter")
        if re.search(r"(?m)^  (read|edit|bash):\s*allow\s*$", txt):
            errors.append(
                f"{f.name}: scalar allow overrides root deny (last matching rule wins)"
            )
        if re.search(r"(?m)^model:\s*", txt):
            errors.append(f"{f.name}: hardcodes model instead of inheriting")
    return len(errors) == 0, errors


def check_no_legacy_syntax_and_dirs() -> tuple[bool, list[str]]:
    errors = []
    for d in ("agents", "commands", "skills", "plugin", "rules"):
        if not (KILO_ROOT / d).is_dir():
            errors.append(f"Missing .kilo/{d}/")
    for legacy in ("agent", "command", "skill"):
        if (KILO_ROOT / legacy).exists():
            errors.append(f"Legacy directory .kilo/{legacy}/ still exists")
    for path in list(KILO_ROOT.rglob("*.md")) + list(
        (PROJECT_ROOT / "docs").rglob("*.md")
    ):
        txt = path.read_text(encoding="utf-8")
        if "/fidusys:" in txt:
            errors.append(
                f"{path.relative_to(PROJECT_ROOT)}: contains legacy /fidusys: colon syntax"
            )
        if "python -m .fidusys" in txt:
            errors.append(
                f"{path.relative_to(PROJECT_ROOT)}: contains invalid python -m .fidusys"
            )
    for skill_md in (KILO_ROOT / "skills").rglob("*.md"):
        stxt = skill_md.read_text(encoding="utf-8")
        for legacy_agent in ("fidusys-network-technician", "fidusys-lab-builder"):
            if legacy_agent in stxt:
                errors.append(f"{skill_md.relative_to(PROJECT_ROOT)}: references deprecated agent {legacy_agent}")
    for cs in (FIDUSYS_ROOT / "cheatsheets").glob("*.md"):
        in_fence = False
        for line in cs.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence and "fidusys:dump-scope" in line:
                errors.append(f"{cs.relative_to(PROJECT_ROOT)}: contains dump-scope marker inside code fence")
                break
    return len(errors) == 0, errors


def check_dag_probe_parity() -> tuple[bool, list[str]]:
    errors = []
    cap_names = {c[0] for c in STANDARD_CAPABILITIES}
    if "capabilities.gui-guides.ready" not in cap_names:
        errors.append("Missing 8th domain capabilities.gui-guides.ready in topology.py")
    for sid, target, reqs, _ in STANDARD_STRATEGIES:
        if target not in cap_names:
            errors.append(
                f"Strategy {sid} target {target} not in STANDARD_CAPABILITIES"
            )
        for r in reqs:
            if r not in cap_names:
                errors.append(f"Strategy {sid} req {r} not in STANDARD_CAPABILITIES")
    for node, probe_id in NODE_TO_PROBE_HINT.items():
        if probe_id not in PROBE_CATALOG:
            errors.append(f"Probe {probe_id} for {node} missing from PROBE_CATALOG")
        else:
            p = PROBE_CATALOG[probe_id]
            expected_key = f"{p.target_entity}.{p.target_attribute}"
            if expected_key != node:
                errors.append(
                    f"Probe {probe_id} emits {expected_key} != DAG node {node}"
                )
    mcp_txt = (FIDUSYS_ROOT / "mcp_server.py").read_text(encoding="utf-8")
    if "gui-guides" not in CANONICAL_DOMAINS or "CANONICAL_DOMAINS" not in mcp_txt or '"fidusys_zpd_complete"' not in mcp_txt:
        errors.append("mcp_server.py missing CANONICAL_DOMAINS (gui-guides) or fidusys_zpd_* tools")
    return len(errors) == 0, errors


def check_gui_guides_tree() -> tuple[bool, list[str]]:
    errors = []
    gui = PROJECT_ROOT / "APPS_GUI_GUIDES"
    for req in (
        "AGENTS.md",
        "DOCS_STANDARD.md",
        "index.md",
        "_workflows/index.md",
        "_learning/index.md",
        "vmware-ws/index.md",
        "vmware-ws/virtual-network-editor/index.md",
    ):
        if not (gui / req).is_file():
            errors.append(f"Missing APPS_GUI_GUIDES/{req}")
    if not (gui / "vmware-ws" / "_assets").is_dir():
        errors.append("Missing APPS_GUI_GUIDES/vmware-ws/_assets/")

    agents_txt = (
        (gui / "AGENTS.md").read_text(encoding="utf-8")
        if (gui / "AGENTS.md").exists()
        else ""
    )
    std_txt = (
        (gui / "DOCS_STANDARD.md").read_text(encoding="utf-8")
        if (gui / "DOCS_STANDARD.md").exists()
        else ""
    )
    for marker in ("M15", "M16", "[MANUAL HOST EXECUTION ONLY]", "state_manifest.json"):
        if marker not in agents_txt:
            errors.append(f"APPS_GUI_GUIDES/AGENTS.md missing {marker}")
        if marker not in std_txt:
            errors.append(f"APPS_GUI_GUIDES/DOCS_STANDARD.md missing {marker}")

    for p in gui.rglob("*.md"):
        txt = p.read_text(encoding="utf-8")
        if re.search(r"(?m)^status:\s*['\"]?verified", txt):
            m = re.search(r"(?m)^source_ref:\s*['\"]?([^\r\n'\"]+)", txt)
            if not m or not (p.parent / m.group(1).strip()).exists():
                errors.append(
                    f"{p.relative_to(PROJECT_ROOT)}: verified node has missing source_ref image"
                )

    vne = gui / "vmware-ws" / "virtual-network-editor" / "index.md"
    if vne.exists():
        txt = vne.read_text(encoding="utf-8")
        if "vmnetlib.exe" in txt:
            errors.append(
                "virtual-network-editor/index.md references non-existent vmnetlib.exe"
            )
        if "vnetlib64.exe" not in txt:
            errors.append("virtual-network-editor/index.md missing real vnetlib64.exe")
    return len(errors) == 0, errors


def check_gui_workflow_assets() -> tuple[bool, list[str]]:
    errors = []
    req_kilo = [
        KILO_ROOT / "skills" / "gui-guide-synthesis" / "SKILL.md",
        KILO_ROOT / "commands" / "fidusys-gui-node.md",
        KILO_ROOT / "commands" / "fidusys-gui-quiz.md",
    ]
    for p in req_kilo:
        if not p.is_file():
            errors.append(f"Missing {p.relative_to(PROJECT_ROOT)}")
    sup_txt = (KILO_ROOT / "agents" / "fidusys-supervisor.md").read_text(
        encoding="utf-8"
    )
    if "APPS_GUI_GUIDES/" not in sup_txt or "M15" not in sup_txt:
        errors.append(
            "fidusys-supervisor.md missing APPS_GUI_GUIDES routing or M15 protocol"
        )
    return len(errors) == 0, errors


def check_no_retired_local_root() -> tuple[bool, list[str]]:
    errors = []
    retired = "FiduSys_v" + "261212"
    current = "FiduSys_v261216_arena_ai"
    targets = [
        KILO_ROOT / "kilo.jsonc",
        PROJECT_ROOT / "AGENTS.md",
        PROJECT_ROOT / "FIDUSYS_README.md",
        PROJECT_ROOT / "manage_fidusys_diff.md",
    ]
    targets += list((PROJECT_ROOT / "docs").rglob("*.md"))
    targets += list(KILO_ROOT.rglob("*.md"))
    targets += list(KILO_ROOT.rglob("*.jsonc"))
    for path in targets:
        if path.is_file() and retired in path.read_text(encoding="utf-8"):
            errors.append(
                f"{path.relative_to(PROJECT_ROOT)}: contains retired local root"
            )
    kilo_raw = (KILO_ROOT / "kilo.jsonc").read_text(encoding="utf-8")
    if current not in kilo_raw:
        errors.append(
            ".kilo/kilo.jsonc: missing current local root FiduSys_v261216_arena_ai"
        )
    from tools.sync_kilo_paths import audit_kilo_paths

    for e in audit_kilo_paths(KILO_ROOT / "kilo.jsonc"):
        errors.append(f".kilo/kilo.jsonc: {e}")
    return len(errors) == 0, errors


def main() -> int:
    checks = [
        ("kilo.jsonc schema & permission order", check_kilo_schema_and_security),
        ("@kilocode/plugin descriptors", check_plugins_format),
        (
            "10 agents sync & least-privilege permissions",
            check_agent_sync_and_permissions,
        ),
        ("No legacy /fidusys: syntax or legacy dirs", check_no_legacy_syntax_and_dirs),
        ("Kahn DAG <-> EpistemicProbe 1:1 parity (8 domains)", check_dag_probe_parity),
        ("APPS_GUI_GUIDES tree, rules & factuality", check_gui_guides_tree),
        ("GUI skill, commands & supervisor routing", check_gui_workflow_assets),
        ("No retired local Windows root (Arena profile)", check_no_retired_local_root),
    ]
    failed = 0
    for title, fn in checks:
        ok, errs = fn()
        print(f"  [{'PASS' if ok else 'FAIL'}] {title}")
        for e in errs:
            print(f"     - {e}")
        if not ok:
            failed += 1
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
