# Стратегия поддержания актуальности (FiduSys v3.2 + Kilo Code + APPS_GUI_GUIDES)

## Матрица: изменение -> обязательные гейты

- `.fidusys/cheatsheets/**` или `APPS_GUI_GUIDES/**` -> `python .fidusys/cli.py reconcile` и `python .fidusys/tools/validate_docs_consistency.py`
- `.kilo/kilo.jsonc`, `.kilo/plugin/*.ts`, `.kilocodeignore` -> `python .fidusys/tools/validate_kilo.py --mcp`, `python .fidusys/tools/sync_kilo_paths.py --check`, `kilo config check` и `/reload` (в VS Code — **Developer: Reload Window**)
- `.kilo/agents/**`, `.kilo/skills/**`, `.kilo/commands/**`, `.kilo/rules/**`, `docs/**` -> `python .fidusys/tools/validate_docs_consistency.py`
- `.fidusys/{core,middleware,probes,tools,tests}/*.py`, `cli.py`, `mcp_server.py` -> `python -m py_compile ...` и `python -m unittest discover -s .fidusys/tests -p "test_*.py" -v`
- MCP-серверы (`mcp_server.py`, `web_fetch_mcp.py`, `nmap_mcp.py`, `sysinternals_mcp.py`) -> `python .fidusys/tools/test_all_mcp_v2.py`
- Профиль среды Arena/Drive (`docs/ARENA_AI_WORKSPACE.md`, локальный корень в `.kilo/kilo.jsonc`) -> `python .fidusys/tools/validate_docs_consistency.py` и `python -m unittest discover -s .fidusys/tests -p "test_*.py" -v`
- Экспорт контекста для LLM -> `python .fidusys/tools/export_llm_context.py --mode dev` (контентные файлы с `dump_scope: content` в шапке исключаются автоматически)

## Контрольные метрики целостности

- **Единый фасад и SSoT:** бизнес-логика CLI/MCP вынесена в `.fidusys/core/service.py`; `CANONICAL_DOMAINS` (`8`) и `CANONICAL_AGENTS` (`10`) заданы в `.fidusys/core/topology.py`.
- **Агенты и права:** `10/10` ролей синхронизированы (`.kilo/agents/*.md` <-> `.kilo/kilo.jsonc` <-> `AGENTS.md`); локальные `permission:`/`model:` в `.md` отсутствуют; расширенные права обслуживания: `fidusys-script-automator` (`tools/probes/tests/cheatsheets`) и `fidusys-cheatsheet-compiler` (`docs/cheatsheets/APPS_GUI_GUIDES`).
- **Активы Kilo:** `4/4` плагина `.kilo/plugin/*.ts`, `9/9` команд `.kilo/commands/fidusys-*.md`, `12/12` навыков `.kilo/skills/*/SKILL.md`, бюджет `always-loaded <= 7,600 B`.
- **Граф и провенанс:** `35` узлов, `19` стратегий, `8` доменов Kahn DAG, `0` orphan-листьев; индексация SHA256 в `.fidusys/state_manifest.json` (`LF`) с очисткой stale-ключей; квизы ZPD запускаются строго по запросу (`/fidusys-gui-quiz`).
