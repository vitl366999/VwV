---
name: fidusys-core-runtime
description: FiduSys Core Runtime - ChronoEngine WAL, Experiential Space FSM lifecycles, Inbound and Outbound telemetry pipelines
---

# FiduSys Core Runtime Skill (M03, M05, M06)

- **ChronoEngine:** SQLite WAL база `.fidusys/chrono_state.db` (`BEGIN IMMEDIATE`, optimistic locking, append-only `event_journal`). Приоритет источников: `measured(4) > user_declared(3) > inferred(2) > external(1)`. Компактация при 500 событиях до 100 с сохранением SHA256-снимка.
- **Experiential Space FSM:** жизненный цикл `S0 -> S1 (GOAL_ELICITATION) -> S3 -> S4 -> S5 (REMEDIATION) | S6 (SCAFFOLDING_TASK)`. Мета-фаза S7 compaction с восстановлением `previous_phase`.
- **Inbound Pipeline:** `ANSI/NUL Clean -> JSON Extract -> Debounce (250ms) -> RingBuffer -> Confidence Weight -> ChronoEngine`.
- **Outbound Pipeline:** `Safety Auditor -> Dynamic UserPolicies -> Subprocess (5s) -> Fallback JSON`.
