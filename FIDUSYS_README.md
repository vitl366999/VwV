# FiduSys Experiential Space (v3.2-FIDUSYS-OMNI-STRATIFIED)

Опытное пространство инженера под управлением архитектуры **TD-HEMF-SSI v3.2** (смыслы `M01-M16`, `35` узлов Kahn DAG, `19` стратегий, `8` доменов, `10` агентов, `12` навыков, `9` команд).
Ядро, хронологическая SQLite WAL БД, фасад `core/service.py`, пайплайны, зонды и база знаний инкапсулированы в `.fidusys/`.

## Навигация

- Правила проекта и маршрутизация агентов: [AGENTS.md](AGENTS.md)
- Чеклист верификации после правок: [manage_fidusys_diff.md](manage_fidusys_diff.md)
- Быстрый старт и онбординг: [docs/USER_ONBOARDING_FLOW.md](docs/USER_ONBOARDING_FLOW.md)
- Граф способностей Kahn DAG: [docs/diagrams/capability_dag.md](docs/diagrams/capability_dag.md)
- Среда Arena AI, локальный Windows-корень и изоляция Google Drive: [docs/ARENA_AI_WORKSPACE.md](docs/ARENA_AI_WORKSPACE.md)
- Иерархия прав и безопасность Kilo Code: [docs/KILOCODE_AGENT_IGNORE_GUIDE.md](docs/KILOCODE_AGENT_IGNORE_GUIDE.md)
- База GUI-гайдов: [APPS_GUI_GUIDES/index.md](APPS_GUI_GUIDES/index.md)

## Основные точки входа

- `python .fidusys/cli.py status` — состояние проекции и активная цель
- `python .fidusys/cli.py next-step` — директива супервизора (`S0-S7`)
- `python .fidusys/cli.py reconcile` — сверка `state_manifest.json` и переиндексация SHA256
- `python .fidusys/tools/export_llm_context.py --mode dev` — срез проекта без тел контентных гайдов
