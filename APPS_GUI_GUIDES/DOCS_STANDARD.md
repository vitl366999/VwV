# Стандарт архитектуры и создания GUI-гайдов (`APPS_GUI_GUIDES`)

> Подчиняется инвариантам **FiduSys v3.2 (M01-M16)**. Источник истины о прогрессе, ZPD-очереди и SHA256-провенансе — `.fidusys/chrono_state.db` и `.fidusys/state_manifest.json` (`M03`, `M09`).

## 1. Топология 1:1 к иерархии GUI и защита от `MAX_PATH`

```text
APPS_GUI_GUIDES/
|-- AGENTS.md                        # Scoped-роутер (автоподгрузка Kilo Code)
|-- DOCS_STANDARD.md                 # Этот структурный стандарт
|-- index.md                         # Каталог программ
|-- _workflows/index.md              # Сквозные сценарии (Diataxis: How-to)
|-- _learning/index.md               # ZPD-конспекты (SSoT прогресса в .fidusys/)
+-- <app-slug>/                      # Напр.: vmware-ws
    |-- index.md                     # Паспорт программы (ui_depth: 0)
    |-- _assets/                     # Скриншоты (<node-id>.png), папка paste VS Code
    +-- <root-ui-slug>/index.md      # Стартовое окно и вложенные <child-slug>/index.md
```

- Имена директорий: латинский `kebab-case` (`<= 22` симв.), без повтора имени родителя; файл узла всегда `index.md`.

## 2. Правило ветвления («Текущий `index.md`» vs «Подпапка»)

| Элемент интерфейса | Размещение | Критерий |
| :--- | :--- | :--- |
| Поля, чекбоксы, радио, списки, таблицы, кнопки действий (`Apply`, `Remove`, `Change Settings`), диалоги файлов (`Import/Export`), `OK/Cancel/Help` | **Текущий `index.md`** | Полный разбор в «Активных элементах» |
| Кнопка, вкладка или шаг мастера, открывающий **новое прикладное окно / модалку** | **Подпапка `<slug>/index.md`** | Строка в «Таблице переходов» (`pending screenshot`, пока нет PNG) |

## 3. Каноническая схема узла (`index.md`, EPPO + M09/M11/M16)

- **Frontmatter:** `title`, `app`, `version_observed`, `ui_depth`, `ui_path`, `executable`, `requires_admin`, `os_scope`, `parent`, `planned_children`/`children`, `doc_id`, `author_agent`, `source_type`, `source_ref` (обязателен при `status: "verified"`), `created_at`, `hash_registry: ".fidusys/state_manifest.json"`, `status: "draft" | "verified"`, `dump_scope: content`.
- **Обязательные 6 разделов:**
  1. Хлебные крошки, назначение и `mermaid flowchart LR` на 1 уровень вниз (`<= 12` узлов).
  2. Матрица состояний (`Read-Only` vs `UAC/Admin`, активные/заблокированные элементы).
  3. Таблица переходов (`Элемент | Условие | Что открывает | Статус | Путь`).
  4. Активные элементы (без тихого сжатия, `M16`): ветвления `Если -> То`, *Когда использовать / НЕ использовать*, *Карта влияния* (*Хост-ОС*, *Гостевые ВМ*, *Службы и конфиги*), теги `[Exact CLI]` / `[Config/Registry]` / `[GUI-Only / Partial]` и `[MANUAL HOST EXECUTION ONLY]` для хостовых команд.
  5. Транзакционность `OK` / `Apply` / `Cancel` / `Restore Defaults` / `Help`.
  6. Связанные `_workflows/` и ссылка на ZPD-проверку.
- **Оформление (`markdownlint` + `M15`/`M16`):** Callouts с жирным заголовком (`> [!IMPORTANT] **Права (M11):** ...`), пустые строки вокруг списков/таблиц/кода, крупные файлы выдавать поблочно через `[PART K/N]` с якорем стыка.
