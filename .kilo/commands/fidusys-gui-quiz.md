---
description: Одношаговый ZPD-квиз (L1 -> L2 -> L3) по узлу APPS_GUI_GUIDES с записью мастерства
agent: fidusys-scaffolder
---

Проведи одношаговый ZPD-квиз по теме (`$ARGUMENTS`, по умолчанию `APPS_GUI_GUIDES/vmware-ws/virtual-network-editor/index.md`):
1. Проверь текущую ZPD-очередь через MCP `fidusys_zpd_list` и прочитай только целевой `index.md` + `APPS_GUI_GUIDES/_learning/index.md` (M12).
2. Выдай пользователю **строго ОДИН вопрос** текущего уровня (`L1` права/состояние -> `L2` ветвления/влияние -> `L3` траблшутинг/CLI) с пояснением цели вопроса и ОСТАНОВИСЬ в ожидании ответа (M15).
3. После ответа дай Elaborated Feedback и по завершении квиза зафиксируй результат через `fidusys_zpd_complete` (`dod_met=True` автоматически переводит задачу в `DONE`).
