# 04_security_and_zpd.md: Политики безопасности (M11) и ZPD-скаффолдинг (M07)

> On-demand спецификация безопасности и педагогического контура.

## 1. Иерархия безопасности Kilo Code (SSoT: `.kilo/kilo.jsonc`)

- **Last Matching Rule Wins:** в словарях `permission.{read,edit,bash}` правило `"*"` всегда идёт первым, далее `allow`, далее конкретные `deny` (с точечным допуском `.env.example` после `**/.env*`).
- **Агенты без локальных переопределений:** файлы `.kilo/agents/*.md` не содержат `permission:` и `model:`.
- **Плагин `fidusys-safety-guard.ts`:** разбирает команды `bash` по сегментам (`&&`, `||`, `;`, `|`, перевод строки), блокирует `Invoke-Expression`/`iex`, чтение/изменение `.env`, `*.db*`, `*.sqlite*`, `*.pem`, `*.key` (допуская `.env.example`) и модификацию `.fidusys/core/**`, `middleware/**`.
- **Политика хоста (M11):** деструктивные команды и повышение прав на хосте запрещены; эксперименты выполняются внутри гостей VMware (`vmrun -T ws runProgramInGuest`) либо маркируются `[MANUAL HOST EXECUTION ONLY]`.
- **Среда и перезагрузка:** `fidusys-hooks.ts` выставляет `PYTHONUTF8=1`; после правок `.kilo/kilo.jsonc` или `.kilo/plugin/*.ts` требуется **Developer: Reload Window**.

## 2. Протокол ZPD-скаффолдинга (M07, M03)

- **On-Demand Quiz Policy:** квизы и развивающие задания (`fidusys-scaffolder`, команда `fidusys-gui-quiz`) запускаются **строго по запросу пользователя**; автоматический запуск квиза после чтения материалов или компиляции гайдов отключён.
- **ZPD Kanban (`agent_delegation.py`):** `BACKLOG -> READY (WIP=3) -> IN_PROGRESS (WIP=1) -> REVIEW (WIP=2) -> DONE`. Вызов `zpd-complete` (`fidusys_zpd_complete`) с `dod_met=True` атомарно переводит задачу в `DONE` и обновляет `user_experience_space`.
- **Граница кода (M07):** при обучении не пишем боевой скрипт за пользователя; применяем последовательность `L1 (права/состояние) -> L2 (ветвления/влияние) -> L3 (траблшутинг/CLI)` по 1 вопросу за ход с Elaborated Feedback. Учебные конспекты хранятся в `APPS_GUI_GUIDES/_learning/**`.
