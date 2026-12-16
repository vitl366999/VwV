# AGENTS.md: Subdirectory Scope `APPS_GUI_GUIDES/`

> Наследует корневой `AGENTS.md` (**FiduSys v3.2**, `M01-M16`). Структурная схема узлов: [DOCS_STANDARD.md](DOCS_STANDARD.md); процедура компиляции и квизов: `.kilo/skills/gui-guide-synthesis/SKILL.md`.

## Маршрутизация и бюджет (M08, M12)

- **Контекстный бюджет:** при работе с узлом читай только этот файл, целевой `index.md`, `../index.md` и `SKILL.md`.
- **Роли:** разбор GUI/сетей -> `fidusys-vm-orchestrator` / `fidusys-net-architect`; компиляция узлов -> `fidusys-cheatsheet-compiler`; ZPD-квиз (строго по запросу, `M07`) -> `fidusys-scaffolder`; индексация -> `fidusys-reconciler`.

## Инварианты и пост-чек (M09, M11, M15, M16)

1. **Провенанс и дамп:** не вшивай SHA256 внутрь `.md` (`hash_registry: ".fidusys/state_manifest.json"`), в контентных гайдах ставь `dump_scope: content` во frontmatter.
2. **Безопасность и честность CLI:** хостовые/UAC-команды помечай `[MANUAL HOST EXECUTION ONLY]`, все CLI-рецепты — тегом `[Exact CLI]`, `[Config/Registry]` или `[GUI-Only / Partial]` после сверки с мануалами.
3. **Качество и окно (`M15`, `M16`):** по 1 атомарному шагу/вопросу за ход; не вырезай *Когда использовать / НЕ использовать* и *Карту влияния*; крупные файлы отдавай через `[PART K/N]` с якорем стыка.
4. **Запреты:** не создавай пустые папки без скриншота (`pending screenshot` в таблице переходов), не храни статус ZPD вместо `.fidusys/chrono_state.db` и не повышай права на хосте.
5. **После правок:** выполни `python .fidusys/cli.py reconcile` и `python .fidusys/tools/validate_docs_consistency.py`.
