---
name: gui-guide-synthesis
description: APPS_GUI_GUIDES synthesis - procedural workflow for 1:1 UI guides and on-demand 3-tier ZPD quiz (L1->L2->L3)
---

# GUI Guide Synthesis Skill (`APPS_GUI_GUIDES/`, M07 / M09 / M15 / M16)

> Структурный контракт и обязательные поля описаны в `APPS_GUI_GUIDES/DOCS_STANDARD.md`; правила скоупа — в `APPS_GUI_GUIDES/AGENTS.md`.

## 1. Процедура компиляции узла (`/fidusys-gui-node`)

1. Проверить цель (`python .fidusys/cli.py next-step`, при `S1` согласовать `gui-guides` или `vmware-lab`) и целостность дерева (`python .fidusys/cli.py probe probe_gui_guides_structure --auto`).
2. Разделить анализ и запись: доменный субагент (`fidusys-vm-orchestrator` / `fidusys-net-architect`) разбирает скриншот, права и ветвления; `fidusys-cheatsheet-compiler` собирает `index.md` по схеме `DOCS_STANDARD.md` (без вырезания *Когда использовать / НЕ использовать* и *Карты влияния*, `M16`; флаги CLI сверены с мануалами, `M09`).
3. Поместить скриншоты в `<app-slug>/_assets/`; статус `verified` ставить только при существующем файле `source_ref`.
4. Зафиксировать в индексе: `python .fidusys/cli.py reconcile` и `python .fidusys/tools/validate_docs_consistency.py`.

## 2. Протокол одношагового ZPD-квиза (`/fidusys-gui-quiz`, строго по запросу M07)

1. Проверить очередь через MCP `fidusys_zpd_list` и загрузить только целевой `index.md` + `APPS_GUI_GUIDES/_learning/index.md` (`M12`).
2. Задавать **строго 1 вопрос или практическое действие за ход** (`M15`), двигаясь по уровням:
   - **L1:** права, UAC, состояния активности и блокировок;
   - **L2:** ветвления UI и влияние на *Хост-ОС*, *Гостевые ВМ* и *Службы*;
   - **L3:** траблшутинг и сопоставление с `[Exact CLI]` / конфигом.
3. После каждого ответа выдавать **Elaborated Feedback** (почему верно + edge-case, либо что сломается в лабе + наводящий вопрос), не подменяя самостоятельное решение пользователя.
4. По завершении серии зафиксировать прогресс через `fidusys_zpd_complete` (`dod_met=True` атомарно переводит задачу в `DONE` и обновляет `user_experience_space`).
