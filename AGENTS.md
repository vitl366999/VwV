# FiduSys v3.2: Проектные инструкции (TD-HEMF-SSI)

- **SSoT:** состояние — `.fidusys/chrono_state.db` + `.fidusys/state_manifest.json` (`M03`); сервис CLI/MCP — `.fidusys/core/service.py`; топология/домены/агенты — `.fidusys/core/topology.py`; права — `.kilo/kilo.jsonc` (в `.kilo/agents/*.md` запрещены `permission:` и `model:`).
- **Слой правил:** базово загружены `rules/00..01`; on-demand раскрытие: `.kilo/rules/02..04`, `.kilo/skills/*/SKILL.md`, `APPS_GUI_GUIDES/AGENTS.md`.
- **Среда Arena/Drive:** локальный корень `D:\Projects\FiduSys_v261216_arena_ai`; Google Drive — только папка `Arena_AI_Agent`, вне её доступ запрещён (ZERO TOLERANCE); профиль: `docs/ARENA_AI_WORKSPACE.md`.
- **Универсальность/синхронизация:** код — только Git (Windows: pull; Arena: fetch + слияние `origin/main` + гейты), Drive код не переносит; MCP-пути `kilo.jsonc` — `tools/sync_kilo_paths.py --check`; детали: `docs/ARENA_AI_WORKSPACE.md` §§7–8.

## Цикл работы и верификация

1. Стартуй с `/fidusys-next-step` (`python .fidusys/cli.py next-step` или MCP `fidusys_next_step`); соблюдай все ворота `01_meanings_matrix.md` (`M01-M16`).
2. После правок знаний/гайдов: `python .fidusys/cli.py reconcile` + `python .fidusys/tools/validate_docs_consistency.py`; после правок `.kilo/kilo.jsonc` / `plugin/*.ts` -> `/reload` (в VS Code — **Developer: Reload Window**).
3. **Команды:** `/fidusys-next-step`, `/fidusys-status`, `/fidusys-reconcile`, `/fidusys-set-goal`, `/fidusys-compact`, `/fidusys-test`, `/fidusys-probe`, `/fidusys-gui-node`, `/fidusys-gui-quiz`, `zpd-{list,add,move,complete}`.

## Агенты (10 ролей, `.kilo/agents/`)

- **`mode: all`:** `fidusys-supervisor`, `fidusys-scaffolder` (ZPD/`_learning/**`), `fidusys-user-onboarding`.
- **`mode: subagent` (`task`, `[STEP_PROPOSAL]` + `report` + `verification`):** `fidusys-architect`, `fidusys-reconciler`, `fidusys-sys-diagnostician`, `fidusys-net-architect`, `fidusys-vm-orchestrator`, `fidusys-script-automator` (`tools/probes/tests/cheatsheets`), `fidusys-cheatsheet-compiler` (`docs/cheatsheets/APPS_GUI_GUIDES`).

## Запреты (M03, M11)

- НЕ изменяй `.fidusys/core/**`, `.fidusys/middleware/**` и `.kilo/**` без суверенной санкции.
- НЕ читай/редактируй `.env`, `*.env*` (кроме `.env.example`), `*.db*`, `*.sqlite*`, `*.pem`, `*.key`.
- НЕ выполняй деструктив и повышение прав на хосте (`diskpart`, `format`, `rm`, `del`, `Remove-Item`, `bcdedit /delete`, `reg delete`, `runas`, `sudo`, `Invoke-Expression`); эксперименты только внутри ВМ (`vmrun -T ws runProgramInGuest`).
