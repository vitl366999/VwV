import json
import os
import re
from pathlib import Path


def run_probe(project_root: str = "") -> str:
    root_dir = Path(project_root) if project_root else Path(__file__).resolve().parent.parent.parent
    gui_dir = root_dir / "APPS_GUI_GUIDES"
    required = [
        "AGENTS.md",
        "DOCS_STANDARD.md",
        "index.md",
        "_workflows/index.md",
        "_learning/index.md",
        "vmware-ws/index.md",
        "vmware-ws/_assets",
    ]
    missing = [r for r in required if not (gui_dir / r).exists()]
    md_files = sorted(gui_dir.rglob("*.md")) if gui_dir.exists() else []
    broken_refs = []
    for p in md_files:
        txt = p.read_text(encoding="utf-8")
        if re.search(r"(?m)^status:\s*['\"]?verified", txt):
            m = re.search(r"(?m)^source_ref:\s*['\"]?([^\r\n'\"]+)", txt)
            if m and not (p.parent / m.group(1).strip()).exists():
                broken_refs.append(f"{p.relative_to(root_dir)} -> {m.group(1).strip()}")
    ok = gui_dir.is_dir() and len(missing) == 0 and len(broken_refs) == 0
    return json.dumps({
        "entity_id": "workstation.gui_guides",
        "attribute": "structured",
        "value": ok,
        "files_count": len(md_files),
        "missing": missing,
        "broken_refs": broken_refs,
        "confidence": 1.0,
    }, ensure_ascii=False)


if __name__ == "__main__":
    print(run_probe(os.environ.get("FIDUSYS_PROJECT_ROOT", "")))
