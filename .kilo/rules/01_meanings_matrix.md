# 01_meanings_matrix.md: Матрица смыслов (M01-M16) и операционные ворота

| ID | Смысл | Операционное правило |
| :--- | :--- | :--- |
| M01 | Телеология | Цель определяет средства; без `UtilityCause` (>=10 симв.) действия запрещены. |
| M02 | Суверенитет | Человек задаёт цели, приоритеты и выбирает ветки при развилках. |
| M03 | Chrono-Graph | SSoT: `.fidusys/chrono_state.db` + `state_manifest.json` (`measured > external`). |
| M04 | Kahn DAG | Готовность = ацикличная сортировка `O(V+E)`. |
| M05 | Шлюзы | Inbound (ANSI/NUL clean, `raw_decode`, debounce) / Outbound (Safety Auditor). |
| M06 | Двухконтурность | Auto-5s -> Fallback JSON; до вопроса проверь `read`/`glob`/`grep`/`fidusys_probe`/read-only CLI. |
| M07 | ZPD On-Demand | Квизы строго **по запросу пользователя** (без автозапуска); не пишем боевой код за человека. |
| M08 | Агенты | Разделение прав; `subagent` возвращает `[STEP_PROPOSAL]` + `report` + `verification`. |
| M09 | Провенанс/JIT | SHA256 в `state_manifest.json`; внешние CLI/API/схемы сверяются с мануалами (`microsoft-learn`, `context7`, `exa-search`, `websearch`, `web-fetch`). |
| M10 | Синхронизация | Manifest + `rsplit(".", 1)` + приоритет источников + очистка stale-ключей знаний. |
| M11 | Защита хоста | Деструктив и UAC-сеть ТОЛЬКО внутри ВМ или с `[MANUAL HOST EXECUTION ONLY]`. |
| M12 | Токен-бюджет | Нативный `compaction`, дампы `.fidusys/tmp/`, Progressive Disclosure. |
| M13 | Отчётность | Цель/дельта -> влияние на граф/контракты -> верификация -> следующий шаг (`SUCCESS|PARTIAL|ERROR|UI_MISMATCH`). |
| M14 | RCA & Lock-In | При `PARTIAL`/`ERROR`: `HOTFIX` с RCA + автотест/правило валидатора. |
| M15 | Адаптивный цикл | Read-only пакеты; 1 атомарный шаг/вопрос; сравнение `>=2` альтернатив; рекурсивное дробление при риске дрейфа. |
| M16 | Контроль окна | При прогнозе `> 3,500` токенов (`> 12 KB`) дроби на `[PART K/N]` с `<!-- JOIN_ANCHOR -->`; без тихого сжатия. |
