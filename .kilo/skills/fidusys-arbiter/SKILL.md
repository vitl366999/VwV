---
name: fidusys-arbiter
description: Kahn Arbiter - ациклический арбитр способностей, топологическая сортировка O(V+E)
---

# FiduSys Arbiter Skill (M04)

- SSoT топологии: `.fidusys/core/topology.py` (`35` узлов, `19` стратегий, `8` целевых доменов, 100% покрытие зондами `NODE_TO_PROBE_HINT`).
- Алгоритм: `core.kahn_arbiter.AcyclicInvariantArbiter` (`deque`, `prod * confidence_decay`, порог пререквизитов `0.7`, цели `0.75`); выведенная стратегия не перезаписывает более высокую измеренную уверенность.
- Проверка: `/fidusys-next-step` (возвращает `recommended_probe` при дефиците).
