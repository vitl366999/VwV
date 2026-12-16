# Быстрый старт FiduSys v3.2

1. Проверьте переменные окружения `EXA_API_KEY` / `CONTEXT7_API_KEY` в Windows User Environment Variables (либо используйте встроенный `websearch` и локальный `web-fetch` MCP). При необходимости создайте `.env` по образцу `.env.example`.
2. Прогоните базовые гейты здоровья (полная матрица проверок — в [manage_fidusys_diff.md](../manage_fidusys_diff.md)):
   - `python .fidusys/tools/validate_kilo.py --mcp`
   - `python .fidusys/tools/validate_docs_consistency.py`
   - `python -m unittest discover -s .fidusys/tests -p "test_*.py" -v`
3. Активируйте телеологическую цель (фаза `S1`, один из 8 доменов `CANONICAL_DOMAINS`):
   `python .fidusys/cli.py set-goal goal_win_01 windows-repair "BCD Repair" "Восстановить загрузчик Windows 11 в тестовой ВМ после сбоя"`
4. Получите директиву супервизора (`python .fidusys/cli.py next-step`) и выполните рекомендованный зонд (`python .fidusys/cli.py probe <probe_id> --auto` или `/fidusys-probe`).
5. Для разбора окон GUI используйте `/fidusys-gui-node`; одношаговые ZPD-квизы запускаются строго по вашему запросу через `/fidusys-gui-quiz` (`M07`).
