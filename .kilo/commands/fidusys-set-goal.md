---
description: Установить активную телеологическую цель в FiduSys
agent: fidusys-supervisor
---

Разбери аргументы пользователя (`$ARGUMENTS`): `<goal_id> <domain> "<title>" "<utility_cause>"`.
Если какой-либо параметр отсутствует или `utility_cause` короче 10 символов, сначала уточни у пользователя (M01, M02, M15).
После подтверждения выполни `python .fidusys/cli.py set-goal <goal_id> <domain> "<title>" "<utility_cause>"` и затем `python .fidusys/cli.py next-step`.
