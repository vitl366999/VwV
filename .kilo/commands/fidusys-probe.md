---
description: Запуск диагностического зонда FiduSys по probe_id или авто-выбору
agent: fidusys-supervisor
---

Запусти диагностический зонд FiduSys:
1. Если аргумент (`$ARGUMENTS`) не указан, проверь `recommended_probe` из `/fidusys-next-step` или выбери нужный зонд из каталога (`probe_python_env`, `probe_git_cli`, `probe_sqlite_integrity`, `probe_windows_ready`, `probe_gui_guides_structure` и др.).
2. Выполни: `python .fidusys/cli.py probe <probe_id> --auto` (без `--auto` при необходимости получить Fallback JSON-контракт, M06).
