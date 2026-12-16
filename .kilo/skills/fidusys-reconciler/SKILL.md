---
name: fidusys-reconciler
description: Multi-Agent Reconciliation - state_manifest.json, SHA256, rsplit, conflict resolution
---

# FiduSys Reconciler Skill (M10)

- Проверка непустого `state_hash`, разбор ключей через `rsplit(".", 1)`, сохранение локальных фактов более высокого приоритета (ответ `Ignored:` учитывается как `conflicts`, а не `applied`), запись манифеста с `newline="\n"`.
- Индексация `.fidusys/cheatsheets/*.md` и `APPS_GUI_GUIDES/**/*.md` через `index_knowledge_artifacts()` автоматически удаляет устаревшие ключи удалённых с диска файлов. Команда: `/fidusys-reconcile`.
