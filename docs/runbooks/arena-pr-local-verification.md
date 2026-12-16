# Runbook: локальная верификация PR ветки Arena перед merge (Windows-хост)
<!-- fidusys:dump-scope=content -->

> **Назначение:** после `pull` ветки PR с Windows-хоста доказать, что проект одинаково корректно работает локально с Kilo Code, и только потом мержить PR. Все команды этого runbook выполняются **только на вашей Windows 11-машине** в PowerShell и помечены `[MANUAL HOST EXECUTION ONLY]`. Время: ~10–15 минут. PR во время шагов **не мержить**.

## Шаг 0. Пререквизиты и стоп-условия

1. Откройте PowerShell. Проверьте базовые инструменты (`[MANUAL HOST EXECUTION ONLY]`):

   ```powershell
   git --version
   python --version
   ```

   Ожидается: Git установлен и аутентифицирован на GitHub; Python ≥ 3.10. Если `python` открывает Microsoft Store или не находится — используйте `py -3` вместо `python` во всех командах ниже.
2. **Стоп-условия** (не чинить молча, а зафиксировать и прислать в отчёте, см. шаг 5):
   - `git status` показывает незакоммиченные изменения — **не** делать `stash`/`reset`/`checkout --` без решения;
   - GitHub просит пароль/токен в консоли — остановиться и сообщить (секреты в чат не вставлять);
   - любая команда гейта падает — дальнейший merge запрещён до разбора.

## Шаг 1. Перейти в канонический корень и получить ветку PR

Канонический корень: `D:\Projects\FiduSys_v261216_arena_ai`. Проект рассчитан именно на него (абсолютные MCP-пути в `.kilo/kilo.jsonc`).

**Вариант A — клон уже лежит в каноническом корне:**

```powershell
[MANUAL HOST EXECUTION ONLY]
cd D:\Projects\FiduSys_v261216_arena_ai
git status -sb
git fetch origin
git checkout arena/73467294-vwv
git pull --ff-only origin arena/73467294-vwv
git log --oneline -3
```

Ожидается: дерево чистое; в топе лога — коммиты ветки PR (`Universal profile...`, затем `Arena workspace profile...`), ниже базовый `Initial commit`. Фактический HEAD запишите для отчёта.

**Вариант B — клона ещё нет (свежий clone сразу в канонический корень):**

```powershell
[MANUAL HOST EXECUTION ONLY]
cd D:\Projects
git clone --branch arena/73467294-vwv https://github.com/vitl366999/VwV.git FiduSys_v261216_arena_ai
cd D:\Projects\FiduSys_v261216_arena_ai
git log --oneline -3
```

Если папки `D:\Projects` нет: `New-Item -ItemType Directory -Force D:\Projects`.

**Вариант C — ваш клон лежит НЕ в каноническом корне:** сначала выполните вариант A/B в каноническом месте (рекомендуется). Если это невозможно, ветка PR всё равно проверяется, но после шага 2: `python .fidusys\tools\sync_kilo_paths.py --check --any-root`, затем `[MANUAL HOST EXECUTION ONLY]` `python .fidusys\tools\sync_kilo_paths.py --set-root <ВашКорень_вида_D:\...\_FiduSys_*>` и `--check --any-root` повторно. Учтите: проверки каноничности (`validate_docs_consistency.py`, `test_31`) в этом случае ожидаемо сообщат о несоответствии каноническому корню — это зафиксированное отклонение профиля, а не поломка MCP-путей; укажите свой корень в отчёте.

## Шаг 2. Файлы MCP-серверов на месте

```powershell
[MANUAL HOST EXECUTION ONLY]
@(".fidusys\mcp_server.py", ".fidusys\tools\web_fetch_mcp.py", ".fidusys\tools\sysinternals_mcp.py", ".fidusys\tools\nmap_mcp.py") | ForEach-Object { "{0}: {1}" -f $_, (Test-Path $_) }
```

Ожидается: четыре строки, везде `True`.

## Шаг 3. Гейты по порядку (каждый: команда → ожидаемый результат → `exit=`)

После каждой команды фиксируйте код выхода: `Write-Output $LASTEXITCODE` (ожидается `0`, если не указано иное).

**Gate 1 — портативный аудит MCP-путей:**

```powershell
[MANUAL HOST EXECUTION ONLY] python .fidusys\tools\sync_kilo_paths.py --check
```

Ожидается: `OK: 4 MCP path(s), single root: ['D:\Projects\FiduSys_v261216_arena_ai']` (обратные слэши в выводе могут дублироваться repr'ом — это нормально), exit `0`.

**Gate 2 — консистентность документации и конфигов:**

```powershell
[MANUAL HOST EXECUTION ONLY] python .fidusys\tools\validate_docs_consistency.py
```

Ожидается: восемь строк `[PASS]`, включая `No retired local Windows root (Arena profile)`, exit `0`.

**Gate 3 — Kilo-конфиг (LOCAL + GLOBAL, на вашем хосте GLOBAL существует):**

```powershell
[MANUAL HOST EXECUTION ONLY] python .fidusys\tools\validate_kilo.py --mcp
```

Ожидается: `LOCAL kilo.jsonc: VALID` со списком MCP-серверов; в идеале также `GLOBAL kilo.jsonc: VALID`. Если GLOBAL «not found» — это не блокер PR при рабочем Kilo GUI, но зафиксируйте дословно в отчёте. `LOCAL FAIL` — блокер.

**Gate 4 — автотесты:**

```powershell
[MANUAL HOST EXECUTION ONLY] python -m unittest discover -s .fidusys\tests -p "test_*.py" -v
```

Ожидается: `Ran 39 tests` и `OK`, exit `0` (количество может вырасти, если после вашего pull в ветку добавят тесты, — важен статус `OK`).

**Gate 5 — живые MCP-серверы по путям из `kilo.jsonc`:**

```powershell
[MANUAL HOST EXECUTION ONLY] python .fidusys\tools\test_all_mcp_v2.py
```

Ожидается: строки `[PASS] <server>: ... (N JSON-RPC checks)` и итог `Summary: X passed, 0 failed`, exit `0`. Блокеры: `[FAIL]` у `fidusys` или `web-fetch`. Отсутствие на хосте бинарников Sysinternals (`C:\Tools\Sysinternals`) или nmap может дать `[FAIL]` только у `sysinternals`/`nmap` — это окружение хоста, зафиксируйте отдельно, проект этим не ломается.

**Gate 6 — Kilo CLI и перезагрузка (если CLI есть):**

```powershell
[MANUAL HOST EXECUTION ONLY]
Get-Command kilo -ErrorAction SilentlyContinue
kilo config check
```

Ожидается: команда `kilo` найдена и проверка успешна. Если CLI отсутствует — зафиксируйте «CLI отсутствует» (не блокер) и выполните GUI-часть: в VS Code — **Developer: Reload Window**; затем в панели Kilo убедитесь, что MCP-серверы `fidusys`, `web-fetch` (и по availability `sysinternals`, `nmap`) видны/подключены. Дополнительно можно вызвать `/fidusys-status` в чате Kilo — должен ответить статус без ошибок путей.

## Шаг 4. Дерево решений

- **Все блокирующие гейты PASS** (Gate 1, 2, 3-LOCAL, 4, 5-core, Test-Path): заполните отчёт (шаг 5) и пришлите в Arena-сессию. Merge PR — только после моего подтверждения в сессии (иначе сессия потеряет право push до разбора замечаний).
- **Любой блокирующий FAIL:** merge запрещён. Не правьте `.kilo/kilo.jsonc` руками и не коммитьте локальные «фиксы» в эту ветку молча — пришлите дословный вывод упавшей команды + `git status -sb` + `git diff` (если что-то меняли). Разбор и фикс будут сделаны в сессии отдельным коммитом в PR.
- **Неблокирующие отклонения** (GLOBAL not found при рабочем GUI, нет `kilo` CLI, нет бинарников sysinternals/nmap): зафиксировать в отчёте, на merge не влияют.

## Шаг 5. Отчёт в сессию (скопировать и заполнить)

```text
РЕЗУЛЬТАТ ЛОКАЛЬНОЙ ВЕРИФИКАЦИИ PR (runbook arena-pr-local-verification)
Дата/время:
Корень клона:
git rev-parse --short HEAD:        (приложить также git log --oneline -3)
git status -sb:                    чистый / грязный (что именно)
Шаг 2 Test-Path x4:                True x4 / детали
Gate 1 sync_kilo_paths --check:    PASS/FAIL, exit=
Gate 2 validate_docs_consistency:  PASS 8/8 / FAIL, exit=
Gate 3 validate_kilo.py --mcp:     LOCAL=VALID/FAIL; GLOBAL=VALID/FAIL/not found
Gate 4 unittest discover:          Ran __ tests, OK/FAIL, exit=
Gate 5 test_all_mcp_v2:            Summary __ passed __ failed; fidusys=__ web-fetch=__ sysinternals=__ nmap=__
Gate 6 kilo config check:          PASS/FAIL/CLI отсутствует; Reload Window: да/нет; MCP в Kilo видны: список
Отклонения от канонического корня / прочее (дословно ошибки, если были):
```

## Шаг 6. После подтверждения в сессии

1. Merge PR: кнопкой GitHub («Merge pull request») или командой из сессии после вашего подтверждения. До этого момента PR не мержить.
2. Локально: `git checkout main` → `git pull --ff-only origin main` → повторить Gate 1 и Gate 2 (быстрый контроль).
3. Дальше — обычный цикл: ваши push в `main` Arena подхватывает по протоколу из `docs/ARENA_AI_WORKSPACE.md` §8.1 (триггер: «запушил в main — подхвати»). Учитывайте: после merge PR текущая Arena-сессия теряет право push; для новых изменений потребуется новая сессия/ветка.
