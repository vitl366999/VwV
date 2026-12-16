# Профиль среды Arena AI: Cloud Sandbox, локальный Windows-хост и Google Drive

> On-demand профиль среды (не входит в always-loaded бюджет `00 + 01 + AGENTS.md`).
> Краткая ссылка на этот документ — в `AGENTS.md` и `FIDUSYS_README.md`.
> Актуален с 2026-12-16; заменяет прежний локальный корень (сессия 2026-12-12).

## 1. Две среды выполнения

| Среда | Где исполняется код | Корень проекта | Что допустимо |
| :--- | :--- | :--- | :--- |
| **Cloud Linux Sandbox (Arena)** | Изолированный Linux-контейнер, клон GitHub-репозитория, рабочая ветка сессии | `/home/user/VwV` (служебный путь песочницы, в конфиги проекта не записывается) | `bash`, Python, `py_compile`, `validate_docs_consistency.py`, `unittest discover`, `git diff/status/log` |
| **Local Windows Host** | Windows 11 пользователя | `D:\Projects\FiduSys_v261216_arena_ai` | Kilo Code, MCP-серверы по абсолютным путям из `.kilo/kilo.jsonc`, Windows-зонды, VMware/Sysinternals/nmap |

- Абсолютные пути `D:\\Projects\\FiduSys_v261216_arena_ai\\...` в `.kilo/kilo.jsonc` относятся **только** к Local Windows Host и не должны «запускаться» в Cloud Sandbox.
- В Cloud Sandbox отсутствует пользовательский `~/.config/kilo/kilo.jsonc`, поэтому `validate_kilo.py` честно сообщает `GLOBAL FAIL: config file not found`. Локальную конфигурацию проверяй через `validate_docs_consistency.py` или `audit_kilo_config(LOCAL_KILO, "LOCAL")`. Логику `validate_kilo.py` под песочницу не ослаблять.
- Запрещено использовать `${workspaceFolder}` в `.kilo/kilo.jsonc` (блокируется валидаторами проекта); этот запрет не распространяется на `.vscode/*.json`, где переменная рабочей папки — штатный механизм VS Code.

## 2. Google Drive: жёсткая изоляция папки `Arena_AI_Agent`

- Доступна **исключительно** одна папка с точным именем `Arena_AI_Agent` и всё внутри неё. Зафиксированный `folder_id`: `1k45Lx4e9U6M5XWfvztIXlpYyTSjuWnPi` (найдена ровно одна папка с таким именем; неоднозначности нет).
- **ZERO TOLERANCE за пределами папки:** запрещено просматривать, искать, читать, индексировать, перемещать, переименовывать, редактировать или удалять любые объекты вне `Arena_AI_Agent`.
- Алгоритм допуска: сначала найти папку по точному имени и типу папки, зафиксировать `folder_id`, затем работать только запросом «`folder_id` in parents». Если поисковый запрос вернул объекты из других папок — немедленно отбросить их по `parent_id`: не читать содержимое и не цитировать названия.
- Фактические права коннектора (подтверждены capabilities папки при инициализации): чтение (`can_list_children`, `can_download`, `can_comment`), создание (`can_add_children`), изменение (`can_edit`, `can_modify_content`, `can_rename`). Запись не имитируется: если операция недоступна, это фиксируется в отчёте как факт.
- Состояние на 2026-12-16 (инициализация): папка пуста (`0` объектов внутри). Родительская папка не исследовалась и не запрашивалась.
- Текущий `folder_id` выше — не секрет и не credential, но и не приглашение к поиску «похожих» папок: совпадение имени без совпадения `folder_id` не даёт права доступа.

## 3. Секреты и защита хоста (M11)

- Никогда не запрашивать, не читать и не помещать в чат, GitHub или `Arena_AI_Agent` реальные `.env`, значения API-ключей, `*.pem`, `*.key`, живые файлы `.fidusys/chrono_state.db*`. Имена переменных окружения допустимы только как имена/плейсхолдеры (`{env:...}`), как в `docs/global-kilo-config-template.jsonc`.
- Деструктив и повышение прав на хосте — только `[MANUAL HOST EXECUTION ONLY]` (см. раздел 5). В Cloud Sandbox Windows-инструменты (`powershell`, `vmrun.exe`, Sysinternals, `diskpart`, пути `D:\...` как исполнимые) не запускать.

## 4. Жизненный цикл GitHub

- Работа ведётся только на рабочей ветке сессии Arena; push — только в эту ветку; PR открывается от неё.
- Не предлагать пользователю merge/close PR до завершения всех проверок в этой сессии: после merge/close сессия теряет право push.
- После правок `.kilo/kilo.jsonc` на локальном хосте требуется перезагрузка Kilo/VS Code по прежнему регламенту из `manage_fidusys_diff.md`.

## 5. Команды только для локального Windows-хоста

Следующие команды выполняются на `D:\Projects\FiduSys_v261216_arena_ai` под Windows 11 и помечаются `[MANUAL HOST EXECUTION ONLY]`:

```text
[MANUAL HOST EXECUTION ONLY] cd D:\Projects\FiduSys_v261216_arena_ai
[MANUAL HOST EXECUTION ONLY] python .fidusys\tools\validate_kilo.py --mcp
[MANUAL HOST EXECUTION ONLY] kilo config check
[MANUAL HOST EXECUTION ONLY] python .fidusys\tools\test_all_mcp_v2.py
[MANUAL HOST EXECUTION ONLY] python .fidusys\cli.py probe <probe_id> --auto
```

В Cloud Sandbox вместо них выполняются кросс-платформенные гейты: `python -m py_compile` по затронутым файлам, `python .fidusys/tools/validate_docs_consistency.py`, `python -m unittest discover -s .fidusys/tests -p "test_*.py" -v`.

## 6. Регрессионная защита профиля

- `check_no_retired_local_root` в `.fidusys/tools/validate_docs_consistency.py` запрещает прежний локальный корень в `.kilo/kilo.jsonc`, `AGENTS.md`, `FIDUSYS_README.md`, `manage_fidusys_diff.md`, `docs/**/*.md` и `.kilo/**/*.md|*.jsonc`, а также требует текущий корень `FiduSys_v261216_arena_ai` в `.kilo/kilo.jsonc`. Прежнее значение не записывается литералом в проверяемых файлах и в самом валидаторе (собирается из частей), чтобы поиск по репозиторию оставался чистым.
- Тест `test_31_arena_workspace_profile_and_no_retired_local_root` дублирует инвариант на уровне автотестов (M14): текущий корень в командах MCP, отсутствие прежнего, наличие этого документа и ссылки из `AGENTS.md`.
- При следующем переименовании локального корня обновлять синхронно: `.kilo/kilo.jsonc`, этот документ, обе проверки выше и краткую строку в `AGENTS.md` — одним атомарным изменением.
