# 03_core_runtime_and_contracts.md: Ядро, FSM, Kahn DAG и контракты делегирования

> On-demand спецификация рантайма `.fidusys/`.

## 1. ChronoEngine, Reconciler и Topology (M03, M04, M10)

- **ChronoEngine (`.fidusys/core/chrono_engine.py`):** SQLite WAL (`.fidusys/chrono_state.db`), транзакции `BEGIN IMMEDIATE`, оптимистическая блокировка по `version`, приоритет источников `measured(4) > user_declared(3) > inferred(2) > external(1)`. Компактация при `event_journal >= 500` (сохраняет SHA256-снимок в `state_snapshots` и `100` последних событий).
- **Kahn Arbiter & Topology (`.fidusys/core/kahn_arbiter.py`, `topology.py`):** топологическая сортировка `O(V+E)`. Уверенность стратегии: `prod(req_confidences) * confidence_decay` (порог пререквизита `0.7`, цели `0.75` в `.fidusys/config.json`); выведенный факт не занижает более высокую измеренную уверенность. `TeleologicalSupervisor` засчитывает булевы `True` и непустые позитивные строки (напр., версию SQLite).
- **Reconciler (`.fidusys/core/reconciler.py`):** проверяет непустой `state_hash`, разбирает ключи через `rsplit(".", 1)`, игнорирование приоритетом учитывает как `conflicts`, индексирует `.fidusys/cheatsheets/*.md` и `APPS_GUI_GUIDES/**/*.md` в `state_manifest.json` (`newline="LF"`).

## 2. Машина состояний FSM (S0-S7) и Pipelines (M05, M06)

- **ExperientialSpaceFSM (`core/fsm.py`):** `S0 -> S1 (GOAL_ELICITATION) -> S3 -> S4 -> S5 (REMEDIATION) | S6 (SCAFFOLDING_TASK)`. Разрешены циклы `S1..S5 -> S1` (история `<= 100`), мета-фаза `S7_COMPACTING` с возвратом `previous_phase`, флаг `compaction_recommended`.
- **Inbound Pipeline:** `ANSI/NUL Clean -> JSON Extract -> Debounce (250ms) -> RingBuffer -> Confidence Weight -> ChronoEngine`.
- **Outbound Pipeline:** `Safety Auditor -> Dynamic user_policies из БД (default no_admin_elevation=True) -> UTF-8 Subprocess (5s) -> Fallback JSON`. Windows-зонды используют `([string][char]10)` вместо литерала backtick-n.

## 3. Унифицированный контракт делегирования субагентов (M08)

- Субагенты (`mode: subagent`) работают неинтерактивно через инструмент `task` и не задают вопросы пользователю напрямую.
- **Входной контракт (`HandoffContract`):** `goal_id`, `domain`, `utility_cause`, `context/scope`.
- **Выходной контракт:**
  - `report`: структурированный результат анализа/выполнения;
  - `verification`: фактическая команда/критерий проверки;
  - `[STEP_PROPOSAL]` (если требуется действие/вопрос пользователю): `why`, `action`, `expected_output` (супервизор задаёт строго по 1 шагу, M15).
