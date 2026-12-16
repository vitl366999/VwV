---
description: Запуск полного комплекса сертификации и консистентности FiduSys v3.2
agent: fidusys-supervisor
---

Выполни последовательно:
1. `python .fidusys/tools/validate_docs_consistency.py`
2. `python .fidusys/cli.py test`
3. `python -m unittest discover -s .fidusys/tests -p "test_*.py" -v`
4. `python .fidusys/tools/test_all_mcp_v2.py`
