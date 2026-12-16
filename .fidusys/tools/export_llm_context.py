#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FiduSys v3.2 — Architecture & Source Code Collector (Deny-List SSoT Tool)
Supports --mode dev (default: excludes bodies of files marked dump_scope: content)
and --mode full (exports complete file bodies).
"""
import argparse
import os
import sys
import json
import re
import shutil
import subprocess
from pathlib import Path
from datetime import datetime, UTC

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

EXCLUDED_DIR_NAMES = {
    ".git", ".ai_pipeline", "node_modules", "__pycache__", ".pytest_cache",
    ".vscode-test", "tmp", "logs", ".tox", ".nox", "dist", "build"
}

EXCLUDED_EXTENSIONS = {
    ".pyc", ".pyo", ".pyd", ".db", ".sqlite", ".db-wal", ".db-shm", ".db-journal",
    ".png", ".jpg", ".jpeg", ".gif", ".ico", ".svg", ".webp", ".mp4", ".pdf",
    ".exe", ".dll", ".msi", ".lib", ".obj", ".bin", ".zip", ".tar", ".gz", ".rar", ".7z"
}

EXCLUDED_FILE_NAMES = {
    "agent-manager.json", "package-lock.json"
}


def sanitize(text: str) -> str:
    pattern = r'(?i)(x-api-key|Authorization|Bearer|apiKey|tavilyApiKey)(\s*[:=]\s*["\']?)(?!\{env:|\$\{)([^"\'\s,\}]{8,})'
    return re.sub(pattern, r'\1\2[MASKED_SECRET]', text)


def run_cmd(cmd: list[str]) -> str:
    try:
        exe = shutil.which(cmd[0])
        if not exe:
            return ""
        if os.name == "nt" and Path(exe).suffix == "":
            for ext in (".exe", ".cmd", ".bat"):
                cand = shutil.which(cmd[0] + ext)
                if cand:
                    exe = cand
                    break
        res = subprocess.run([exe, *cmd[1:]], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=PROJECT_ROOT, shell=False, check=False)
        return res.stdout.strip() if res.returncode == 0 else ""
    except Exception:
        return ""


def get_file_category(rel_path: str) -> str:
    if rel_path.startswith(".fidusys/core/"): return "Core Engine"
    elif rel_path.startswith(".fidusys/probes/"): return "Probes"
    elif rel_path.startswith(".fidusys/middleware/"): return "Middleware"
    elif rel_path.startswith(".fidusys/tools/"): return "Tools & MCP"
    elif rel_path.startswith(".fidusys/tests/"): return "Tests"
    elif rel_path.startswith(".fidusys/cheatsheets/"): return "Cheatsheets"
    elif rel_path.startswith(".fidusys/hooks/"): return "Hooks"
    elif rel_path.startswith(".kilo/agents/"): return "Kilo Agents"
    elif rel_path.startswith(".kilo/skills/"): return "Kilo Skills"
    elif rel_path.startswith(".kilo/commands/"): return "Kilo Commands"
    elif rel_path.startswith(".kilo/plugin/"): return "Kilo Plugins"
    elif rel_path.startswith(".kilo/rules/"): return "Kilo Ontology"
    elif rel_path.startswith(".vscode/"): return "VS Code Config"
    elif rel_path.startswith("APPS_GUI_GUIDES/"): return "APPS_GUI_GUIDES"
    elif rel_path.startswith("docs/"): return "Documentation"
    else: return "Project Root"


def is_content_scoped(text: str) -> bool:
    normalized = text.replace("\r\n", "\n")
    fm_match = re.match(r"\A---\n(.*?)\n---(?:\n|\Z)", normalized, re.DOTALL)
    if fm_match and re.search(r"(?m)^dump_scope:\s*['\"]?content['\"]?\s*$", fm_match.group(1)):
        return True
    for line in normalized.splitlines()[:15]:
        if line.strip().startswith("```"):
            break
        if re.match(r"^\s*<!--\s*fidusys:dump-scope=content\s*-->\s*$", line):
            return True
    return False


def export_context(mode: str = "dev") -> Path:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_file = PROJECT_ROOT / f"FiduSys_Architecture_Dump_{mode}_{ts}.md"
    lines = []

    def p(s=""):
        lines.append(s)

    p(f"# FiduSys v3.2 — Полная архитектурная карта и срез файлов проекта ({mode.upper()} MODE)")
    p()
    p(f"- **Дата генерации:** {datetime.now(UTC).isoformat()}")
    p(f"- **Корень проекта:** `{PROJECT_ROOT}`")
    p(f"- **Режим дампа:** `{mode}` (dev = исключение тел контентных гайдов; full = полная выгрузка)")
    p()

    # 1. Диагностика среды
    p("## 1. Диагностика окружения и рантайма\n")
    p("```text")
    p(f"OS: {sys.platform} ({os.name})")
    p(f"Python: {sys.version.split()[0]}")
    p(f"Git: {run_cmd(['git', '--version'])}")
    p(f"Node.js: {run_cmd(['node', '--version'])}")
    kilo_path = shutil.which("kilo")
    p(f"Kilo CLI: {run_cmd(['kilo', '--version']) if kilo_path else 'kilo binary not in PATH'}")
    branch = run_cmd(['git', 'rev-parse', '--abbrev-ref', 'HEAD'])
    commit = run_cmd(['git', 'rev-parse', '--short', 'HEAD'])
    p(f"Git Branch: {branch} (Commit: {commit})")
    status = run_cmd(['git', 'status', '-s'])
    p(f"Git Status:\n{status if status else 'Clean (working tree clean)'}")
    p("```\n")

    # 2. Глобальный конфиг Kilo
    p("## 2. Глобальная конфигурация Kilo Code (~/.config/kilo/kilo.jsonc)\n")
    global_kilo = Path.home() / ".config" / "kilo" / "kilo.jsonc"
    if global_kilo.exists():
        p("```jsonc")
        p(sanitize(global_kilo.read_text(encoding="utf-8-sig").strip()))
        p("```\n")

    # 3. Обход каталогов
    collected_files = []
    dirs_collected = set()

    for root, dirs, files in os.walk(PROJECT_ROOT):
        dirs[:] = [d for d in dirs if d not in EXCLUDED_DIR_NAMES and not any(ex in Path(root, d).parts for ex in EXCLUDED_DIR_NAMES)]
        rel_root = Path(root).relative_to(PROJECT_ROOT).as_posix()
        if rel_root != ".":
            dirs_collected.add(rel_root)

        for f in files:
            fpath = Path(root) / f
            rel_path = fpath.relative_to(PROJECT_ROOT).as_posix()

            if f in EXCLUDED_FILE_NAMES: continue
            if fpath.suffix.lower() in EXCLUDED_EXTENSIONS: continue
            if f.startswith(".env") and f != ".env.example": continue
            if f.startswith("FiduSys_Architecture_Dump_"): continue

            collected_files.append(fpath)

    collected_files.sort(key=lambda x: x.relative_to(PROJECT_ROOT).as_posix())

    p("## 3. Топология структуры каталогов\n```text\n.")
    for d in sorted(dirs_collected):
        p(f"├── {d}/")
    p("```\n")

    p("## 4. Реестр проектных файлов\n")
    p("| Относительный путь | Размер (Б) | Строк | Категория | Статус в дампе |")
    p("| :--- | ---: | ---: | :--- | :--- |")

    file_contents = {}
    for path in collected_files:
        rel = path.relative_to(PROJECT_ROOT).as_posix()
        size = path.stat().st_size
        try:
            txt = path.read_text(encoding="utf-8", errors="ignore")
            lines_cnt = len(txt.splitlines())
        except Exception:
            txt = ""
            lines_cnt = 0
        file_contents[rel] = txt

        is_content = is_content_scoped(txt)
        status_tag = "EXCLUDED (content)" if (mode == "dev" and is_content) else "INCLUDED"
        cat = get_file_category(rel)
        p(f"| `{rel}` | {size} | {lines_cnt} | {cat} | {status_tag} |")
    p()

    p("## 5. Содержимое файлов архитектуры и реализации\n")
    lang_map = {
        "py": "python", "json": "json", "jsonc": "jsonc",
        "ts": "typescript", "js": "javascript", "ps1": "powershell",
        "psm1": "powershell", "md": "markdown", "sh": "bash"
    }

    for path in collected_files:
        rel_str = path.relative_to(PROJECT_ROOT).as_posix()
        content = file_contents.get(rel_str, "")
        ext = path.suffix.lstrip(".").lower()
        lang = lang_map.get(ext, "text")

        p(f"### Файл: `{rel_str}`\n")
        if rel_str == ".fidusys/state_manifest.json":
            try:
                data = json.loads(content)
                state = data.get("state", {})
                p(f"_[Выжимка манифеста: {len(state)} ключей]_\n\n```json")
                summary = {
                    "manifest_version": data.get("manifest_version"),
                    "state_hash": data.get("state_hash"),
                    "total_keys": len(state),
                    "registered_keys": sorted(state.keys())
                }
                p(json.dumps(summary, indent=2, ensure_ascii=False))
                p("```\n")
            except Exception as e:
                p(f"_(Ошибка чтения манифеста: {e})_\n")
            continue

        if mode == "dev" and is_content_scoped(content):
            p("_[Контентный файл исключён из dev-дампа (dump_scope: content). Используйте --mode full для полной выгрузки]_\n")
            continue

        p(f"```{lang}\n{sanitize(content.rstrip())}\n```\n")

    out_file.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return out_file


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["dev", "full"], default="dev", help="Dump mode")
    args = parser.parse_args()
    out = export_context(args.mode)
    print(f"[OK] Сгенерирован срез ({args.mode}): {out} ({out.stat().st_size} байт)")
