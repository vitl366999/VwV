---
description: Разобрать скриншот GUI или узел APPS_GUI_GUIDES по стандарту 1:1 и синхронизировать SHA256
agent: fidusys-supervisor
---

Обработай запрос пользователя для `APPS_GUI_GUIDES/` (`$ARGUMENTS`) строго по протоколу:
1. Выполни `python .fidusys/cli.py next-step`. При отсутствии цели (`S1`) согласуй цель в домене `gui-guides` (или `vmware-lab`) с `UtilityCause` (>= 10 символов).
2. Запусти зонд структуры: `python .fidusys/cli.py probe probe_gui_guides_structure --auto`.
3. Делегируй разбор окна доменному субагенту (`fidusys-vm-orchestrator` / `fidusys-net-architect`) и компиляцию `index.md` субагенту `fidusys-cheatsheet-compiler` (навык `gui-guide-synthesis`, M16 без урезаний).
4. После правки выполни `python .fidusys/cli.py reconcile` и `python .fidusys/tools/validate_docs_consistency.py`.
5. Узел готов к практическому использованию; развивающий ZPD-квиз запускается пользователем по запросу через `/fidusys-gui-quiz` (M07).
