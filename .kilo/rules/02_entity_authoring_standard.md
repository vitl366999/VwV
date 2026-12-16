# 02_entity_authoring_standard.md: Стандарт создания и эволюции сущностей

> On-demand стандарт. Применяется при проектировании, аудите и рефакторинге всех пулов (`.kilo/*`, `.fidusys/*`, `APPS_GUI_GUIDES/*`, `docs/*`).

## 1. Матрица форматов, вложенности и SSoT

| Пул / Сущность | Внешний формат | Внутренняя структура и инварианты | Бюджет и границы |
| :--- | :--- | :--- | :--- |
| **Always-Loaded (`AGENTS.md`, `rules/00..01`)** | Lean Markdown | Только невыводимые факты, маршрутизация, запреты и операционные ворота. | Явный список в `kilo.jsonc` `instructions`; суммарно `<= 7,600 B`. |
| **On-Demand Rules (`rules/02..04`)** | Lean Markdown | Детальные стандарты, контракты и протоколы; без `dump_scope: content`. | Чтение по требованию; без дублирования `00..01`. |
| **Агенты (`.kilo/agents/*.md`)** | YAML + Markdown | Frontmatter: `description`, `mode`, `color`, `steps`. Тело: краткий чеклист роли и контракта `HandoffContract`. | Запрещены `permission:` и `model:` (SSoT прав в `.kilo/kilo.jsonc`). |
| **Навыки (`.kilo/skills/*/SKILL.md`)** | YAML + Markdown | Frontmatter: `name`, `description` (триггеры). Тело: процедуры; справочники в `references/*.md`. | `< 500` строк / `< 5,000` токенов; только канонические имена агентов. |
| **Команды (`.kilo/commands/fidusys-*.md`)** | YAML + Markdown | Frontmatter: `description`, `agent`. Тело: императивный сценарий с `$ARGUMENTS`. | Имена через дефис `/fidusys-<slug>` (разделитель-двоеточие запрещён). |
| **Плагины (`.kilo/plugin/*.ts`)** | TypeScript (`@kilocode/plugin`) | Экспорт `export default { id, server }`; синхронизированы с пайплайнами `.fidusys/`. | Проверка через `tsc --noEmit` / `validate_docs_consistency.py`. |
| **Ядро и утилиты (`.fidusys/{core,middleware,probes,tools,tests}/*.py`)** | Python 3.13+ | `pathlib`, dataclasses, type hints; бизнес-логика едина для CLI и MCP; DAG в `core/topology.py`. | Обязательны `py_compile` и регрессии в `.fidusys/tests/` (`M14`). |
| **Скрипты хоста (`.ps1`)** | PowerShell 5.1/7+ | Обёртка `& { $ErrorActionPreference = 'Stop'; ... }`; хостовые изменения с `[MANUAL HOST EXECUTION ONLY]`. | UTF-8 с BOM при кириллице; без длинных тире в строках кода. |
| **Конфиги vs Контракты** | `JSONC` / `JSON` | `JSONC` для `kilo.jsonc` (`"*"` всегда первым в `permission`); строгий `JSON` для схем и манифестов. | Запрещены `${workspaceFolder}` и секреты. |
| **Сложные промпты / ТЗ** | Markdown + `<xml>` | Внешние `<xml>`-границы + `Markdown-KV` внутри (`<= 2-3` уровней вложенности); без дубля заголовков. | При `> 3,500` токенов дробление `[PART K/N]` (`M16`). |

## 2. Эволюционный шлюз (EDIT | MERGE | MOVE | DELETE | EXTEND | KEEP)

1. **Pragmatic Necessity:** новая сущность создаётся только при уникальном наборе инструментов, прав, триггеров или жизненного цикла; дубли подлежат `MERGE` или `DELETE`.
2. **Calm Literal Framing:** инструкции формулируются позитивно и проверяемо (`When X, do Y; verify Z`).
3. **Маркировка контента (`dump_scope`):** неслужебные гайды, шпаргалки и ранбуки маркируются `dump_scope: content` в YAML frontmatter (строка 1) либо standalone-строкой `<!-- fidusys:dump-scope=content -->` в первых 15 строках **строго вне fenced-блоков кода**.
4. **Sentinel Integrity:** `.py`, `.md`, `.json`, `.jsonc`, `.ts` записываются в `UTF-8` без BOM (`LF`). Перед записью обязателен бэкап в `.ai_pipeline\backups\`, после записи — прогон релевантных гейтов и `cli.py reconcile`.
