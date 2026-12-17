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
- При следующем переименовании локального корня обновлять синхронно: `.kilo/kilo.jsonc` (штатно — `sync_kilo_paths.py --set-root` на Windows-хосте), этот документ, проверки выше и краткие строки в `AGENTS.md` — одним атомарным изменением.

## 7. Универсальная модель: один репозиторий — две среды

Принцип: репозиторий среда-нейтрален; среда-специфична ровно одна поверхность — абсолютные пути локальных MCP-команд в `.kilo/kilo.jsonc` (Kilo требует абсолютные пути, а `${workspaceFolder}` в этом файле запрещён валидаторами проекта). Всё остальное уже относительно корня (`PROJECT_ROOT` от `__file__`, относительные имена в `.fidusys/config.json`, `${workspaceFolder}` только в `.vscode/*.json`, где это штатный механизм VS Code).

| Артефакт | Local Windows Host + Kilo Code | Cloud Linux Sandbox (Arena) |
| :--- | :--- | :--- |
| `.fidusys/{core,tools,tests,probes}`, `cli.py`, `mcp_server.py` | Исполняются как есть (`PROJECT_ROOT` от `__file__`) | Исполняются как есть; тот же код, те же тесты |
| Команды MCP в `.kilo/kilo.jsonc` | Абсолютный канонический корень `D:\Projects\FiduSys_v261216_arena_ai`; Kilo их запускает | Не исполняются (Kilo в песочнице нет); только парсятся: `sync_kilo_paths.py --check`, валидатор, тесты |
| `SYSINTERNALS_PATH`, GLOBAL kilo-конфиг, значения `.env` | Локальные опции хоста; в репозитории только имена/плейсхолдеры | Отсутствуют по дизайну; отсутствие GLOBAL — не ошибка, проверяется LOCAL |
| `.fidusys/chrono_state.db*` | Живое локальное состояние этой копии | Своё состояние песочницы; БД никогда не коммитится и не синхронизируется (`.gitignore`); каноническая проекция — `state_manifest.json` |
| Код в целом | `git pull` из GitHub | `git fetch` + слияние `origin/main` (раздел 8); Drive код не переносит |

- Клон на Windows переехал/переименован: `[MANUAL HOST EXECUTION ONLY]` `python .fidusys\tools\sync_kilo_paths.py --set-root <НовыйКорень_FiduSys_*>`, затем `--check`, `kilo config check`, reload. Инструмент переписывает ровно один корневой префикс во всех MCP-путях, идемпотентен, сохраняет LF/UTF-8 без BOM; в песочнице выполняется только `--check` (чтение).
- `audit_kilo_paths` (ядро инструмента) подключён к гейту `check_no_retired_local_root` в `validate_docs_consistency.py`: один корень, каноничность и существование repo-relative суффиксов проверяются одинаково на Windows и в Linux, без исполнения Windows-путей.

## 8. Протоколы синхронизации (Git — единственный канал кода)

### 8.1 Пользователь запушил → Arena подхватывает нативно

Триггер: пользователь сообщает «запушил в `main` — подхвати» (или это видно из `fetch`). SOP агента в песочнице:

1. `git status -sb` — дерево чистое, все свои правки закоммичены; иначе сначала завершить текущую работу коммитом.
2. `git fetch origin --prune` (только чтение сети), затем инспекция: `git log --oneline HEAD..origin/main`, `git rev-list --left-right --count HEAD...origin/main`.
3. Интеграция только слиянием: `git merge --no-ff origin/main` в рабочую ветку сессии. Запрещены: force-push, rebase уже запушенной истории, прямые коммиты в `main` из облака, `reset --hard` без явной санкции пользователя.
4. Конфликты разрешаются в пользу инвариантов проекта: канонический локальный корень, бюджет always-loaded `<= 7,600 B`, M11 (без секретов и деструктива хоста), отсутствие прежнего корня, SSoT прав в `kilo.jsonc`.
5. После слияния — полный набор гейтов песочницы: `py_compile` по затронутым `.py`, `validate_docs_consistency.py`, `sync_kilo_paths.py --check`, `unittest discover`, LOCAL-аудит Kilo, скан прежнего корня, ревью `git diff`.
6. Отчёт пользователю: что принёс upstream, ahead/behind после слияния, результаты гейтов. Демонстрация при инициализации 2026-12-16: `fetch` выполнен, `origin/main == c0b7138`, новых пушей не было — подхватывать было нечего, протокол готов.

Если пользователь запушил прямо в рабочую ветку сессии, интеграция — fast-forward после той же инспекции и тех же гейтов (без merge-коммита).

### 8.2 Arena запушила → пользователь делает pull локально

1. Агент: коммит только в рабочей ветке сессии, push только в неё, PR от неё. Свой PR агент не мержит.
2. Пользователь локально `[MANUAL HOST EXECUTION ONLY]`: checkout/pull ветки PR (или после ревью merge PR → pull `main`), далее `python .fidusys\tools\validate_kilo.py --mcp`, `python .fidusys\tools\sync_kilo_paths.py --check`, `kilo config check`; если `kilo.jsonc` менялся — reload Kilo/VS Code (**Developer: Reload Window**). Если локальный клон лежит не в каноническом корне — сначала `--set-root` (раздел 7).
3. Обратное направление — тот же протокол 8.1: локальные коммиты пользователя в `main` агент подхватывает `fetch` + merge + гейты. Ручной перенос файлов (Drive, архивы) для кода не используется никогда; если GitHub недоступен, агент честно фиксирует блокер, а не имитирует синхронизацию через Drive.
