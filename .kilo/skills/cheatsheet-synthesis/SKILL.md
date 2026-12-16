---
name: cheatsheet-synthesis
description: Cheatsheet synthesis - canonical format, provenance, SHA256 in state_manifest.json
---

# Cheatsheet Synthesis Skill (M09)

- **Обязательные разделы (RU или EN):** Симптомы / Symptoms, Первопричина / Root Cause, Экспресс-команда CLI / Express CLI, Пошаговое решение / Step-by-step Solution, Критерий верификации / Verification Criteria, Провенанс / Provenance.
- **Провенанс без цикла:** SHA256 не вшивается в сам `.md` (иначе самореферентный цикл), а индексируется через `python .fidusys/cli.py reconcile` в `.fidusys/state_manifest.json` (`hash_registry: .fidusys/state_manifest.json`).
